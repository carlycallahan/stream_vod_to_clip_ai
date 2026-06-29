import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_list_vods() -> None:
    response = client.get("/vods")
    assert response.status_code == 200
    assert isinstance(response.json()["vods"], list)


def test_analyze_vod() -> None:
    process_response = client.post(
        "/vods/process",
        json={"vod_url": "https://www.twitch.tv/videos/999", "output_platform": "TikTok"},
    )
    vod_id = process_response.json()["vod_id"]

    response = client.post(
        f"/vods/{vod_id}/analyze",
        json={"target_duration": 45, "platform": "TikTok"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["score"] >= 60


def test_publish_endpoint() -> None:
    response = client.post(
        "/publish",
        json={"clip_id": "clip-001", "platform": "TikTok"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "scheduled"


def test_process_vod_endpoint() -> None:
    response = client.post(
        "/vods/process",
        json={"vod_url": "https://www.twitch.tv/videos/123456789", "output_platform": "TikTok"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "queued"
    assert payload["output_platform"] == "TikTok"
    assert len(client.get("/vods").json()["vods"]) >= 1


def test_processed_vod_generates_clip_output() -> None:
    response = client.post(
        "/vods/process",
        json={"vod_url": "https://www.youtube.com/watch?v=demo", "output_platform": "YouTube Shorts"},
    )
    vod_id = response.json()["vod_id"]
    clips = client.get("/clips").json()["clips"]
    matching_clip = next((clip for clip in clips if clip.get("source_vod_id") == vod_id), None)

    assert matching_clip is not None
    assert matching_clip["status"] in {"ready", "rendered"}
    assert matching_clip["output_path"].endswith(".mp4")


def test_clip_preview_and_delete_endpoints() -> None:
    response = client.post(
        "/vods/process",
        json={"vod_url": "https://www.twitch.tv/videos/9999", "output_platform": "TikTok"},
    )
    vod_id = response.json()["vod_id"]
    clips = client.get("/clips").json()["clips"]
    matching_clip = next((clip for clip in clips if clip.get("source_vod_id") == vod_id), None)

    assert matching_clip is not None
    clip_id = matching_clip["id"]

    preview_response = client.get(f"/clip-preview/{clip_id}")
    assert preview_response.status_code == 200
    assert "Clip Preview" in preview_response.text

    delete_response = client.delete(f"/clips/{clip_id}")
    assert delete_response.status_code == 200
    assert delete_response.json()["status"] == "deleted"

    assert not any(clip["id"] == clip_id for clip in client.get("/clips").json()["clips"])
