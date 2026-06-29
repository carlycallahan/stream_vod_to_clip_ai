# Viral Stream Clip Analyzer & Auto-Editor

This workspace now contains a lightweight MVP for a VOD-to-clip workflow.

## What’s included
- FastAPI backend with endpoints for VOD listing, highlight analysis, clip rendering, and publishing
- Static dashboard UI for reviewing VODs, highlights, clips, and publishing status
- Automated API tests covering the core workflow

## Run locally

```bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Then open http://127.0.0.1:8000/ to view the dashboard.

## Next steps
- Add real VOD ingestion integrations for Twitch, YouTube, Kick, and TikTok
- Connect speech-to-text, chat analysis, and scoring models
- Expand the UI into a full editor and publishing workflow
