from __future__ import annotations

import uuid
from pathlib import Path

from .models import PromoRequest, SceneInput, SceneSpec, SfxEvent, Storyboard
from .tts import synthesize_wav
from .vision import analyze_screenshot, extract_palette_from_images


RESOLUTIONS: dict[tuple[str, str], tuple[int, int]] = {
    ("9:16", "draft"): (540, 960),
    ("9:16", "hd"): (1080, 1920),
    ("16:9", "draft"): (960, 540),
    ("16:9", "hd"): (1920, 1080),
    ("1:1", "draft"): (640, 640),
    ("1:1", "hd"): (1080, 1080),
}

STYLE_PACKS: dict[str, dict] = {
    "auto_brand": {
        "id": "auto_brand",
        "name": "Website Auto-Palette",
        "description": "Adapts colors & contrast automatically from your uploaded screenshots.",
        "bg_top": "#0B0D14",
        "bg_bottom": "#121726",
        "dot_color": "#232B42",
        "surface": "#181E2E",
        "border": "#334155",
        "border_width": 2,
        "shadow_offset": 0,
        "shadow_color": "#000000",
        "text": "#F8FAFC",
        "muted": "#94A3B8",
        "accent": "#38BDF8",
        "accent_text": "#061325",
        "success": "#34D399",
        "card_palette": ["#38BDF8", "#312E81", "#0F766E", "#6D28D9"],
        "wipe_bg": "#38BDF8",
        "wipe_text": "#061325",
        "curtain_color": "#090B10",
    },
    "neo_brutal": {
        "id": "neo_brutal",
        "name": "Neo-Brutalist Launch",
        "description": "Cream dot-grid paper, yellow wipes, hard shadows & tilted stickers.",
        "bg_top": "#FAF8F0",
        "bg_bottom": "#F4F0E4",
        "dot_color": "#D7D2C2",
        "surface": "#FFFFFF",
        "border": "#111111",
        "border_width": 3,
        "shadow_offset": 5,
        "shadow_color": "#111111",
        "text": "#111111",
        "muted": "#4B5563",
        "accent": "#FFE600",
        "accent_text": "#111111",
        "success": "#A7F3A0",
        "card_palette": ["#A7F3A0", "#A5B4FC", "#F9A8D4", "#FFE600"],
        "wipe_bg": "#FFE600",
        "wipe_text": "#111111",
        "curtain_color": "#111111",
    },
    "dark_saas": {
        "id": "dark_saas",
        "name": "Dark SaaS / Linear",
        "description": "Deep slate backdrop, crisp 1px borders and smooth camera zooms.",
        "bg_top": "#0B0D14",
        "bg_bottom": "#121726",
        "dot_color": "#232B42",
        "surface": "#181E2E",
        "border": "#334155",
        "border_width": 2,
        "shadow_offset": 0,
        "shadow_color": "#000000",
        "text": "#F8FAFC",
        "muted": "#94A3B8",
        "accent": "#6366F1",
        "accent_text": "#FFFFFF",
        "success": "#34D399",
        "card_palette": ["#312E81", "#0F766E", "#1D4ED8", "#6D28D9"],
        "wipe_bg": "#6366F1",
        "wipe_text": "#FFFFFF",
        "curtain_color": "#090B10",
    },
    "editorial": {
        "id": "editorial",
        "name": "Editorial Keynote",
        "description": "Warm off-white studio paper, charcoal ink and crisp contrast.",
        "bg_top": "#F7F5F0",
        "bg_bottom": "#ECE7DC",
        "dot_color": "#D4CEC0",
        "surface": "#FFFFFF",
        "border": "#1F2937",
        "border_width": 2,
        "shadow_offset": 3,
        "shadow_color": "#1F2937",
        "text": "#171717",
        "muted": "#57534E",
        "accent": "#FB923C",
        "accent_text": "#111111",
        "success": "#86EFAC",
        "card_palette": ["#FED7AA", "#BFDBFE", "#BBF7D0", "#FDE68A"],
        "wipe_bg": "#FB923C",
        "wipe_text": "#111111",
        "curtain_color": "#171717",
    },
}

