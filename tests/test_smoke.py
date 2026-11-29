from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw

from app.main import (
    UPLOADS_DIR,
    api_analyze_recording,
    api_generate_scenes,
    api_preview,
    get_meta,
    index,
)
from app.models import AnalyzeRecordingRequest, FeatureItem, HighlightClip, PromoRequest
from app.planner import build_storyboard
from app.renderer import render_storyboard_mp4
from app.tts import mix_audio_master


ROOT = Path(__file__).resolve().parent.parent


def _make_synthetic_recording(out_path: Path) -> None:
    """Create a 10s synthetic screen recording with idle gaps and two active UI regions."""
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    w, h, fps = 640, 360, 12
    cmd = [
        ff,
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        f"{w}x{h}",
        "-pix_fmt",
        "rgb24",
        "-r",
        str(fps),
        "-i",
        "pipe:0",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-pix_fmt",
        "yuv420p",
        str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert proc.stdin is not None
    for idx in range(10 * fps):
        t = idx / float(fps)
        im = Image.new("RGB", (w, h), (15, 23, 42))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((30, 30, w - 30, h - 30), radius=12, fill=(30, 41, 59), outline=(71, 85, 105), width=2)
        if 2.2 <= t <= 5.2:
            # Active modal popping & expanding in bottom-right
            prog = (t - 2.2) / 3.0
            rx = int(340 + 180 * prog)
            d.rounded_rectangle((320, 170, rx, 300), radius=10, fill=(56, 189, 248), outline=(255, 255, 255), width=3)
        elif 7.0 <= t <= 9.6:
            # Active sidebar card slide in upper-left
            prog = (t - 7.0) / 2.6
            ry = int(80 + 140 * prog)
            d.rounded_rectangle((60, 60, 280, ry), radius=10, fill=(52, 211, 153), outline=(255, 255, 255), width=3)
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    assert proc.wait(timeout=30) == 0


def main() -> None:
    meta = get_meta()
    print("Video forms:", [v["id"] for v in meta["video_forms"]])
    print("Style packs:", list(meta["style_packs"].keys()))
    assert len(meta["video_forms"]) == 5

    work_dir = ROOT / "storage" / "smoke_v3"
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    # 1. Create standard dark-teal screenshot + tall full-page screenshot
    shot_1 = "v3_shot1.png"
    im1 = Image.new("RGB", (960, 540), (13, 18, 30))
    d1 = ImageDraw.Draw(im1)
    d1.rounded_rectangle((40, 40, 920, 500), radius=16, fill=(22, 30, 48), outline=(56, 189, 248), width=3)
    d1.rounded_rectangle((540, 180, 860, 320), radius=12, fill=(14, 165, 233))
    d1.text((580, 240), "Deploy Analytics", fill=(255, 255, 255))
    im1.save(UPLOADS_DIR / shot_1)

    shot_tall = "v3_tall.png"
    im2 = Image.new("RGB", (720, 1600), (13, 18, 30))
    d2 = ImageDraw.Draw(im2)
    for k in range(5):
        y = 60 + k * 300
        d2.rounded_rectangle((50, y, 670, y + 240), radius=16, fill=(28, 38, 60), outline=(56, 189, 248), width=3)
        d2.text((90, y + 90), f"Section {k+1}", fill=(248, 250, 252))
    im2.save(UPLOADS_DIR / shot_tall)

    # Test Multi-Screenshot Walkthrough Tour with Auto-Palette
    req_tour = PromoRequest(
        video_form="screen_tour",
        style_pack="auto_brand",
        product_name="MetricFlow",
        tagline="Real-time product analytics without cookies.",
        cta_url="metricflow.dev",
        image_ids=[shot_1, shot_tall],
        features=[
            FeatureItem(title="Live Funnels", description="Spot drop-offs instantly"),
            FeatureItem(title="Full Session Scroll", description="Inspect every section"),
        ],
        fps=24,
    )
    sb_tour = build_storyboard(req_tour, uploads_dir=UPLOADS_DIR)
    print("Tour scenes:", [s.kind for s in sb_tour.scenes], "Auto accent:", sb_tour.theme["accent"])
    assert "screenshot_scroll" in [s.kind for s in sb_tour.scenes]
    assert "browser_sim" in [s.kind for s in sb_tour.scenes]

    mix_tour = work_dir / "tour_audio.wav"
    mix_audio_master(sb_tour.total_duration, [], mix_tour, sfx_events=sb_tour.sfx_events, sfx_enabled=True, music_enabled=True)
    mp4_tour = work_dir / "tour.mp4"
    render_storyboard_mp4(sb_tour, UPLOADS_DIR, mix_tour, mp4_tour)
    print("Rendered tour MP4 bytes:", mp4_tour.stat().st_size)
    assert mp4_tour.stat().st_size > 40000

    # Test Bento Showcase form
    req_bento = PromoRequest(
        video_form="bento_showcase",
        style_pack="auto_brand",
        product_name="MetricFlow",
        tagline="All your dashboards in one view.",
        image_ids=[shot_1, shot_tall, shot_1],
        fps=24,
    )
    sb_bento = build_storyboard(req_bento, uploads_dir=UPLOADS_DIR)
    print("Bento scenes:", [s.kind for s in sb_bento.scenes])
    assert "bento_grid" in [s.kind for s in sb_bento.scenes]

    # 2. Test Screen Recording Auto-Highlight Editor
    rec_id = "v3_rec.mp4"
    _make_synthetic_recording(UPLOADS_DIR / rec_id)
    analysis = api_analyze_recording(AnalyzeRecordingRequest(video_id=rec_id, max_clips=3))
    print("Recording clips detected:", len(analysis["clips"]), [(c["start_sec"], c["end_sec"], c["focus_x"], c["focus_y"]) for c in analysis["clips"]])
    assert len(analysis["clips"]) >= 2

    req_rec = PromoRequest(
        video_form="screen_recording_reel",
        style_pack="dark_saas",
        product_name="MetricFlow",
        tagline="Watch the workflow in 10 seconds.",
        recording_id=rec_id,
        highlight_clips=[HighlightClip(**c) for c in analysis["clips"]],
        fps=24,
    )
    sb_rec = build_storyboard(req_rec, uploads_dir=UPLOADS_DIR)
    print("Recording reel scenes:", [s.kind for s in sb_rec.scenes])
    assert "video_clip" in [s.kind for s in sb_rec.scenes]

    mix_rec = work_dir / "rec_audio.wav"
    mix_audio_master(sb_rec.total_duration, [], mix_rec, sfx_events=sb_rec.sfx_events, sfx_enabled=True, music_enabled=True)
    mp4_rec = work_dir / "recording_reel.mp4"
    render_storyboard_mp4(sb_rec, UPLOADS_DIR, mix_rec, mp4_rec)
    print("Rendered recording reel MP4 bytes:", mp4_rec.stat().st_size)
    assert mp4_rec.stat().st_size > 40000

    # Extract sample frames to inspect visually
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ff, "-y", "-ss", "4.2", "-i", str(mp4_tour), "-vframes", "1", str(work_dir / "tour_spot.png")], capture_output=True, check=True)
    subprocess.run([ff, "-y", "-ss", "7.8", "-i", str(mp4_tour), "-vframes", "1", str(work_dir / "tour_scroll.png")], capture_output=True, check=True)
    subprocess.run([ff, "-y", "-ss", "4.0", "-i", str(mp4_rec), "-vframes", "1", str(work_dir / "rec_clip.png")], capture_output=True, check=True)

    assert Path(index().path).exists()
    print("V3 ADAPTIVE SMOKE TEST PASSED")


if __name__ == "__main__":
    main()
