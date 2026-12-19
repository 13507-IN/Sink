from __future__ import annotations

import hashlib
import json
import shutil
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .explainer_parser import parse_explainer_text
from .extractor import parse_raw_brief, scrape_product_url
from .local_llm import get_ollama_status, parse_explainer_smart, pull_ollama_model
from .models import (
    AnalyzeRecordingRequest,
    ExplainerRequest,
    OllamaPullRequest,
    PlanVideoRequest,
    PromoRequest,
    RawTextRequest,
    ScrapeRequest,
    SocialMusicRequest,
)
from .planner import (
    SCENE_TYPES,
    STYLE_PACKS,
    TEMPLATES,
    VIDEO_FORMS,
    build_default_scenes,
    build_storyboard,
)
from .renderer import render_storyboard_mp4
from .video_director import create_video_plan
from .tts import (
    analyze_music_beats,
    list_neural_voices,
    list_windows_voices,
    mix_audio_master,
    suggest_social_music,
)
from .vision import analyze_screen_recording


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
STORAGE_DIR = BASE_DIR / "storage"
UPLOADS_DIR = STORAGE_DIR / "uploads"
OUTPUTS_DIR = STORAGE_DIR / "outputs"
JOBS_DIR = STORAGE_DIR / "jobs"
PREVIEW_AUDIO_DIR = STORAGE_DIR / "preview_audio"

for folder in (STATIC_DIR, UPLOADS_DIR, OUTPUTS_DIR, JOBS_DIR, PREVIEW_AUDIO_DIR):
    folder.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="ClipForge — Adaptive Zero-LLM Video Studio", version="0.5.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")
app.mount("/outputs", StaticFiles(directory=str(OUTPUTS_DIR)), name="outputs")
app.mount("/preview-audio", StaticFiles(directory=str(PREVIEW_AUDIO_DIR)), name="preview_audio")