VIDEO_FORMS = [
    {
        "id": "screen_tour",
        "name": "Screenshot Walkthrough Tour",
        "description": "Auto-detects tall pages & UI hotspots across your screenshots with cursor clicks, scrolls & zooms.",
    },
    {
        "id": "bento_showcase",
        "name": "Bento & Split Showcase",
        "description": "Displays multiple screenshots in animated bento grids paired with live metric counters.",
    },
    {
        "id": "kinetic_launch",
        "name": "Kinetic Launch Reel",
        "description": "Fast bold wipes, tilted stickers, staggered feature pills & live typing waitlist demo.",
    },
    {
        "id": "problem_solution",
        "name": "Problem -> Solution Teaser",
        "description": "Opens with pain-point hook, flips into rapid product screens & benefits, closes on CTA.",
    },
    {
        "id": "screen_recording_reel",
        "name": "Screen Recording Auto-Editor",
        "description": "Extracts active moments from a full screen recording and wraps them with auto-zoom & pacing.",
    },
]

SCENE_TYPES = [
    {"id": "brand_wipe", "name": "Brand Flash / Outro", "description": "Full-bleed accent wipe with oversized title, sparkles & highlight."},
    {"id": "kinetic_statement", "name": "Statement / Hook", "description": "Tag pill + kinetic sentence + tilted sticker highlight."},
    {"id": "card_pop", "name": "Staggered Card Pop", "description": "Colorful feature cards popping in sequentially + stamp."},
    {"id": "browser_sim", "name": "Interactive Browser Sim", "description": "Browser window with cursor click zoom, status flips, or metric counters."},
    {"id": "screenshot_scroll", "name": "Full-Page Scroll", "description": "Smoothly scrolls a tall website screenshot inside a browser frame."},
    {"id": "bento_grid", "name": "Bento Screenshot Collage", "description": "Animated multi-screenshot grid showcase."},
    {"id": "video_clip", "name": "Screen Recording Clip", "description": "Plays an extracted screen-recording highlight with auto-zoom onto action."},
    {"id": "typing_cta", "name": "Typing Form -> Success", "description": "Types input live, cursor clicks button, morphs into confirmation."},
]

TEMPLATES = [
    {
        "id": "product_promo",
        "name": "Adaptive Product Video",
        "status": "ready",
        "description": "Adapts to each site via screenshots, screen recordings, or interactive launch forms.",
    },
    {
        "id": "listicle_short",
        "name": "Top-N Listicle Short",
        "status": "planned",
        "description": "Countdown tips or ranked items with fast pacing.",
    },
    {
        "id": "changelog_reel",
        "name": "Release / Changelog Reel",
        "status": "planned",
        "description": "Turn release notes or git tags into launch clips.",
    },
]


def _resolve_theme(req: PromoRequest, uploads_dir: Path | None = None) -> dict:
    if req.style_pack == "auto_brand" and uploads_dir is not None and req.image_ids:
        extracted = extract_palette_from_images([uploads_dir / img_id for img_id in req.image_ids])
        if extracted:
            theme = extracted
        else:
            theme = dict(STYLE_PACKS["auto_brand"])
    else:
        theme = dict(STYLE_PACKS.get(req.style_pack, STYLE_PACKS["auto_brand"]))

    if req.accent_color and req.accent_color.startswith("#") and len(req.accent_color) in (4, 7):
        theme["accent"] = req.accent_color
        theme["wipe_bg"] = req.accent_color
    return theme


