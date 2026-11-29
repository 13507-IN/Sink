from __future__ import annotations

import shutil
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .extractor import parse_raw_brief, scrape_product_url
from .models import AnalyzeRecordingRequest, PromoRequest, RawTextRequest, ScrapeRequest
from .planner import (
    SCENE_TYPES,
    STYLE_PACKS,
    TEMPLATES,
    VIDEO_FORMS,
    build_default_scenes,
    build_storyboard,
)
from .renderer import render_storyboard_mp4
from .tts import list_windows_voices, mix_audio_master
from .vision import analyze_screen_recording


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
STORAGE_DIR = BASE_DIR / "storage"
UPLOADS_DIR = STORAGE_DIR / "uploads"
OUTPUTS_DIR = STORAGE_DIR / "outputs"
JOBS_DIR = STORAGE_DIR / "jobs"

for folder in (STATIC_DIR, UPLOADS_DIR, OUTPUTS_DIR, JOBS_DIR):
    folder.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="ClipForge — Adaptive Zero-LLM Video Studio", version="0.4.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")
app.mount("/outputs", StaticFiles(directory=str(OUTPUTS_DIR)), name="outputs")

EXECUTOR = ThreadPoolExecutor(max_workers=2)
JOBS_LOCK = threading.Lock()
JOBS: dict[str, dict[str, Any]] = {}


def _update_job(job_id: str, **fields: Any) -> None:
    with JOBS_LOCK:
        if job_id in JOBS:
            JOBS[job_id].update(fields)


def _run_render_job(job_id: str, req: PromoRequest) -> None:
    job_dir = JOBS_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    try:
        _update_job(job_id, status="synthesizing", progress=8, message="Planning scenes & audio events...")
        storyboard = build_storyboard(req, audio_dir=job_dir, synthesize_audio=True, uploads_dir=UPLOADS_DIR)

        _update_job(
            job_id,
            progress=16,
            message="Synthesizing beat track & UI SFX...",
            storyboard=storyboard.model_dump(),
        )
        events = [(sc.start_time, Path(sc.audio_path)) for sc in storyboard.scenes if sc.audio_path]
        custom_music = (UPLOADS_DIR / req.custom_music_id) if req.custom_music_id else None
        mix_path = job_dir / "audio_mix.wav"
        mix_audio_master(
            total_duration=storyboard.total_duration,
            scene_audio_events=events,
            out_path=mix_path,
            sfx_events=storyboard.sfx_events,
            sfx_enabled=req.sfx_enabled,
            music_enabled=req.music_enabled,
            music_style=req.music_style,
            custom_music_wav=custom_music,
        )

        _update_job(job_id, status="rendering", progress=20, message="Rendering motion graphics...")
        out_mp4 = OUTPUTS_DIR / f"{job_id}.mp4"
        render_storyboard_mp4(
            storyboard=storyboard,
            uploads_dir=UPLOADS_DIR,
            audio_mix_path=mix_path,
            out_mp4_path=out_mp4,
            progress_cb=lambda pct, msg: _update_job(job_id, progress=pct, message=msg),
        )
        _update_job(
            job_id,
            status="done",
            progress=100,
            message="Ready to watch & download",
            video_url=f"/outputs/{job_id}.mp4",
        )
    except Exception as exc:
        _update_job(job_id, status="error", message=str(exc))


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/meta")
def get_meta() -> dict[str, Any]:
    return {
        "templates": TEMPLATES,
        "video_forms": VIDEO_FORMS,
        "style_packs": STYLE_PACKS,
        "scene_types": SCENE_TYPES,
        "voices": list_windows_voices(),
        "music_styles": [
            {"id": "upbeat_tech", "name": "Upbeat Launch (124 BPM)"},
            {"id": "ambient_pulse", "name": "Ambient Pulse (104 BPM)"},
            {"id": "lo_fi_chill", "name": "Lo-Fi Chill (90 BPM)"},
            {"id": "cinematic_build", "name": "Cinematic Build (110 BPM)"},
            {"id": "none", "name": "No Music"},
        ],
        "export_presets": [
            {"id": "youtube_ph", "name": "YouTube / Product Hunt", "aspect_ratio": "16:9", "quality": "hd"},
            {"id": "reels_shorts", "name": "Reels / YouTube Shorts", "aspect_ratio": "9:16", "quality": "hd"},
            {"id": "linkedin_x", "name": "LinkedIn / X Feed", "aspect_ratio": "1:1", "quality": "hd"},
            {"id": "fast_draft", "name": "Fast Preview Draft", "aspect_ratio": "16:9", "quality": "draft"},
        ],
    }


@app.post("/api/scrape")
def api_scrape(payload: ScrapeRequest) -> dict[str, Any]:
    try:
        return scrape_product_url(payload.url, UPLOADS_DIR)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/parse-text")
def api_parse_text(payload: RawTextRequest) -> dict[str, Any]:
    try:
        return parse_raw_brief(payload.text)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/analyze-recording")
def api_analyze_recording(payload: AnalyzeRecordingRequest) -> dict[str, Any]:
    vp = UPLOADS_DIR / payload.video_id
    if not vp.exists():
        raise HTTPException(status_code=404, detail="Uploaded recording not found.")
    try:
        return analyze_screen_recording(vp, UPLOADS_DIR, max_clips=payload.max_clips)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/generate-scenes")
def api_generate_scenes(req: PromoRequest) -> dict[str, Any]:
    scenes = build_default_scenes(req, uploads_dir=UPLOADS_DIR)
    return {"scenes": [s.model_dump() for s in scenes]}


@app.post("/api/upload")
async def api_upload(file: UploadFile = File(...)) -> dict[str, str]:
    suffix = Path(file.filename or "").suffix.lower()
    allowed = (".png", ".jpg", ".jpeg", ".webp", ".wav", ".mp4", ".webm", ".mov", ".mkv")
    if suffix not in allowed:
        raise HTTPException(status_code=400, detail=f"Allowed formats: {', '.join(allowed)}")
    file_id = f"{uuid.uuid4().hex[:12]}{suffix}"
    target = UPLOADS_DIR / file_id
    with target.open("wb") as out:
        shutil.copyfileobj(file.file, out)
    return {"file_id": file_id, "url": f"/uploads/{file_id}"}


@app.post("/api/preview")
def api_preview(req: PromoRequest) -> dict[str, Any]:
    try:
        storyboard = build_storyboard(req, audio_dir=None, synthesize_audio=False, uploads_dir=UPLOADS_DIR)
        return storyboard.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/render")
def api_render(req: PromoRequest) -> dict[str, str]:
    job_id = uuid.uuid4().hex[:10]
    with JOBS_LOCK:
        JOBS[job_id] = {
            "job_id": job_id,
            "status": "queued",
            "progress": 0,
            "message": "Queued...",
            "video_url": None,
            "storyboard": None,
        }
    EXECUTOR.submit(_run_render_job, job_id, req)
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}")
def api_job_status(job_id: str) -> dict[str, Any]:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        return dict(job)
