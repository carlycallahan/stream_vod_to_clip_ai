from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = REPO_ROOT / "frontend"
EXPORT_DIR = REPO_ROOT / "exports"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Viral Stream Clip Analyzer", version="0.1.0")
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
app.mount("/exports", StaticFiles(directory=EXPORT_DIR), name="exports")

SAMPLE_VODS = []

SAMPLE_CLIPS = []


def _generate_demo_clip_file(clip_id: str) -> Path:
    clip_path = EXPORT_DIR / f"{clip_id}.mp4"
    if clip_path.exists():
        return clip_path

    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from moviepy.audio.AudioClip import AudioClip
    from moviepy.video.VideoClip import VideoClip

    duration = 8.0
    width, height = 640, 360
    font = ImageFont.load_default()

    def make_frame(t: float):
        base = np.zeros((height, width, 3), dtype=np.uint8)
        gradient = np.linspace(60, 220, width, dtype=np.int16)
        red = np.clip(gradient + int(40 * np.sin(2 * np.pi * t / duration)), 0, 255)
        green = np.clip(gradient[::-1] + int(40 * np.cos(2 * np.pi * t / duration)), 0, 255)
        base[:, :, 0] = red.astype(np.uint8)
        base[:, :, 1] = green.astype(np.uint8)
        base[:, :, 2] = 180

        image = Image.fromarray(base)
        draw = ImageDraw.Draw(image)
        label = f"AI clip from {clip_id}"
        try:
            bbox = draw.textbbox((0, 0), label, font=font)
            box_width = bbox[2] - bbox[0]
            box_height = bbox[3] - bbox[1]
        except AttributeError:
            box_width, box_height = font.getsize(label)

        draw.rectangle([20, height - 70, 40 + box_width + 20, height - 20], fill=(10, 10, 10, 180))
        draw.text((30, height - 60), label, font=font, fill=(255, 255, 255))
        wave_x = int((t / duration) * (width - 80)) + 40
        draw.ellipse([wave_x, 60, wave_x + 80, 140], outline=(255, 255, 255), width=4)
        return np.array(image)

    def make_audio(t: float):
        return 0.08 * np.sin(2 * np.pi * 220 * t) * (1 + 0.3 * np.sin(2 * np.pi * 1.4 * t))

    video = VideoClip(make_frame, duration=duration).with_fps(24)
    audio = AudioClip(make_audio, duration=duration, fps=44100)
    video = video.with_audio(audio)
    video.write_videofile(
        str(clip_path),
        fps=24,
        codec="libx264",
        audio=True,
        audio_codec="aac",
        write_logfile=False,
        logger=None,
    )
    video.close()
    audio.close()
    return clip_path


def _build_clip_for_vod(vod: dict, index: int) -> dict:
    clip_id = f"clip-{uuid4().hex[:8]}"
    clip_file = _generate_demo_clip_file(clip_id)
    return {
        "id": clip_id,
        "title": f"AI highlight {index + 1} for {vod['title']}",
        "platform": vod["output_platform"],
        "duration": "00:00:08",
        "score": 90 + index,
        "status": "ready",
        "source_vod_id": vod["id"],
        "output_path": f"/exports/{clip_file.name}",
        "preview_url": f"/clip-preview/{clip_id}",
        "download_url": f"/exports/{clip_file.name}",
    }


class AnalyzeRequest(BaseModel):
    target_duration: int = 45
    platform: Optional[str] = None


class PublishRequest(BaseModel):
    clip_id: str
    platform: str
    scheduled_for: Optional[str] = None


class ProcessVodRequest(BaseModel):
    vod_url: str
    output_platform: str
    clip_count: int = 1


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse((FRONTEND_DIR / "index.html").read_text(encoding="utf-8"))


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "stream-vod-to-clip-ai"}


@app.get("/vods")
def list_vods() -> dict:
    return {"vods": SAMPLE_VODS}


@app.post("/vods/process")
def process_vod(request: ProcessVodRequest) -> dict:
    new_vod = {
        "id": f"vod-{uuid4().hex[:8]}",
        "title": "New VOD queued for processing",
        "platform": "Imported link",
        "duration": "Pending",
        "status": "queued",
        "category": "User upload",
        "tags": ["new", "pending", request.output_platform.lower()],
        "source_url": request.vod_url,
        "output_platform": request.output_platform,
    }
    SAMPLE_VODS.insert(0, new_vod)
    for index in range(min(max(request.clip_count, 1), 5)):
        SAMPLE_CLIPS.append(_build_clip_for_vod(new_vod, index))
    new_vod["status"] = "ready"
    return {
        "status": "queued",
        "message": f"Your VOD has been queued for {min(max(request.clip_count, 1), 5)} clip(s).",
        "vod_id": new_vod["id"],
        "output_platform": request.output_platform,
        "clip_count": min(max(request.clip_count, 1), 5),
    }