def build_default_scenes(req: PromoRequest, uploads_dir: Path | None = None) -> list[SceneInput]:
    """
    Generate genuinely different video structures based on `video_form`,
    uploaded screenshots (with automatic hotspot & tall-page detection),
    or extracted screen-recording highlight clips.
    """
    name = req.product_name.strip() or "PulseDesk"
    clean_url = req.cta_url.strip() or f"{name.lower().replace(' ', '')}.app"
    tagline = req.tagline.strip() or f"Ship faster with {name}, right in your workflow."
    hook = req.problem_hook.strip() or tagline

    words = hook.split()
    highlight = req.highlight_phrase.strip() or (" ".join(words[-2:]) if len(words) >= 3 else name)

    feats = req.features or []
    card_items = [
        {"title": f.title.strip(), "desc": f.description.strip(), "badge": f.badge.strip() or f"0{i+1}"}
        for i, f in enumerate(feats[:4])
    ]
    if not card_items:
        card_items = [
            {"title": "Fast Setup", "desc": "Start in under a minute", "badge": "01"},
            {"title": "Smart Workflow", "desc": "Eliminate repetitive steps", "badge": "02"},
            {"title": "Instant Share", "desc": "Publish anywhere", "badge": "03"},
        ]

    # Inspect uploaded screenshots for hotspots & full-page scroll detection
    shot_meta: list[tuple[str, dict]] = []
    for img_id in req.image_ids[:6]:
        meta = {"is_tall": False, "hotspot_x": 0.55, "hotspot_y": 0.45}
        if uploads_dir and (uploads_dir / img_id).exists():
            try:
                meta = analyze_screenshot(uploads_dir / img_id)
            except Exception:
                pass
        shot_meta.append((img_id, meta))

    form = req.video_form

    # --- FORM 5: SCREEN RECORDING AUTO-EDITOR ---
    if form == "screen_recording_reel" and req.recording_id and req.highlight_clips:
        scenes: list[SceneInput] = [
            SceneInput(
                id="sc_rec_intro",
                kind="kinetic_statement",
                duration=2.4,
                transition="slide_left",
                badge="PRODUCT TOUR",
                headline=f"Inside {name}",
                highlight=tagline[:32] if len(tagline) <= 32 else "see it live.",
                narration=f"Inside {name}. {tagline}",
            )
        ]
        for idx, clip in enumerate(req.highlight_clips[:5]):
            scenes.append(
                SceneInput(
                    id=f"sc_rec_{idx+1}",
                    kind="video_clip",
                    duration=clip.duration,
                    transition="slide_left" if idx < len(req.highlight_clips[:5]) - 1 else "color_wipe",
                    badge=f"0{idx+1}",
                    headline=clip.label or f"Step {idx+1}",
                    browser_url=clean_url,
                    video_id=req.recording_id,
                    clip_start=clip.start_sec,
                    clip_end=clip.end_sec,
                    hotspot_x=clip.focus_x,
                    hotspot_y=clip.focus_y,
                    narration=clip.label,
                )
            )
        scenes.append(
            SceneInput(
                id="sc_rec_outro",
                kind="brand_wipe",
                duration=2.6,
                transition="none",
                headline=name.upper(),
                subtext=req.cta_text.strip() or "try it yourself",
                highlight=clean_url,
                narration=f"Visit {clean_url}",
            )
        )
        return scenes

    # --- FORM 1: MULTI-SCREENSHOT WALKTHROUGH TOUR ---
    if form == "screen_tour":
        scenes = [
            SceneInput(
                id="sc_tour_intro",
                kind="kinetic_statement",
                duration=2.5,
                transition="slide_left",
                badge="WALKTHROUGH",
                headline=f"{name}: {tagline}",
                highlight=clean_url,
                narration=f"Meet {name}. {tagline}",
            )
        ]
        if shot_meta:
            for idx, (img_id, meta) in enumerate(shot_meta[:4]):
                feat_lbl = card_items[idx]["title"] if idx < len(card_items) else f"View {idx+1}"
                feat_desc = card_items[idx]["desc"] if idx < len(card_items) else "Interactive product tour"
                is_last = idx == len(shot_meta[:4]) - 1
                if meta["is_tall"]:
                    scenes.append(
                        SceneInput(
                            id=f"sc_scroll_{idx+1}",
                            kind="screenshot_scroll",
                            duration=3.8,
                            transition="color_wipe" if is_last else "slide_left",
                            badge=f"0{idx+1}",
                            headline=feat_lbl,
                            subtext=feat_desc,
                            browser_url=clean_url,
                            image_id=img_id,
                            narration=feat_lbl,
                        )
                    )
                else:
                    scenes.append(
                        SceneInput(
                            id=f"sc_shot_{idx+1}",
                            kind="browser_sim",
                            duration=3.4,
                            transition="color_wipe" if is_last else "slide_left",
                            badge=f"0{idx+1} · {feat_lbl}",
                            headline=feat_lbl,
                            sim_mode="screenshot_walkthrough",
                            browser_url=clean_url,
                            image_id=img_id,
                            hotspot_x=meta["hotspot_x"],
                            hotspot_y=meta["hotspot_y"],
                            success_text=feat_desc or feat_lbl,
                            narration=feat_lbl,
                        )
                    )
        else:
            scenes.append(
                SceneInput(
                    id="sc_tour_sim",
                    kind="browser_sim",
                    duration=3.8,
                    transition="color_wipe",
                    badge="LIVE WORKFLOW",
                    headline=f"How {name} runs",
                    sim_mode="status_flip",
                    browser_url=clean_url,
                    items=[{"label": c["title"], "before": "PENDING", "after": "READY"} for c in card_items[:3]],
                    button_label="Run Workflow",
                    success_text="Live & Verified",
                )
            )
        scenes.append(
            SceneInput(
                id="sc_tour_outro",
                kind="brand_wipe",
                duration=2.5,
                transition="none",
                headline=name.upper(),
                subtext=req.cta_text.strip() or "try it free today",
                highlight=clean_url,
                narration=f"Visit {clean_url}",
            )
        )
        return scenes

    # --- FORM 2: BENTO & SPLIT-SCREEN SHOWCASE ---
    if form == "bento_showcase":
        bento_imgs = [img_id for img_id, _ in shot_meta[:4]]
        scenes = [
            SceneInput(
                id="sc_bento_intro",
                kind="brand_wipe",
                duration=2.4,
                transition="wavy_curtain",
                headline=name.upper(),
                subtext="built for",
                highlight=highlight.lower() if len(highlight) <= 18 else "modern teams",
            ),
            SceneInput(
                id="sc_bento_grid",
                kind="bento_grid",
                duration=3.8,
                transition="slide_left",
                badge="ALL IN ONE VIEW",
                headline=tagline,
                image_ids=bento_imgs,
                items=card_items[:3],
                narration=tagline,
            ),
            SceneInput(
                id="sc_bento_metrics",
                kind="browser_sim",
                duration=3.4,
                transition="color_wipe",
                badge="IMPACT",
                headline=f"Why teams pick {name}",
                sim_mode="metric_counter",
                browser_url=clean_url,
                items=[
                    {"label": card_items[0]["title"], "after": "3.4x"},
                    {"label": card_items[1]["title"] if len(card_items) > 1 else "Speed", "after": "94%"},
                    {"label": card_items[2]["title"] if len(card_items) > 2 else "Setup", "after": "< 1m"},
                ],
            ),
            SceneInput(
                id="sc_bento_outro",
                kind="brand_wipe",
                duration=2.5,
                transition="none",
                headline=name.upper(),
                subtext=req.cta_text.strip() or "get started",
                highlight=clean_url,
            ),
        ]
        return scenes

    # --- FORM 3: PROBLEM -> SOLUTION TEASER ---
    if form == "problem_solution":
        scenes = [
            SceneInput(
                id="sc_ps_hook",
                kind="kinetic_statement",
                duration=2.6,
                transition="wavy_curtain",
                badge="THE PROBLEM",
                headline=hook,
                highlight="there's a better way.",
                narration=hook,
            ),
            SceneInput(
                id="sc_ps_cards",
                kind="card_pop",
                duration=3.0,
                transition="slide_left",
                items=card_items[:3],
                stamp=f"with {name}.",
            ),
        ]
        if shot_meta:
            img_id, meta = shot_meta[0]
            scenes.append(
                SceneInput(
                    id="sc_ps_shot",
                    kind="screenshot_scroll" if meta["is_tall"] else "browser_sim",
                    duration=3.5,
                    transition="color_wipe",
                    badge="THE FIX",
                    headline=tagline,
                    browser_url=clean_url,
                    image_id=img_id,
                    sim_mode="screenshot_walkthrough",
                    hotspot_x=meta["hotspot_x"],
                    hotspot_y=meta["hotspot_y"],
                    success_text="Problem Solved",
                )
            )
        scenes.append(
            SceneInput(
                id="sc_ps_outro",
                kind="brand_wipe",
                duration=2.5,
                transition="none",
                headline=name.upper(),
                subtext=req.cta_text.strip() or "try it now",
                highlight=clean_url,
            )
        )
        return scenes

    # --- FORM 4: KINETIC LAUNCH REEL (Default fallback) ---
    has_shot = bool(shot_meta)
    first_id, first_meta = shot_meta[0] if has_shot else (None, {"hotspot_x": 0.55, "hotspot_y": 0.45})
    return [
        SceneInput(
            id="sc_intro",
            kind="brand_wipe",
            duration=2.4,
            transition="color_wipe",
            headline=name.upper(),
            subtext="we built",
            highlight=highlight.lower() if len(highlight) <= 18 else name.lower(),
            badge="NEW LAUNCH",
            narration=f"Meet {name}.",
        ),
        SceneInput(
            id="sc_tldr",
            kind="kinetic_statement",
            duration=2.7,
            transition="color_wipe",
            badge="TL;DR",
            headline=hook,
            highlight=highlight,
            narration=hook,
        ),
        SceneInput(
            id="sc_cards",
            kind="card_pop",
            duration=3.1,
            transition="wavy_curtain",
            items=card_items[:3],
            stamp="shipping now.",
            narration=", ".join(item["title"] for item in card_items[:3]),
        ),
        SceneInput(
            id="sc_browser",
            kind="browser_sim",
            duration=4.2,
            transition="color_wipe",
            headline="watch it in action.",
            badge="live preview",
            sim_mode="screenshot_walkthrough" if has_shot else "status_flip",
            browser_url=f"{clean_url}/play",
            image_id=first_id,
            items=[{"label": item["title"], "before": "PENDING", "after": "READY"} for item in card_items[:3]],
            button_label="run workflow",
            success_text="verified & live",
            hotspot_x=first_meta["hotspot_x"],
            hotspot_y=first_meta["hotspot_y"],
        ),
        SceneInput(
            id="sc_waitlist",
            kind="typing_cta",
            duration=3.6,
            transition="color_wipe",
            headline="early access",
            highlight="starts today.",
            typing_placeholder="you@company.com",
            typing_text=f"hello@{clean_url.split('/')[0]}" if "." in clean_url else "hello@example.com",
            button_label=req.cta_text.strip().upper() or "JOIN NOW",
            success_text="You're in.",
        ),
        SceneInput(
            id="sc_outro",
            kind="brand_wipe",
            duration=2.5,
            transition="none",
            headline=name.upper(),
            subtext=req.cta_text.strip() or "try it free today",
            highlight=clean_url,
        ),
    ]