EXECUTOR = ThreadPoolExecutor(max_workers=2)
JOBS_LOCK = threading.Lock()
JOBS: dict[str, dict[str, Any]] = {}
PULL_STATE: dict[str, Any] = {"status": "idle", "model": "", "message": ""}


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
        "neural_voices": list_neural_voices(),
        "voices": list_windows_voices(),
        "ollama": get_ollama_status(),
        "music_styles": [
            {"id": "clean_corporate", "name": "Clean Launch Pluck (116 BPM)"},
            {"id": "dark_focus_beat", "name": "Dark Focus Reels Beat (126 BPM)"},
            {"id": "warm_acoustic_pulse", "name": "Warm Acoustic Pulse (96 BPM)"},
            {"id": "upbeat_tech", "name": "Upbeat Launch (124 BPM)"},
            {"id": "ambient_pulse", "name": "Ambient Pulse (104 BPM)"},
            {"id": "lo_fi_chill", "name": "Lo-Fi Chill (90 BPM)"},
            {"id": "cinematic_build", "name": "Cinematic Build (110 BPM)"},
            {"id": "none", "name": "No Music (Hush SFX + Voice Only for Social)"},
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
        scraped = scrape_product_url(payload.url, UPLOADS_DIR)
        scraped["video_plan"] = create_video_plan(
            title=scraped["product_name"],
            tagline=scraped["tagline"],
            raw_text=scraped.get("raw_text", ""),
            cta_url=scraped.get("cta_url", ""),
            cta_text=scraped.get("cta_text", "Try it today"),
            features=scraped.get("features"),
            image_ids=scraped.get("image_ids"),
            image_catalog=scraped.get("image_catalog"),
            dossier=scraped.get("dossier"),
            mode="product",
            variation=0,
            brain_mode="zero_llm",
        )
        return scraped
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/plan-video")
def api_plan_video(payload: PlanVideoRequest) -> dict[str, Any]:
    try:
        return create_video_plan(
            title=payload.title,
            tagline=payload.tagline,
            raw_text=payload.raw_text,
            cta_url=payload.cta_url,
            cta_text=payload.cta_text,
            features=payload.features,
            sections=payload.sections,
            stats_hint=payload.stats_hint,
            quotes_hint=payload.quotes_hint,
            code_hint=payload.code_hint,
            image_ids=payload.image_ids,
            image_catalog=payload.image_catalog,
            dossier=payload.dossier,
            mode=payload.mode,
            variation=payload.variation,
            brain_mode=payload.brain_mode,
            model=payload.llm_model,
            aspect_ratio=payload.aspect_ratio,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/parse-text")
def api_parse_text(payload: RawTextRequest) -> dict[str, Any]:
    try:
        return parse_raw_brief(payload.text)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/ollama/status")
def api_ollama_status() -> dict[str, Any]:
    st = get_ollama_status()
    with JOBS_LOCK:
        st["pull_state"] = dict(PULL_STATE)
    return st


def _run_pull_worker(model: str) -> None:
    try:
        pull_ollama_model(model=model)
        with JOBS_LOCK:
            PULL_STATE.update({"status": "done", "model": model, "message": f"{model} ready!"})
    except Exception as exc:
        with JOBS_LOCK:
            PULL_STATE.update({"status": "error", "model": model, "message": str(exc)})


@app.post("/api/ollama/pull")
def api_ollama_pull(payload: OllamaPullRequest) -> dict[str, Any]:
    model = (payload.model or "qwen2.5:1.5b").strip()
    with JOBS_LOCK:
        if PULL_STATE.get("status") == "pulling":
            return dict(PULL_STATE)
        PULL_STATE.update({"status": "pulling", "model": model, "message": f"Downloading {model} locally..."})
    EXECUTOR.submit(_run_pull_worker, model)
    return dict(PULL_STATE)


@app.post("/api/parse-explainer")
def api_parse_explainer(payload: ExplainerRequest) -> dict[str, Any]:
    try:
        return parse_explainer_smart(
            payload.text,
            domain_hint=payload.domain_hint,
            length_preset=payload.length_preset,
            brain_mode=payload.brain_mode,
            model=payload.llm_model,
        )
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
async def api_upload(file: UploadFile = File(...)) -> dict[str, Any]:
    suffix = Path(file.filename or "").suffix.lower()
    audio_exts = (".wav", ".mp3", ".m4a", ".aac", ".ogg")
    allowed = (".png", ".jpg", ".jpeg", ".webp", *audio_exts, ".mp4", ".webm", ".mov", ".mkv")
    if suffix not in allowed:
        raise HTTPException(status_code=400, detail=f"Allowed formats: {', '.join(allowed)}")
    file_id = f"{uuid.uuid4().hex[:12]}{suffix}"
    target = UPLOADS_DIR / file_id
    with target.open("wb") as out:
        shutil.copyfileobj(file.file, out)
    resp: dict[str, Any] = {"file_id": file_id, "url": f"/uploads/{file_id}"}
    if suffix in audio_exts:
        try:
            resp["music_analysis"] = analyze_music_beats(target)
        except Exception:
            resp["music_analysis"] = {"bpm": 120.0, "duration": 0.0, "beat_times": []}
    return resp


@app.get("/api/analyze-music/{file_id}")
def api_analyze_music(file_id: str) -> dict[str, Any]:
    path = UPLOADS_DIR / file_id
    if not path.exists():
        raise HTTPException(status_code=404, detail="Uploaded music track not found.")
    try:
        return analyze_music_beats(path)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/social-music")
def api_social_music(payload: SocialMusicRequest) -> dict[str, Any]:
    return {
        "suggestions": suggest_social_music(
            topic=payload.topic,
            domain=payload.domain,
            bpm=payload.bpm,
            aspect_ratio=payload.aspect_ratio,
        )
    }


@app.post("/api/preview")
def api_preview(req: PromoRequest) -> dict[str, Any]:
    try:
        storyboard = build_storyboard(req, audio_dir=None, synthesize_audio=False, uploads_dir=UPLOADS_DIR)
        return storyboard.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/preview-voice")
def api_preview_voice(req: PromoRequest) -> dict[str, Any]:
    try:
        digest_src = json.dumps(
            {
                "scenes": [s.model_dump() for s in (req.scenes or [])],
                "form": req.video_form,
                "name": req.product_name,
                "topic_text": req.topic_text,
                "voice_enabled": req.voice_enabled,
                "voice_rate": req.voice_rate,
                "voice_name": req.voice_name,
                "music_enabled": req.music_enabled,
                "music_style": req.music_style,
                "sfx_enabled": req.sfx_enabled,
                "beat_sync": req.beat_sync,
                "custom_music_id": req.custom_music_id,
            },
            sort_keys=True,
        )
        key = hashlib.md5(digest_src.encode("utf-8")).hexdigest()[:12]
        cache_dir = PREVIEW_AUDIO_DIR / key
        mix_path = cache_dir / "preview_mix.wav"
        sb_cache = cache_dir / "storyboard.json"
        if mix_path.exists() and sb_cache.exists():
            return {
                "audio_url": f"/preview-audio/{key}/preview_mix.wav",
                "storyboard": json.loads(sb_cache.read_text(encoding="utf-8")),
            }

        cache_dir.mkdir(parents=True, exist_ok=True)
        storyboard = build_storyboard(req, audio_dir=cache_dir, synthesize_audio=True, uploads_dir=UPLOADS_DIR)
        events = [(sc.start_time, Path(sc.audio_path)) for sc in storyboard.scenes if sc.audio_path]
        custom_music = (UPLOADS_DIR / req.custom_music_id) if req.custom_music_id else None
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
        sb_dict = storyboard.model_dump()
        sb_cache.write_text(json.dumps(sb_dict), encoding="utf-8")
        return {
            "audio_url": f"/preview-audio/{key}/preview_mix.wav",
            "storyboard": sb_dict,
        }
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
