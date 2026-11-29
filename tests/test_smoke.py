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
    print("Scene types:", [s["id"] for s in meta["scene_types"]])
    print("Style packs:", list(meta["style_packs"].keys()))
    assert len(meta["video_forms"]) == 9
    assert len(meta["scene_types"]) == 14
    assert "paper_craft" in meta["style_packs"]
    assert all(t["status"] == "ready" for t in meta["templates"])
    assert len(meta["music_styles"]) >= 5

    work_dir = ROOT / "storage" / "smoke_v5"
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    # 1. Create rich multi-panel synthetic dashboard screenshot so UI region slicer extracts real cards
    shot_dash = "v5_dash.png"
    imd = Image.new("RGB", (960, 540), (13, 18, 30))
    dd = ImageDraw.Draw(imd)
    dd.rounded_rectangle((70, 75, 440, 270), radius=14, fill=(30, 58, 138), outline=(56, 189, 248), width=3)
    dd.text((100, 150), "Live Traffic Chart", fill=(255, 255, 255))
    dd.rounded_rectangle((510, 95, 890, 290), radius=14, fill=(15, 118, 110), outline=(52, 211, 153), width=3)
    dd.text((540, 175), "Conversion +42%", fill=(255, 255, 255))
    dd.rounded_rectangle((220, 330, 740, 480), radius=14, fill=(109, 40, 217), outline=(192, 132, 252), width=3)
    dd.text((260, 390), "Automated Publish Pipeline", fill=(255, 255, 255))
    imd.save(UPLOADS_DIR / shot_dash)

    from app.vision import analyze_screenshot
    dash_meta = analyze_screenshot(UPLOADS_DIR / shot_dash)
    print("Extracted UI regions:", len(dash_meta["regions"]), dash_meta["regions"])
    assert len(dash_meta["regions"]) >= 2

    shot_1 = "v4_shot1.png"
    im1 = Image.new("RGB", (960, 540), (13, 18, 30))
    d1 = ImageDraw.Draw(im1)
    d1.rounded_rectangle((40, 40, 920, 500), radius=16, fill=(22, 30, 48), outline=(56, 189, 248), width=3)
    d1.rounded_rectangle((540, 180, 860, 320), radius=12, fill=(14, 165, 233))
    d1.text((580, 240), "Deploy Analytics", fill=(255, 255, 255))
    im1.save(UPLOADS_DIR / shot_1)

    shot_tall = "v4_tall.png"
    im2 = Image.new("RGB", (720, 1600), (13, 18, 30))
    d2 = ImageDraw.Draw(im2)
    for k in range(5):
        y = 60 + k * 300
        d2.rounded_rectangle((50, y, 670, y + 240), radius=16, fill=(28, 38, 60), outline=(56, 189, 248), width=3)
        d2.text((90, y + 90), f"Section {k+1}", fill=(248, 250, 252))
    im2.save(UPLOADS_DIR / shot_tall)

    # 1B. Test V5 3D Orbit + UI Component Slicer Showcase (with dark_saas mesh)
    req_3d = PromoRequest(
        video_form="orbit_3d",
        style_pack="dark_saas",
        product_name="MetricFlow",
        tagline="Real-time product analytics without cookies.",
        cta_url="metricflow.dev",
        image_ids=[shot_dash],
        features=[
            FeatureItem(title="Live Funnels"),
            FeatureItem(title="+42% Lift"),
            FeatureItem(title="Auto Publish"),
        ],
        music_style="upbeat_tech",
        beat_sync=True,
        fps=24,
    )
    sb_3d = build_storyboard(req_3d, uploads_dir=UPLOADS_DIR)
    print("Orbit 3D scenes:", [s.kind for s in sb_3d.scenes], "Pin count:", len(sb_3d.scenes[1].regions))
    assert "showcase_3d" in [s.kind for s in sb_3d.scenes]
    assert "ui_explode" in [s.kind for s in sb_3d.scenes]
    assert len(sb_3d.scenes[1].regions) >= 2

    mix_3d = work_dir / "orbit_3d_audio.wav"
    mix_audio_master(sb_3d.total_duration, [], mix_3d, sfx_events=sb_3d.sfx_events, sfx_enabled=True, music_enabled=True, music_style="upbeat_tech")
    mp4_3d = work_dir / "orbit_3d.mp4"
    render_storyboard_mp4(sb_3d, UPLOADS_DIR, mix_3d, mp4_3d)
    print("Rendered 3D Orbit MP4 bytes:", mp4_3d.stat().st_size)
    assert mp4_3d.stat().st_size > 40000

    # 1C. Test Tactile Paper Craft & Stop-Motion Collage World
    req_craft = PromoRequest(
        video_form="craft_collage",
        style_pack="paper_craft",
        product_name="LinguaCamp",
        tagline="Handcrafted 5-minute daily drills.",
        cta_url="linguacamp.app",
        image_ids=[shot_dash],
        features=[
            FeatureItem(title="Tape Notes"),
            FeatureItem(title="Smart Deck"),
            FeatureItem(title="Live Speak"),
        ],
        music_style="lo_fi_chill",
        beat_sync=True,
        fps=24,
    )
    sb_craft = build_storyboard(req_craft, uploads_dir=UPLOADS_DIR)
    print("Craft collage scenes:", [s.kind for s in sb_craft.scenes], "Craft flag:", sb_craft.theme.get("is_craft"))
    assert sb_craft.theme.get("is_craft") is True

    mix_craft = work_dir / "craft_audio.wav"
    mix_audio_master(sb_craft.total_duration, [], mix_craft, sfx_events=sb_craft.sfx_events, sfx_enabled=True, music_enabled=True, music_style="lo_fi_chill")
    mp4_craft = work_dir / "craft_collage.mp4"
    render_storyboard_mp4(sb_craft, UPLOADS_DIR, mix_craft, mp4_craft)
    print("Rendered Craft Collage MP4 bytes:", mp4_craft.stat().st_size)
    assert mp4_craft.stat().st_size > 40000

    # 2. Test Multi-Screenshot Walkthrough Tour with Auto-Palette + Laptop frame + Beat-Sync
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
        music_style="upbeat_tech",
        beat_sync=True,
        fps=24,
    )
    sb_tour = build_storyboard(req_tour, uploads_dir=UPLOADS_DIR)
    print("Tour scenes:", [s.kind for s in sb_tour.scenes], "Auto accent:", sb_tour.theme["accent"], "Beats:", len(sb_tour.beat_grid))
    assert "screenshot_scroll" in [s.kind for s in sb_tour.scenes]
    assert "browser_sim" in [s.kind for s in sb_tour.scenes]
    assert len(sb_tour.beat_grid) > 5

    mix_tour = work_dir / "tour_audio.wav"
    mix_audio_master(sb_tour.total_duration, [], mix_tour, sfx_events=sb_tour.sfx_events, sfx_enabled=True, music_enabled=True, music_style="upbeat_tech")
    mp4_tour = work_dir / "tour.mp4"
    render_storyboard_mp4(sb_tour, UPLOADS_DIR, mix_tour, mp4_tour)
    print("Rendered tour MP4 bytes:", mp4_tour.stat().st_size)
    assert mp4_tour.stat().st_size > 40000

    # 3. Test Dev Spotlight (code_snippet + feature_ticker + lo_fi_chill + dark_saas gradient mesh)
    req_dev = PromoRequest(
        video_form="dev_spotlight",
        style_pack="dark_saas",
        product_name="ForgeSDK",
        tagline="Zero-config workflow SDK built for TypeScript.",
        cta_url="forgesdk.dev",
        image_ids=[shot_1],
        features=[
            FeatureItem(title="Typed Pipelines", description="End-to-end type safety"),
            FeatureItem(title="Edge Streaming", description="Zero cold starts"),
            FeatureItem(title="Instant CLI", description="Deploy in one command"),
        ],
        music_style="lo_fi_chill",
        beat_sync=True,
        fps=24,
    )
    sb_dev = build_storyboard(req_dev, uploads_dir=UPLOADS_DIR)
    print("Dev scenes:", [s.kind for s in sb_dev.scenes])
    assert "code_snippet" in [s.kind for s in sb_dev.scenes]
    assert "feature_ticker" in [s.kind for s in sb_dev.scenes]

    mix_dev = work_dir / "dev_audio.wav"
    mix_audio_master(sb_dev.total_duration, [], mix_dev, sfx_events=sb_dev.sfx_events, sfx_enabled=True, music_enabled=True, music_style="lo_fi_chill")
    mp4_dev = work_dir / "dev.mp4"
    render_storyboard_mp4(sb_dev, UPLOADS_DIR, mix_dev, mp4_dev)
    print("Rendered dev MP4 bytes:", mp4_dev.stat().st_size)
    assert mp4_dev.stat().st_size > 40000

    # 4. Test Comparison Ad (split_compare + logo_parade + cinematic_build + editorial)
    req_cmp = PromoRequest(
        video_form="comparison_ad",
        style_pack="editorial",
        product_name="PulseDesk",
        tagline="Switch from scattered spreadsheets to shared flow.",
        problem_hook="Stop wasting hours on manual handoffs.",
        cta_url="pulsedesk.io",
        image_ids=[shot_1],
        features=[
            FeatureItem(title="Shared Inbox"),
            FeatureItem(title="Auto Routing"),
            FeatureItem(title="Instant SLA"),
        ],
        music_style="cinematic_build",
        beat_sync=True,
        fps=24,
    )
    sb_cmp = build_storyboard(req_cmp, uploads_dir=UPLOADS_DIR)
    print("Comparison scenes:", [s.kind for s in sb_cmp.scenes])
    assert "split_compare" in [s.kind for s in sb_cmp.scenes]
    assert "logo_parade" in [s.kind for s in sb_cmp.scenes]

    mix_cmp = work_dir / "cmp_audio.wav"
    mix_audio_master(sb_cmp.total_duration, [], mix_cmp, sfx_events=sb_cmp.sfx_events, sfx_enabled=True, music_enabled=True, music_style="cinematic_build")
    mp4_cmp = work_dir / "cmp.mp4"
    render_storyboard_mp4(sb_cmp, UPLOADS_DIR, mix_cmp, mp4_cmp)
    print("Rendered comparison MP4 bytes:", mp4_cmp.stat().st_size)
    assert mp4_cmp.stat().st_size > 40000

    # 5. Test Listicle & Changelog Templates + Bento Showcase
    for tpl in ("listicle_short", "changelog_reel"):
        sb_tpl = build_storyboard(PromoRequest(template=tpl, product_name="LinguaCamp", tagline="5-minute daily drills"), uploads_dir=UPLOADS_DIR)
        assert len(sb_tpl.scenes) >= 4
        print(f"Template {tpl} scenes:", [s.kind for s in sb_tpl.scenes])

    sb_bento = build_storyboard(
        PromoRequest(video_form="bento_showcase", style_pack="auto_brand", product_name="MetricFlow", tagline="All views", image_ids=[shot_1, shot_tall, shot_1], fps=24),
        uploads_dir=UPLOADS_DIR,
    )
    assert "bento_grid" in [s.kind for s in sb_bento.scenes]

    # 6. Test Screen Recording Auto-Highlight Editor
    rec_id = "v4_rec.mp4"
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

    # Extract exact mid-scene frames from v5 3D Orbit, UI Explode, and Paper Craft!
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    t_orbit = round(sb_3d.scenes[1].start_time + sb_3d.scenes[1].duration * 0.72, 2)
    t_explode = round(sb_3d.scenes[2].start_time + sb_3d.scenes[2].duration * 0.68, 2)
    t_craft_cards = round(sb_craft.scenes[1].start_time + sb_craft.scenes[1].duration * 0.72, 2)
    t_craft_3d = round(sb_craft.scenes[3].start_time + sb_craft.scenes[3].duration * 0.68, 2)
    subprocess.run([ff, "-y", "-ss", str(t_orbit), "-i", str(mp4_3d), "-vframes", "1", str(work_dir / "v5_orbit_3d.png")], capture_output=True, check=True)
    subprocess.run([ff, "-y", "-ss", str(t_explode), "-i", str(mp4_3d), "-vframes", "1", str(work_dir / "v5_ui_explode.png")], capture_output=True, check=True)
    subprocess.run([ff, "-y", "-ss", str(t_craft_cards), "-i", str(mp4_craft), "-vframes", "1", str(work_dir / "v5_craft_cards.png")], capture_output=True, check=True)
    subprocess.run([ff, "-y", "-ss", str(t_craft_3d), "-i", str(mp4_craft), "-vframes", "1", str(work_dir / "v5_craft_3d.png")], capture_output=True, check=True)

    # 7. Test Domain Diversity, Anti-Echo Copy & Sequence Remix Variations
    from app.extractor import parse_raw_brief
    from app.vision import classify_site_category, classify_video_form

    campus_brief = parse_raw_brief(
        "CampusSpace\n"
        "India's student network for verified college circles and campus clubs.\n"
        "Verified Campus Feed: Connect with real college peers\n"
        "Clubs & Events: Never miss a campus meetup"
    )
    dev_brief = parse_raw_brief(
        "ForgeSDK\n"
        "Open-source TypeScript SDK & CLI to deploy serverless APIs in seconds.\n"
        "Typed Hooks: Zero boilerplate client\n"
        "Edge Logs: Live request telemetry"
    )
    craft_cat = classify_site_category("FigmaCraft", "Design motion studio for product teams", "creative canvas video")
    campus_form_with_shots = classify_video_form("CampusSpace", campus_brief["tagline"], 3, 4, site_category=campus_brief["site_category"])
    craft_form_with_shots = classify_video_form("FigmaCraft", "Design motion studio for product teams", 3, 4, site_category=craft_cat)
    dev_form_with_shots = classify_video_form("ForgeSDK", dev_brief["tagline"], 3, 4, site_category=dev_brief["site_category"])

    assert campus_brief["site_category"] == "community"
    assert dev_brief["site_category"] == "dev_tool"
    assert craft_cat == "design_craft"
    assert dev_form_with_shots == "dev_spotlight"
    assert len({campus_form_with_shots, craft_form_with_shots, dev_form_with_shots}) >= 2, (
        campus_form_with_shots,
        craft_form_with_shots,
        dev_form_with_shots,
    )

    campus_res = api_generate_scenes(
        PromoRequest(
            video_form="bento_showcase",
            site_category="community",
            product_name="CampusSpace",
            tagline="India's student platform for verified college campuses.",
            image_ids=[shot_dash, shot_1, shot_tall],
            variation=0,
        )
    )
    for sc in campus_res["scenes"]:
        assert sc.get("highlight", "").strip().lower() != "campusspace", sc
        assert "Why teams pick" not in sc.get("headline", ""), sc

    bento_seqs = {
        tuple(
            s.kind
            for s in build_storyboard(
                PromoRequest(
                    video_form="bento_showcase",
                    site_category="community",
                    product_name="CampusSpace",
                    tagline="Student platform for college campuses.",
                    image_ids=[shot_dash, shot_1, shot_tall],
                    variation=v_idx,
                ),
                uploads_dir=UPLOADS_DIR,
            ).scenes
        )
        for v_idx in (0, 1, 2)
    }
    orbit_seqs = {
        tuple(
            s.kind
            for s in build_storyboard(
                PromoRequest(
                    video_form="orbit_3d",
                    site_category="analytics",
                    product_name="MetricFlow",
                    tagline="Real-time funnels.",
                    image_ids=[shot_dash, shot_1, shot_tall],
                    variation=v_idx,
                ),
                uploads_dir=UPLOADS_DIR,
            ).scenes
        )
        for v_idx in (0, 1, 2)
    }
    assert len(bento_seqs) == 3, f"Expected 3 unique bento sequences, got {bento_seqs}"
    assert len(orbit_seqs) == 3, f"Expected 3 unique orbit_3d sequences, got {orbit_seqs}"

    assert Path(index().path).exists()
    print("V5 3D + SLICER + CRAFT + DOMAIN DIVERSITY TEST PASSED")


if __name__ == "__main__":
    main()