def _emit_scene_sfx(sc: SceneSpec, out: list[SfxEvent]) -> None:
    t0 = sc.start_time
    if sc.kind == "brand_wipe":
        out.append(SfxEvent(time=round(t0 + 0.08, 3), kind="pop"))
        out.append(SfxEvent(time=round(t0 + 0.50, 3), kind="pop"))
    elif sc.kind == "kinetic_statement":
        out.append(SfxEvent(time=round(t0 + 0.10, 3), kind="pop"))
        out.append(SfxEvent(time=round(t0 + 0.80, 3), kind="pop"))
    elif sc.kind == "card_pop":
        n_cards = max(1, min(4, len(sc.items) or 3))
        for i in range(n_cards):
            out.append(SfxEvent(time=round(t0 + 0.22 + i * 0.34, 3), kind="pop"))
        if sc.stamp:
            out.append(SfxEvent(time=round(t0 + 0.40 + n_cards * 0.34, 3), kind="chime"))
    elif sc.kind == "browser_sim":
        if sc.sim_mode == "status_flip":
            for i in range(max(2, min(4, len(sc.items) or 3))):
                out.append(SfxEvent(time=round(t0 + 0.55 + i * 0.28, 3), kind="pop"))
            out.append(SfxEvent(time=round(t0 + sc.duration * 0.62, 3), kind="click"))
            out.append(SfxEvent(time=round(t0 + sc.duration * 0.78, 3), kind="chime"))
        elif sc.sim_mode == "screenshot_walkthrough":
            out.append(SfxEvent(time=round(t0 + sc.duration * 0.36, 3), kind="click"))
            out.append(SfxEvent(time=round(t0 + sc.duration * 0.44, 3), kind="pop"))
        else:
            out.append(SfxEvent(time=round(t0 + 0.45, 3), kind="pop"))
    elif sc.kind in ("screenshot_scroll", "bento_grid"):
        out.append(SfxEvent(time=round(t0 + 0.18, 3), kind="pop"))
        out.append(SfxEvent(time=round(t0 + 0.55, 3), kind="pop"))
    elif sc.kind == "video_clip":
        out.append(SfxEvent(time=round(t0 + 0.15, 3), kind="pop"))
        out.append(SfxEvent(time=round(t0 + sc.duration * 0.42, 3), kind="click"))
    elif sc.kind == "typing_cta":
        out.append(SfxEvent(time=round(t0 + 0.15, 3), kind="pop"))
        text_len = max(6, len(sc.typing_text))
        type_start = t0 + 0.48
        type_span = sc.duration * 0.38
        for k in range(0, text_len, 2):
            out.append(SfxEvent(time=round(type_start + (k / text_len) * type_span, 3), kind="key"))
        click_t = t0 + sc.duration * 0.64
        out.append(SfxEvent(time=round(click_t, 3), kind="click"))
        out.append(SfxEvent(time=round(click_t + 0.18, 3), kind="chime"))

    if sc.transition in ("color_wipe", "wavy_curtain", "slide_left"):
        out.append(SfxEvent(time=round(max(0.0, t0 + sc.duration - 0.28), 3), kind="whoosh"))