@app.post("/vods/{vod_id}/analyze")
def analyze_vod(vod_id: str, request: AnalyzeRequest) -> dict:
    vod = next((item for item in SAMPLE_VODS if item["id"] == vod_id), None)
    if not vod:
        raise HTTPException(status_code=404, detail="VOD not found")

    duration_minutes = int(request.target_duration)
    score = min(100, 60 + len(vod["tags"]) * 6 + (10 if request.platform else 0))
    highlight_window = {
        "start": "00:01:22",
        "end": f"00:0{min(2, duration_minutes // 30)}:05",
    }
    return {
        "vod_id": vod_id,
        "status": "completed",
        "confidence": "high",
        "score": score,
        "summary": f"Detected a high-intensity segment for {vod['platform']} with strong sentiment and reaction spikes.",
        "highlight": {
            "start": highlight_window["start"],
            "end": highlight_window["end"],
            "tags": vod["tags"],
        },
    }


@app.get("/clips")
def list_clips() -> dict:
    return {"clips": SAMPLE_CLIPS}


@app.get("/clip-preview/{clip_id}")
def serve_clip_preview(clip_id: str) -> HTMLResponse:
    clip_file = EXPORT_DIR / f"{clip_id}.mp4"
    if not clip_file.exists():
        raise HTTPException(status_code=404, detail="Clip preview not found")

    html = f"""
    <!doctype html>
    <html lang=\"en\">
      <head>
        <meta charset=\"utf-8\" />
        <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
        <title>Clip Preview</title>
        <style>
          body {{ font-family: Arial, sans-serif; background: #07111f; color: white; display: grid; place-items: center; min-height: 100vh; margin: 0; padding: 2rem; }}
          .card {{ background: rgba(15, 23, 42, 0.95); padding: 2rem; border-radius: 16px; max-width: 760px; width: 100%; text-align: center; }}
          video {{ width: 100%; max-width: 720px; border-radius: 16px; box-shadow: 0 18px 40px rgba(0, 0, 0, 0.35); }}
          .link-row {{ margin-top: 1rem; }}
          .link-row a {{ color: #38bdf8; text-decoration: none; }}
        </style>
      </head>
      <body>
        <div class=\"card\">
          <h1>Clip Preview</h1>
          <video controls>
            <source src=\"/exports/{clip_id}.mp4\" type=\"video/mp4\" />
            Your browser does not support HTML video.
          </video>
          <div class=\"link-row\">
            <a href=\"/exports/{clip_id}.mp4\" download>Download this clip as MP4</a>
          </div>
        </div>
      </body>
    </html>
    """
    return HTMLResponse(content=html)


@app.get("/clip-download/{clip_id}")
def serve_clip_download(clip_id: str) -> HTMLResponse:
    html = f"""
    <!doctype html>
    <html lang="en">
      <head>
        <meta charset=\"utf-8\" />
        <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
        <title>Download Clip</title>
      </head>
      <body style=\"font-family: Arial, sans-serif; background: #07111f; color: white; display: grid; place-items: center; min-height: 100vh; margin:0;\">
        <div style=\"background: rgba(15,23,42,0.95); padding: 2rem; border-radius: 16px; max-width: 560px; text-align: center;\">
          <h1>Download Clip</h1>
          <p>This is a placeholder download page for clip <strong>{clip_id}</strong>.</p>
          <p>Real MP4 download will be available after integrating rendering.</p>
        </div>
      </body>
    </html>
    """
    return HTMLResponse(content=html)


@app.delete("/clips/{clip_id}")
def delete_clip(clip_id: str) -> dict:
    for index, clip in enumerate(SAMPLE_CLIPS):
        if clip["id"] == clip_id:
            SAMPLE_CLIPS.pop(index)
            return {"status": "deleted", "clip_id": clip_id}
    raise HTTPException(status_code=404, detail="Clip not found")


@app.post("/clips/{clip_id}/render")
def render_clip(clip_id: str) -> dict:
    clip = next((item for item in SAMPLE_CLIPS if item["id"] == clip_id), None)
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")

    return {
        "clip_id": clip_id,
        "status": "queued",
        "output": f"/exports/{clip_id}.mp4",
        "rendered_at": (datetime.utcnow() + timedelta(minutes=3)).isoformat() + "Z",
    }


@app.post("/publish")
def publish_clip(payload: PublishRequest) -> dict:
    return {
        "job_id": f"pub-{uuid4().hex[:8]}",
        "clip_id": payload.clip_id,
        "platform": payload.platform,
        "status": "scheduled",
        "scheduled_for": payload.scheduled_for or "immediate",
    }
