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
    api_ollama_status,
    api_parse_explainer,
    api_preview,
    api_preview_voice,
    get_meta,
    index,
)
from app.models import AnalyzeRecordingRequest, ExplainerRequest, FeatureItem, HighlightClip, PromoRequest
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
    assert len(meta["video_forms"]) == 13
    assert len(meta["scene_types"]) == 22
    assert "paper_craft" in meta["style_packs"]
    assert "vox_editorial" in meta["style_packs"]
    assert "blueprint_tech" in meta["style_packs"]
    assert all(t["status"] == "ready" for t in meta["templates"])
    assert len(meta["templates"]) == 4
    assert len(meta["music_styles"]) == 8
    assert len(meta["neural_voices"]) >= 6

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

    # 8. Test Zero-LLM Text-to-Explainer Automation (Tech Workflow + Politics Lawmaking + Econ Stats + Live Voice Preview)
    oauth_txt = (
        "How OAuth 2.0 Login Works\n"
        "When you click Sign in with Google, the browser redirects you to the Authorization Server. "
        "Next, you approve requested scopes on the consent screen, which returns a temporary authorization code. "
        "Then your backend server swaps that code plus its client secret for an access token and ID token. "
        "Finally, the backend fetches protected profile data from the API without ever seeing your password. "
        "Unlike older password sharing, OAuth isolates credentials and reduces breach exposure by 85%."
    )
    law_txt = (
        "How a Bill Becomes Law\n"
        "First, a draft legislative bill is introduced in Parliament by a minister or lawmaker. "
        "After the first reading, it goes to a committee for clause-by-clause scrutiny. "
        "Next, both chambers debate amendments and cast votes during final readings. "
        "However, supporters argue fast-track rules deliver urgent reforms, whereas critics warn rushing debates weakens public oversight. "
        "Once approved by majority vote in both houses, the President signs it into enforceable law."
    )
    econ_txt = (
        "Why Central Banks Raise Interest Rates\n"
        "In 2022, global inflation surged above 8% as supply chains tightened and energy prices spiked. "
        "When prices climb too fast, the central bank raises benchmark borrowing rates. "
        "Higher rates make mortgages and business loans costlier, which cools consumer demand. "
        "By 2024, slower spending eases inflation pressure back toward the 2% target."
    )

    oauth_parsed = api_parse_explainer(ExplainerRequest(text=oauth_txt))
    law_parsed = api_parse_explainer(ExplainerRequest(text=law_txt))
    econ_parsed = api_parse_explainer(ExplainerRequest(text=econ_txt))
    print("OAuth parsed:", oauth_parsed["domain"], oauth_parsed["suggested_form"], oauth_parsed["suggested_style"], "steps:", len(oauth_parsed["workflow_steps"]))
    print("Law parsed:", law_parsed["domain"], law_parsed["suggested_form"], law_parsed["suggested_style"], "compare:", len(law_parsed["compare_items"]))
    print("Econ parsed:", econ_parsed["domain"], econ_parsed["suggested_form"], "stats:", len(econ_parsed["stat_items"]))

    assert oauth_parsed["domain"] == "tech_systems"
    assert oauth_parsed["suggested_style"] == "blueprint_tech"
    assert len(oauth_parsed["workflow_steps"]) >= 3
    assert law_parsed["domain"] == "politics_policy"
    assert law_parsed["suggested_style"] == "vox_editorial"
    assert len(law_parsed["compare_items"]) >= 1
    assert econ_parsed["domain"] == "economics_finance"
    assert len(econ_parsed["stat_items"]) >= 2

    req_exp_tech = PromoRequest(
        template="topic_explainer",
        video_form="explainer_workflow",
        style_pack="blueprint_tech",
        product_name=oauth_parsed["topic"],
        tagline=oauth_parsed["takeaway"],
        topic_text=oauth_txt,
        topic_domain=oauth_parsed["domain"],
        voice_enabled=True,
        captions_enabled=True,
        music_style="ambient_pulse",
        beat_sync=True,
        fps=24,
    )
    voice_prev = api_preview_voice(req_exp_tech)
    sb_tech = build_storyboard(req_exp_tech, audio_dir=work_dir / "tech_tts", synthesize_audio=True, uploads_dir=UPLOADS_DIR)
    print("Tech explainer scenes:", [s.kind for s in sb_tech.scenes], "voice preview url:", voice_prev["audio_url"])
    assert "flow_diagram" in [s.kind for s in sb_tech.scenes]
    assert sb_tech.captions_enabled is True
    assert any(s.audio_path for s in sb_tech.scenes)
    mix_tech = work_dir / "tech_explainer.wav"
    mix_audio_master(
        sb_tech.total_duration,
        [(s.start_time, Path(s.audio_path)) for s in sb_tech.scenes if s.audio_path],
        mix_tech,
        sfx_events=sb_tech.sfx_events,
        sfx_enabled=True,
        music_enabled=True,
        music_style="ambient_pulse",
    )
    mp4_tech = work_dir / "explainer_tech.mp4"
    render_storyboard_mp4(sb_tech, UPLOADS_DIR, mix_tech, mp4_tech)
    print("Rendered Tech Explainer MP4 bytes:", mp4_tech.stat().st_size)
    assert mp4_tech.stat().st_size > 40000

    req_exp_pol = PromoRequest(
        template="topic_explainer",
        video_form="explainer_timeline",
        variation=1,
        style_pack="vox_editorial",
        product_name=law_parsed["topic"],
        tagline=law_parsed["takeaway"],
        topic_text=law_txt,
        topic_domain=law_parsed["domain"],
        voice_enabled=True,
        captions_enabled=True,
        music_style="cinematic_build",
        fps=24,
    )
    sb_pol = build_storyboard(req_exp_pol, audio_dir=None, synthesize_audio=False, uploads_dir=UPLOADS_DIR)
    print("Politics explainer scenes:", [s.kind for s in sb_pol.scenes])
    assert "timeline_track" in [s.kind for s in sb_pol.scenes]
    assert "debate_split" in [s.kind for s in sb_pol.scenes]
    assert "draft legislative bill" in sb_pol.scenes[1].narration.lower()
    assert "supporters" in sb_pol.scenes[2].narration.lower()
    mix_pol = work_dir / "pol_audio.wav"
    mix_audio_master(sb_pol.total_duration, [], mix_pol, sfx_events=sb_pol.sfx_events, sfx_enabled=True, music_enabled=True, music_style="cinematic_build")
    mp4_pol = work_dir / "explainer_politics.mp4"
    render_storyboard_mp4(sb_pol, UPLOADS_DIR, mix_pol, mp4_pol)
    print("Rendered Politics Explainer MP4 bytes:", mp4_pol.stat().st_size)
    assert mp4_pol.stat().st_size > 40000

    # Extract mid-scene PNG frames for newly added diagram visuals
    t_flow = round(sb_tech.scenes[1].start_time + sb_tech.scenes[1].duration * 0.65, 2)
    t_chart = round(sb_tech.scenes[2].start_time + sb_tech.scenes[2].duration * 0.65, 2)
    t_timeline = round(sb_pol.scenes[1].start_time + sb_pol.scenes[1].duration * 0.72, 2)
    t_debate = round(sb_pol.scenes[2].start_time + sb_pol.scenes[2].duration * 0.72, 2)
    subprocess.run([ff, "-y", "-ss", str(t_flow), "-i", str(mp4_tech), "-vframes", "1", str(work_dir / "v6_flow_diagram.png")], capture_output=True, check=True)
    subprocess.run([ff, "-y", "-ss", str(t_chart), "-i", str(mp4_tech), "-vframes", "1", str(work_dir / "v6_chart_or_concept.png")], capture_output=True, check=True)
    subprocess.run([ff, "-y", "-ss", str(t_timeline), "-i", str(mp4_pol), "-vframes", "1", str(work_dir / "v6_timeline_track.png")], capture_output=True, check=True)
    subprocess.run([ff, "-y", "-ss", str(t_debate), "-i", str(mp4_pol), "-vframes", "1", str(work_dir / "v6_debate_split.png")], capture_output=True, check=True)

    # Test Hashing conceptual paragraph (no explicit "First/Next" words) -> Input -> Process -> Output -> Use Case diagram!
    hash_txt = (
        "Hashing is the process of transforming any given key or a string of characters into another value. "
        "This is usually represented by a shorter, fixed-length value or key that makes it easier to find the original data. "
        "The most popular use for hashing is the implementation of hash tables. "
        "A hash function maps data of arbitrary size to fixed-size values called hash codes, digests, or hashes. "
        "It is a one-way mathematical function used in password storage, indexing, and data integrity verification."
    )
    hash_parsed = api_parse_explainer(ExplainerRequest(text=hash_txt))
    print("Hash parsed:", hash_parsed["topic"], hash_parsed["domain"], hash_parsed["suggested_form"], [s["title"] for s in hash_parsed["workflow_steps"]])
    assert hash_parsed["topic"] == "Hashing"
    assert hash_parsed["domain"] == "tech_systems"
    assert hash_parsed["suggested_form"] == "explainer_workflow"
    assert len(hash_parsed["workflow_steps"]) >= 3
    pillar_titles = [p["title"].strip().lower() for p in hash_parsed["pillars"]]
    pillar_descs = [p["desc"].strip().lower() for p in hash_parsed["pillars"]]
    assert len(pillar_titles) == len(set(pillar_titles))
    assert len(pillar_descs) == len(set(pillar_descs))
    sb_hash = build_storyboard(
        PromoRequest(
            template="topic_explainer",
            video_form=hash_parsed["suggested_form"],
            style_pack=hash_parsed["suggested_style"],
            product_name=hash_parsed["topic"],
            tagline=hash_parsed["takeaway"],
            topic_text=hash_txt,
            topic_domain=hash_parsed["domain"],
            voice_enabled=True,
            captions_enabled=True,
            fps=24,
        ),
        uploads_dir=UPLOADS_DIR,
    )
    assert "flow_diagram" in [s.kind for s in sb_hash.scenes]
    assert "concept_map" in [s.kind for s in sb_hash.scenes]
    mix_hash = work_dir / "hash_audio.wav"
    mix_audio_master(sb_hash.total_duration, [], mix_hash, sfx_events=sb_hash.sfx_events, sfx_enabled=True, music_enabled=True, music_style="ambient_pulse")
    mp4_hash = work_dir / "explainer_hash.mp4"
    render_storyboard_mp4(sb_hash, UPLOADS_DIR, mix_hash, mp4_hash)
    t_hash_flow = round(sb_hash.scenes[1].start_time + sb_hash.scenes[1].duration * 0.72, 2)
    t_hash_cmap = round(sb_hash.scenes[2].start_time + sb_hash.scenes[2].duration * 0.72, 2)
    subprocess.run([ff, "-y", "-ss", str(t_hash_flow), "-i", str(mp4_hash), "-vframes", "1", str(work_dir / "v6_hash_flow.png")], capture_output=True, check=True)
    subprocess.run([ff, "-y", "-ss", str(t_hash_cmap), "-i", str(mp4_hash), "-vframes", "1", str(work_dir / "v6_hash_concept.png")], capture_output=True, check=True)

    # 9. Test Local Ollama Planner Normalization, Anti-Hallucination & Explainer Data Passthrough
    from app.local_llm import _normalize_llm_payload, pick_best_local_model

    assert pick_best_local_model(None, ["phi3.5", "qwen2.5:1.5b"]) == "qwen2.5:1.5b"
    assert pick_best_local_model("llama", ["qwen2.5:1.5b", "llama3.2:3b"]) == "llama3.2:3b"

    mock_ollama_json = {
        "topic": "Hashing",
        "domain": "tech_systems",
        "visual_form": "explainer_timeline",
        "style_pack": "blueprint_tech",
        "music_style": "ambient_pulse",
        "hook_headline": "Turning any data into one fixed fingerprint",
        "hook_narration": "Think of hashing like generating a unique digital fingerprint for any file or password.",
        "flow_headline": "How a Hash Function Maps Data",
        "flow_steps": [
            {"badge": "INPUT", "title": "Any Size Input", "action": "feeds", "desc": "Keys, strings, or files", "icon": "document"},
            {"badge": "MATH", "title": "Hash Function", "action": "computes", "desc": "One-way bit scrambling", "icon": "gear"},
            {"badge": "OUTPUT", "title": "Fixed Digest", "action": "verifies", "desc": "Compact unique hash code", "icon": "shield"},
            {"badge": "LOOKUP", "title": "Hash Tables", "action": "powers", "desc": "Fast O(1) indexing & auth", "icon": "server"},
        ],
        "flow_narration": "A hash function takes input of any size and computes a compact fixed-length digest.",
        "timeline_items": [
            {"badge": "STAGE 1", "title": "Invented Milestone", "desc": "Not present in this source"},
            {"badge": "STAGE 2", "title": "Another Milestone", "desc": "Also not present"},
        ],
        "compare_items": [
            {"before": "Manual guesswork", "after": "Invented automation"},
        ],
        "pillars": [
            {"badge": "01", "title": "One-Way Security", "desc": "Original password stays hidden", "icon": "shield"},
            {"badge": "02", "title": "Instant Lookup", "desc": "Powers hash table indexing", "icon": "bolt"},
            {"badge": "03", "title": "Integrity Check", "desc": "Any tiny edit changes digest", "icon": "document"},
            {"badge": "04", "title": "One-Way Security", "desc": "A different description for a repeated concept", "icon": "shield"},
        ],
        "pillars_narration": "Because it is deterministic and one-way, hashing secures passwords and powers fast hash tables.",
        "stats": [
            {"label": "Fake Invented Stat", "after": "99.4%", "pct": 99.4, "desc": "Should be stripped", "icon": "chart"},
        ],
        "takeaway": "Any data in, one compact fingerprint out",
        "takeaway_narration": "Hashing converts variable input into a fast, verifiable fixed-length fingerprint.",
    }
    norm_llm = _normalize_llm_payload(mock_ollama_json, hash_txt, domain_hint="auto", length_preset="standard")
    assert norm_llm["topic"] == "Hashing"
    assert norm_llm["workflow_steps"][0]["title"] == "Any Size Input"
    assert norm_llm["pillars"][0]["title"] == "One-Way Security"
    assert norm_llm["timeline_items"] == []
    assert norm_llm["compare_items"] == []
    assert norm_llm["suggested_form"] == "explainer_workflow"
    # Fake hallucinated stat "99.4%" must be stripped since not in hash_txt!
    assert len(norm_llm["stat_items"]) == 0

    # A requested visual form cannot override missing evidence in the source.
    for unsupported_form in ("explainer_timeline", "explainer_debate"):
        for variation in range(3):
            unsupported_storyboard = build_storyboard(
                PromoRequest(
                    template="topic_explainer",
                    video_form=unsupported_form,
                    variation=variation,
                    product_name="Hashing",
                    topic_text=hash_txt,
                    explainer_data=norm_llm,
                    voice_enabled=False,
                ),
                uploads_dir=UPLOADS_DIR,
            )
            unsupported_kinds = [scene.kind for scene in unsupported_storyboard.scenes]
            assert "timeline_track" not in unsupported_kinds
            assert "debate_split" not in unsupported_kinds

    sb_from_llm = build_storyboard(
        PromoRequest(
            template="topic_explainer",
            video_form="explainer_workflow",
            style_pack="blueprint_tech",
            product_name=norm_llm["topic"],
            topic_text=hash_txt,
            explainer_data=norm_llm,
            voice_enabled=True,
        ),
        uploads_dir=UPLOADS_DIR,
    )
    assert sb_from_llm.scenes[1].headline == "How a Hash Function Maps Data"
    assert sb_from_llm.scenes[1].items[0]["title"] == "Any Size Input"
    assert "digital fingerprint" in sb_from_llm.scenes[0].narration
    assert all(s.kind not in ("timeline_track", "debate_split") for s in sb_from_llm.scenes)

    ol_status = api_ollama_status()
    assert "installed" in ol_status and "recommended_model" in ol_status
    zero_fallback = api_parse_explainer(ExplainerRequest(text=hash_txt, brain_mode="zero_llm"))
    assert zero_fallback["used_llm"] is False

    assert Path(index().path).exists()

    # 8. V8 Audio, Beat-Detection, Social Recommender & Video 1/2 Inspired Scenes
    from app.main import api_analyze_music, api_social_music
    from app.models import SceneInput, SocialMusicRequest
    from app.tts import analyze_music_beats, generate_music_track, synthesize_wav, write_silence_wav
    import numpy as np
    import wave

    # 8A. Verify procedural new music styles + synthetic 120 BPM MP3 decode & beat detection
    for new_m in ("clean_corporate", "dark_focus_beat", "warm_acoustic_pulse"):
        track_arr = generate_music_track(2.5, new_m)
        assert len(track_arr) > 22050 and float(np.max(np.abs(track_arr))) > 0.01

    synth_beat_wav = work_dir / "pulse_120.wav"
    sr_b = 22050
    t_b = np.arange(int(6.0 * sr_b), dtype=np.float32) / sr_b
    beat_p = np.mod(t_b, 0.5)  # 120 BPM => 0.5s period
    pulse_sig = np.sin(2.0 * np.pi * 65.0 * beat_p) * np.exp(-beat_p * 26.0) * 0.8
    with wave.open(str(synth_beat_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr_b)
        wf.writeframes((np.clip(pulse_sig, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes())

    # Convert to MP3 via ffmpeg and store in UPLOADS_DIR to verify full MP3 upload+analyze path
    mp3_name = "v8_test_beat.mp3"
    mp3_path = UPLOADS_DIR / mp3_name
    subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-i", str(synth_beat_wav), "-b:a", "128k", str(mp3_path)],
        capture_output=True,
        check=True,
    )
    beat_info = api_analyze_music(mp3_name)
    print("Detected MP3 beat info:", beat_info["bpm"], "beats:", len(beat_info["beat_times"]))
    assert 108.0 <= beat_info["bpm"] <= 132.0
    assert len(beat_info["beat_times"]) >= 8

    # 8B. Verify Neural Voiceover synthesis (Edge TTS or clean fallback) + silence trim
    tts_out = work_dir / "v8_tts_test.wav"
    tts_dur = synthesize_wav("Nine hundred ten questions. Zero guesswork.", tts_out, rate=1, voice_name="en-IN-PrabhatNeural")
    print("TTS synthesized duration:", tts_dur, "size:", tts_out.stat().st_size)
    assert tts_out.exists() and tts_out.stat().st_size > 8000 and tts_dur >= 1.2

    # 8C. Verify Social Music Recommender
    soc = api_social_music(SocialMusicRequest(topic="Hashing", domain="tech_systems", bpm=120.0, aspect_ratio="9:16"))
    assert len(soc["suggestions"]) >= 3
    assert all("search_query" in s and "bpm_fit" in s for s in soc["suggestions"])

    # 8D. Render 9:16 Dark Reels showcase combining dot_matrix, checklist_pop, counter_ticker + custom MP3 mix
    reels_req = PromoRequest(
        template="topic_explainer",
        video_form="explainer_workflow",
        style_pack="dark_saas",
        aspect_ratio="9:16",
        quality="draft",
        product_name="GATEPrep",
        accent_color="#FACC15",
        music_enabled=True,
        music_style="dark_focus_beat",
        custom_music_id=mp3_name,
        custom_bpm=beat_info["bpm"],
        custom_beats=beat_info["beat_times"],
        beat_sync=True,
        voice_enabled=True,
        captions_enabled=True,
        fps=24,
        scenes=[
            SceneInput(
                kind="dot_matrix",
                duration=2.8,
                transition="slide_left",
                badge="PYQ TRACKER",
                highlight="910",
                headline="Total *Questions* across 8 years analyzed",
                subtext="Every repeated concept ranked",
                narration="Nine hundred ten *questions* analyzed across eight full years.",
            ),
            SceneInput(
                kind="checklist_pop",
                duration=3.0,
                transition="morph_circle",
                headline="Verified *Exam* Papers Covered",
                highlight="Verified",
                items=[
                    {"badge": "2023", "title": "Core Networks Set"},
                    {"badge": "2024", "title": "Signals & Systems"},
                    {"badge": "2025", "title": "Analog Circuits"},
                    {"badge": "2026", "title": "Digital Logic"},
                ],
                narration="Every recent paper checked and *verified* in order.",
            ),
            SceneInput(
                kind="counter_ticker",
                duration=2.8,
                transition="none",
                headline="Priority score across every year",
                highlight="3/8",
                subtext="High-yield topics hit 8 out of 8",
                items=[{"badge": f"'{yr}"} for yr in range(19, 27)],
                narration="Jumping cleanly from three out of eight to *eight* out of eight.",
            ),
        ],
    )
    sb_v8 = build_storyboard(reels_req, audio_dir=work_dir / "v8_audio", synthesize_audio=True, uploads_dir=UPLOADS_DIR)
    v8_mix = work_dir / "v8_mix.wav"
    v8_events = [(sc.start_time, Path(sc.audio_path)) for sc in sb_v8.scenes if sc.audio_path]
    mix_audio_master(
        sb_v8.total_duration,
        v8_events,
        v8_mix,
        sfx_events=sb_v8.sfx_events,
        sfx_enabled=True,
        music_enabled=True,
        music_style=reels_req.music_style,
        custom_music_wav=mp3_path,
    )
    v8_mp4 = work_dir / "v8_reels_showcase.mp4"
    render_storyboard_mp4(sb_v8, UPLOADS_DIR, v8_mix, v8_mp4)
    print("Rendered V8 Reels MP4 bytes:", v8_mp4.stat().st_size, "dur:", sb_v8.total_duration)
    assert v8_mp4.stat().st_size > 35000

    # Extract 3 mid-scene PNG frames for visual inspection
    ff_bin = imageio_ffmpeg.get_ffmpeg_exe()
    for idx, sc in enumerate(sb_v8.scenes):
        mid_t = round(sc.start_time + sc.duration * 0.62, 2)
        png_out = work_dir / f"v8_frame_{idx}_{sc.kind}.png"
        subprocess.run(
            [ff_bin, "-y", "-ss", str(mid_t), "-i", str(v8_mp4), "-frames:v", "1", str(png_out)],
            capture_output=True,
            check=True,
        )
        assert png_out.exists() and png_out.stat().st_size > 4000

    print("V8 NEURAL VOICE + MP3 BEAT-SYNC + SOCIAL AUDIO + NEW SCENES SUITE PASSED")


if __name__ == "__main__":
    main()