def build_storyboard(
    req: PromoRequest,
    audio_dir: Path | None = None,
    synthesize_audio: bool = False,
    uploads_dir: Path | None = None,
) -> Storyboard:
    width, height = RESOLUTIONS.get((req.aspect_ratio, req.quality), (960, 540))
    theme = _resolve_theme(req, uploads_dir=uploads_dir)
    scene_inputs = req.scenes if req.scenes else build_default_scenes(req, uploads_dir=uploads_dir)

    scenes: list[SceneSpec] = []
    sfx_events: list[SfxEvent] = []
    cursor = 0.0

    for idx, item in enumerate(scene_inputs):
        audio_path_str = None
        dur = float(item.duration)
        if synthesize_audio and req.voice_enabled and audio_dir is not None and item.narration.strip():
            wav_path = audio_dir / f"scene_{idx}.wav"
            speech_dur = synthesize_wav(item.narration, wav_path, rate=req.voice_rate, voice_name=req.voice_name)
            dur = round(max(dur, speech_dur + 0.45), 2)
            audio_path_str = str(wav_path)

        is_outro = idx == len(scene_inputs) - 1 and item.kind == "brand_wipe"
        sc = SceneSpec(
            id=item.id or f"scene_{idx + 1}",
            kind=item.kind,
            duration=round(dur, 2),
            start_time=round(cursor, 3),
            transition=item.transition if idx < len(scene_inputs) - 1 else "none",
            badge=item.badge,
            headline=item.headline,
            highlight=item.highlight,
            subtext=item.subtext,
            stamp=item.stamp,
            items=item.items,
            sim_mode=item.sim_mode,
            browser_url=item.browser_url or req.cta_url or f"{req.product_name.lower()}.app",
            typing_placeholder=item.typing_placeholder,
            typing_text=item.typing_text,
            button_label=item.button_label,
            success_text=item.success_text,
            image_id=item.image_id or (req.image_ids[0] if (item.kind in ("browser_sim", "screenshot_scroll") and req.image_ids) else None),
            image_ids=item.image_ids or req.image_ids,
            hotspot_x=item.hotspot_x,
            hotspot_y=item.hotspot_y,
            video_id=item.video_id or req.recording_id,
            clip_start=item.clip_start,
            clip_end=item.clip_end,
            narration=item.narration,
            audio_path=audio_path_str,
            is_outro=is_outro,
        )
        _emit_scene_sfx(sc, sfx_events)
        scenes.append(sc)
        cursor += sc.duration

    return Storyboard(
        id=uuid.uuid4().hex[:12],
        template=req.template,
        video_form=req.video_form,
        style_pack=req.style_pack,
        width=width,
        height=height,
        fps=req.fps,
        total_duration=round(cursor, 2),
        theme=theme,
        scenes=scenes,
        sfx_events=sorted(sfx_events, key=lambda e: e.time),
        logo_id=req.logo_id,
        cta_url=req.cta_url,
        product_name=req.product_name,
    )
