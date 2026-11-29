from __future__ import annotations

import uuid
from pathlib import Path

from .models import PromoRequest, SceneInput, SceneSpec, SfxEvent, Storyboard
from .tts import compute_beat_grid, get_bpm_for_style, synthesize_wav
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
    "paper_craft": {
        "id": "paper_craft",
        "name": "Tactile Paper Craft",
        "description": "Recycled kraft grain, masking tape, torn paper edges & 10fps stop-motion.",
        "is_craft": True,
        "bg_top": "#EFE4CE",
        "bg_bottom": "#DECBA6",
        "dot_color": "#AF9C78",
        "surface": "#FFFBF2",
        "border": "#272018",
        "border_width": 3,
        "shadow_offset": 5,
        "shadow_color": "#272018",
        "text": "#231B13",
        "muted": "#6B5D4D",
        "accent": "#E05A47",
        "accent_text": "#FFFBF2",
        "success": "#10B981",
        "card_palette": ["#FDE68A", "#BFDBFE", "#FBCFE8", "#BBF7D0"],
        "wipe_bg": "#E05A47",
        "wipe_text": "#FFFBF2",
        "curtain_color": "#231B13",
    },
}

VIDEO_FORMS = [
    {
        "id": "orbit_3d",
        "name": "3D Orbit & UI Slicer",
        "description": "True 3D tilted mockups, leader-line callout pins & Z-depth component slicing from your screenshots.",
    },
    {
        "id": "craft_collage",
        "name": "Tactile Stop-Motion Craft",
        "description": "Handmade collage style with torn-paper cutouts, masking tape & stop-motion physics.",
    },
    {
        "id": "screen_tour",
        "name": "Screenshot Walkthrough Tour",
        "description": "Auto-detects tall pages & UI hotspots with laptop/phone frames, Ken Burns scroll & clicks.",
    },
    {
        "id": "bento_showcase",
        "name": "Bento & Split Showcase",
        "description": "Displays multiple screenshots in animated bento grids, scrolling tickers & live counters.",
    },
    {
        "id": "kinetic_launch",
        "name": "Kinetic Launch Reel",
        "description": "Bold wipes, particle glow, staggered cards, scrolling marquee & live typing demo.",
    },
    {
        "id": "problem_solution",
        "name": "Problem -> Solution Teaser",
        "description": "Opens with pain-point hook, sweeps Before/After divider into solution screens & CTA.",
    },
    {
        "id": "comparison_ad",
        "name": "Before / After Comparison",
        "description": "High-contrast split comparison slider paired with social proof badge grid & metrics.",
    },
    {
        "id": "dev_spotlight",
        "name": "Developer / API Spotlight",
        "description": "Interactive syntax-highlighted IDE typing + Copy click, workflow status & stack strip.",
    },
    {
        "id": "screen_recording_reel",
        "name": "Screen Recording Auto-Editor",
        "description": "Extracts active moments from a full screen recording and wraps them with auto-zoom & pacing.",
    },
]

SCENE_TYPES = [
    {"id": "brand_wipe", "name": "Brand Flash / Outro", "description": "Full-bleed accent wipe with oversized title, glow & sparkles."},
    {"id": "kinetic_statement", "name": "Statement / Hook", "description": "Tag pill + character-spring sentence + tilted sticker highlight."},
    {"id": "showcase_3d", "name": "3D Orbit + Callout Pins", "description": "True 3D tilted UI orbiting with animated leader-line callouts."},
    {"id": "ui_explode", "name": "UI Component Slicer (Z-Lift)", "description": "Auto-extracts cards from your screenshot & lifts them forward in depth."},
    {"id": "card_pop", "name": "Staggered Card Pop", "description": "Glass/brutal/torn-paper feature cards popping sequentially + stamp."},
    {"id": "feature_ticker", "name": "Feature Marquee Ticker", "description": "Dual opposite-scrolling feature pills with bold headline."},
    {"id": "split_compare", "name": "Before / After Split", "description": "Interactive vertical divider sweeping from Before pain to After UI."},
    {"id": "logo_parade", "name": "Social Proof / Ecosystem", "description": "Animated partner monogram badge grid + vector star rating."},
    {"id": "code_snippet", "name": "IDE Code + Copy Click", "description": "Syntax-highlighted code typing reveal with interactive Copy click."},
    {"id": "browser_sim", "name": "Interactive Device Sim", "description": "Browser/laptop/phone frame with cursor zoom, status flips, or counters."},
    {"id": "screenshot_scroll", "name": "Full-Page Ken Burns", "description": "Smoothly scrolls & zooms a tall website screenshot inside device shell."},
    {"id": "bento_grid", "name": "Bento Screenshot Collage", "description": "Animated multi-screenshot grid showcase."},
    {"id": "video_clip", "name": "Screen Recording Clip", "description": "Plays an extracted screen-recording highlight with auto-zoom onto action."},
    {"id": "typing_cta", "name": "Typing Form -> Success", "description": "Types input live, cursor clicks button, morphs into glowing confirmation."},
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
        "status": "ready",
        "description": "Fast numbered reasons countdown with bouncy cards, marquee & CTA.",
    },
    {
        "id": "changelog_reel",
        "name": "Release / Changelog Reel",
        "status": "ready",
        "description": "Turn new release updates & fixes into a punchy shipping reel.",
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
    default_device = "phone" if req.aspect_ratio == "9:16" else "laptop"

    # --- TEMPLATE MODES (Listicle Short & Changelog Reel) ---
    if req.template == "listicle_short":
        t_scenes: list[SceneInput] = [
            SceneInput(
                id="sc_list_intro",
                kind="brand_wipe",
                duration=2.2,
                transition="zoom_through",
                headline=f"TOP {max(3, len(card_items))}",
                subtext=f"reasons teams use",
                highlight=name,
                badge="TOP REASONS",
            ),
        ]
        for idx, item in enumerate(card_items[:4]):
            t_scenes.append(
                SceneInput(
                    id=f"sc_list_{idx + 1}",
                    kind="kinetic_statement",
                    duration=2.5,
                    transition="morph_circle" if idx == len(card_items[:4]) - 1 else "slide_left",
                    badge=f"#{idx + 1}",
                    headline=item["title"],
                    highlight=item["desc"][:34] if item["desc"] else name,
                    narration=f"Number {idx + 1}: {item['title']}",
                )
            )
        t_scenes.append(
            SceneInput(
                id="sc_list_marquee",
                kind="feature_ticker",
                duration=3.0,
                transition="color_wipe",
                badge="ALL INCLUDED",
                headline=tagline,
                items=card_items,
            )
        )
        t_scenes.append(
            SceneInput(
                id="sc_list_outro",
                kind="brand_wipe",
                duration=2.4,
                transition="none",
                headline=name.upper(),
                subtext=req.cta_text.strip() or "try it free today",
                highlight=clean_url,
            )
        )
        return t_scenes

    if req.template == "changelog_reel":
        first_id = shot_meta[0][0] if shot_meta else None
        first_meta = shot_meta[0][1] if shot_meta else {"hotspot_x": 0.55, "hotspot_y": 0.45}
        c_scenes: list[SceneInput] = [
            SceneInput(
                id="sc_cl_intro",
                kind="brand_wipe",
                duration=2.3,
                transition="morph_circle",
                headline=name.upper(),
                subtext="what's new in",
                highlight="v2.0 release",
                badge="CHANGELOG",
            ),
            SceneInput(
                id="sc_cl_cards",
                kind="card_pop",
                duration=3.0,
                transition="zoom_through",
                items=card_items[:3],
                stamp="shipped today.",
            ),
            SceneInput(
                id="sc_cl_split",
                kind="split_compare",
                duration=3.2,
                transition="slide_left",
                headline="Faster, cleaner & automatic",
                image_id=first_id,
                items=[
                    {"before": "Manual exports", "after": card_items[0]["title"]},
                    {"before": "Static slides", "after": card_items[1]["title"] if len(card_items) > 1 else "Real motion"},
                    {"before": "Long setup", "after": "One-click launch"},
                ],
            ),
            SceneInput(
                id="sc_cl_demo",
                kind="browser_sim",
                duration=3.4,
                transition="color_wipe",
                headline="Try the update live",
                badge="RELEASE v2",
                device_frame=default_device,
                sim_mode="screenshot_walkthrough" if first_id else "status_flip",
                browser_url=clean_url,
                image_id=first_id,
                hotspot_x=first_meta["hotspot_x"],
                hotspot_y=first_meta["hotspot_y"],
                items=[{"label": c["title"], "before": "v1.0", "after": "NEW"} for c in card_items[:3]],
                button_label="Deploy Update",
                success_text="Updated!",
            ),
            SceneInput(
                id="sc_cl_outro",
                kind="brand_wipe",
                duration=2.4,
                transition="none",
                headline=name.upper(),
                subtext=req.cta_text.strip() or "explore the changelog",
                highlight=clean_url,
            ),
        ]
        return c_scenes

    # --- FORM 0A: 3D ORBIT & UI COMPONENT SLICER ---
    if form == "orbit_3d":
        first_id = shot_meta[0][0] if shot_meta else None
        first_meta = shot_meta[0][1] if shot_meta else {"hotspot_x": 0.55, "hotspot_y": 0.45, "regions": []}
        second_id = shot_meta[1][0] if len(shot_meta) > 1 else first_id
        second_meta = shot_meta[1][1] if len(shot_meta) > 1 else first_meta
        return [
            SceneInput(
                id="sc_3d_intro",
                kind="brand_wipe",
                duration=2.3,
                transition="morph_circle",
                headline=name.upper(),
                subtext="crafted in depth",
                highlight=highlight.lower() if len(highlight) <= 18 else "interactive view",
                badge="3D SHOWCASE",
            ),
            SceneInput(
                id="sc_3d_orbit",
                kind="showcase_3d",
                duration=3.8,
                transition="zoom_through",
                badge="3D CALLOUTS",
                headline=f"Inside {name}'s interface",
                browser_url=clean_url,
                image_id=first_id,
                regions=first_meta.get("regions", []),
                items=card_items[:3],
            ),
            SceneInput(
                id="sc_3d_explode",
                kind="ui_explode",
                duration=3.6,
                transition="slide_left",
                headline="Key modules pulled right from the UI",
                image_id=second_id,
                regions=second_meta.get("regions", []),
                items=card_items[:3],
            ),
            SceneInput(
                id="sc_3d_ticker",
                kind="feature_ticker",
                duration=2.9,
                transition="color_wipe",
                badge="SHIP FASTER",
                headline=tagline,
                items=card_items,
            ),
            SceneInput(
                id="sc_3d_outro",
                kind="brand_wipe",
                duration=2.5,
                transition="none",
                headline=name.upper(),
                subtext=req.cta_text.strip() or "try it free today",
                highlight=clean_url,
            ),
        ]

    # --- FORM 0B: TACTILE PAPER CRAFT & STOP-MOTION COLLAGE ---
    if form == "craft_collage":
        first_id = shot_meta[0][0] if shot_meta else None
        first_meta = shot_meta[0][1] if shot_meta else {"regions": []}
        return [
            SceneInput(
                id="sc_craft_hook",
                kind="kinetic_statement",
                duration=2.6,
                transition="wavy_curtain",
                badge="HANDCRAFTED",
                headline=hook,
                highlight=f"made for humans.",
            ),
            SceneInput(
                id="sc_craft_cards",
                kind="card_pop",
                duration=3.2,
                transition="slide_left",
                items=card_items[:3],
                stamp=f"built with {name}",
            ),
            SceneInput(
                id="sc_craft_explode",
                kind="ui_explode",
                duration=3.5,
                transition="morph_circle",
                headline="See every real piece snap into place",
                image_id=first_id,
                regions=first_meta.get("regions", []),
                items=card_items[:3],
            ),
            SceneInput(
                id="sc_craft_orbit",
                kind="showcase_3d",
                duration=3.6,
                transition="color_wipe",
                badge="LIVE CUTOUT",
                headline=tagline,
                browser_url=clean_url,
                image_id=first_id,
                regions=first_meta.get("regions", []),
                items=card_items[:3],
            ),
            SceneInput(
                id="sc_craft_outro",
                kind="brand_wipe",
                duration=2.5,
                transition="none",
                headline=name.upper(),
                subtext=req.cta_text.strip() or "try it today",
                highlight=clean_url,
            ),
        ]

    # --- FORM 5: SCREEN RECORDING AUTO-EDITOR ---
    if form == "screen_recording_reel" and req.recording_id and req.highlight_clips:
        scenes: list[SceneInput] = [
            SceneInput(
                id="sc_rec_intro",
                kind="kinetic_statement",
                duration=2.4,
                transition="zoom_through",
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
                    device_frame="laptop" if (idx % 2 == 0 and req.aspect_ratio != "9:16") else "browser",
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
                transition="zoom_through",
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
                frame_style = "phone" if req.aspect_ratio == "9:16" else ("laptop" if idx % 2 == 0 else "browser")
                if meta["is_tall"]:
                    scenes.append(
                        SceneInput(
                            id=f"sc_scroll_{idx+1}",
                            kind="screenshot_scroll",
                            duration=3.8,
                            transition="morph_circle" if is_last else "slide_left",
                            badge=f"0{idx+1}",
                            headline=feat_lbl,
                            subtext=feat_desc,
                            device_frame=frame_style,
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
                            transition="morph_circle" if is_last else "slide_left",
                            badge=f"0{idx+1} · {feat_lbl}",
                            headline=feat_lbl,
                            device_frame=frame_style,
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
                    device_frame=default_device,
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
                transition="morph_circle",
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
                id="sc_bento_ticker",
                kind="feature_ticker",
                duration=3.2,
                transition="zoom_through",
                badge="EVERYTHING CONNECTED",
                headline=f"Built inside {name}",
                items=card_items,
            ),
            SceneInput(
                id="sc_bento_metrics",
                kind="browser_sim",
                duration=3.4,
                transition="color_wipe",
                badge="IMPACT",
                headline=f"Why teams pick {name}",
                device_frame="browser",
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
        first_id = shot_meta[0][0] if shot_meta else None
        first_meta = shot_meta[0][1] if shot_meta else {"hotspot_x": 0.55, "hotspot_y": 0.45, "is_tall": False}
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
                id="sc_ps_compare",
                kind="split_compare",
                duration=3.4,
                transition="slide_left",
                headline="Old manual slog vs Automated flow",
                image_id=first_id,
                items=[
                    {"before": "Repetitive busywork", "after": card_items[0]["title"]},
                    {"before": "Broken spreadsheets", "after": card_items[1]["title"] if len(card_items) > 1 else "Live sync"},
                    {"before": "Slow handoffs", "after": "Instant share"},
                ],
            ),
            SceneInput(
                id="sc_ps_cards",
                kind="card_pop",
                duration=3.0,
                transition="zoom_through",
                items=card_items[:3],
                stamp=f"with {name}.",
            ),
        ]
        if shot_meta:
            scenes.append(
                SceneInput(
                    id="sc_ps_shot",
                    kind="screenshot_scroll" if first_meta["is_tall"] else "browser_sim",
                    duration=3.5,
                    transition="color_wipe",
                    badge="THE FIX",
                    headline=tagline,
                    device_frame=default_device,
                    browser_url=clean_url,
                    image_id=first_id,
                    sim_mode="screenshot_walkthrough",
                    hotspot_x=first_meta["hotspot_x"],
                    hotspot_y=first_meta["hotspot_y"],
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

    # --- FORM 5B: BEFORE / AFTER COMPARISON AD ---
    if form == "comparison_ad":
        first_id = shot_meta[0][0] if shot_meta else None
        return [
            SceneInput(
                id="sc_cmp_hook",
                kind="kinetic_statement",
                duration=2.5,
                transition="slide_left",
                badge="WHY SWITCH",
                headline=hook,
                highlight=f"upgrade to {name}",
                narration=hook,
            ),
            SceneInput(
                id="sc_cmp_split",
                kind="split_compare",
                duration=3.6,
                transition="morph_circle",
                headline=f"The {name} difference",
                image_id=first_id,
                items=[
                    {"before": "Slow legacy tools", "after": card_items[0]["title"]},
                    {"before": "Complex config", "after": card_items[1]["title"] if len(card_items) > 1 else "Zero setup"},
                    {"before": "Opaque metrics", "after": "Live insights"},
                ],
            ),
            SceneInput(
                id="sc_cmp_metrics",
                kind="browser_sim",
                duration=3.2,
                transition="zoom_through",
                badge="BENCHMARK",
                headline="Proven speed & reliability",
                device_frame="browser",
                sim_mode="metric_counter",
                browser_url=clean_url,
                items=[
                    {"label": card_items[0]["title"], "after": "4.2x"},
                    {"label": card_items[1]["title"] if len(card_items) > 1 else "Uptime", "after": "99.9%"},
                    {"label": "Time Saved", "after": "82%"},
                ],
            ),
            SceneInput(
                id="sc_cmp_logos",
                kind="logo_parade",
                duration=2.9,
                transition="color_wipe",
                headline=f"Trusted by fast-moving teams",
                subtext=f"Rated 4.9/5 on {name}",
            ),
            SceneInput(
                id="sc_cmp_outro",
                kind="brand_wipe",
                duration=2.5,
                transition="none",
                headline=name.upper(),
                subtext=req.cta_text.strip() or "switch in 60 seconds",
                highlight=clean_url,
            ),
        ]

    # --- FORM 6: DEVELOPER / CLI / API SPOTLIGHT ---
    if form == "dev_spotlight":
        first_id = shot_meta[0][0] if shot_meta else None
        slug = name.lower().replace(" ", "-")
        code_items = [
            {"title": f'import {{ client }} from "{slug}";'},
            {"title": ""},
            {"title": f"const sdk = client({{ env: 'prod' }});"},
            {"title": "// Trigger workflow with zero boilerplate"},
            {"title": f"const job = await sdk.run('{card_items[0]['title'].lower()}');"},
            {"title": 'console.log("Deployed:", job.url);'},
        ]
        return [
            SceneInput(
                id="sc_dev_intro",
                kind="brand_wipe",
                duration=2.3,
                transition="zoom_through",
                headline=name.upper(),
                subtext="built for builders",
                highlight="ship via API",
                badge="DEV RELEASE",
            ),
            SceneInput(
                id="sc_dev_code",
                kind="code_snippet",
                duration=4.0,
                transition="slide_left",
                headline="Integrate in 5 lines of code",
                browser_url=f"{slug}.ts",
                items=code_items,
            ),
            SceneInput(
                id="sc_dev_sim",
                kind="browser_sim",
                duration=3.6,
                transition="morph_circle",
                headline="Instant execution pipeline",
                badge="API READY",
                device_frame="laptop" if req.aspect_ratio != "9:16" else "phone",
                sim_mode="screenshot_walkthrough" if first_id else "status_flip",
                browser_url=f"api.{clean_url}",
                image_id=first_id,
                items=[{"label": c["title"], "before": "QUEUED", "after": "200 OK"} for c in card_items[:3]],
                button_label="Run Request",
                success_text="200 OK · Live",
            ),
            SceneInput(
                id="sc_dev_ticker",
                kind="feature_ticker",
                duration=2.9,
                transition="color_wipe",
                badge="SDK & CLI",
                headline=tagline,
                items=card_items,
            ),
            SceneInput(
                id="sc_dev_outro",
                kind="brand_wipe",
                duration=2.5,
                transition="none",
                headline=name.upper(),
                subtext=req.cta_text.strip() or "read the docs",
                highlight=clean_url,
            ),
        ]

    # --- FORM 4: KINETIC LAUNCH REEL (Default fallback) ---
    has_shot = bool(shot_meta)
    first_id, first_meta = shot_meta[0] if has_shot else (None, {"hotspot_x": 0.55, "hotspot_y": 0.45})
    return [
        SceneInput(
            id="sc_intro",
            kind="brand_wipe",
            duration=2.4,
            transition="morph_circle",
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
            id="sc_ticker",
            kind="feature_ticker",
            duration=2.9,
            transition="zoom_through",
            badge="CAPABILITIES",
            headline=tagline,
            items=card_items,
        ),
        SceneInput(
            id="sc_browser",
            kind="browser_sim",
            duration=4.0,
            transition="color_wipe",
            headline="watch it in action.",
            badge="live preview",
            device_frame=default_device,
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
            id="sc_logos",
            kind="logo_parade",
            duration=2.8,
            transition="slide_left",
            headline=f"Built for teams shipping with {name}",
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
        out.append(SfxEvent(time=round(t0 + 0.04, 3), kind="bass_drop"))
        out.append(SfxEvent(time=round(t0 + 0.42, 3), kind="sparkle"))
        out.append(SfxEvent(time=round(t0 + 0.52, 3), kind="pop"))
    elif sc.kind == "kinetic_statement":
        out.append(SfxEvent(time=round(t0 + 0.08, 3), kind="slide_in"))
        out.append(SfxEvent(time=round(t0 + 0.72, 3), kind="sparkle"))
    elif sc.kind == "card_pop":
        n_cards = max(1, min(4, len(sc.items) or 3))
        for i in range(n_cards):
            out.append(SfxEvent(time=round(t0 + 0.22 + i * 0.34, 3), kind="pop"))
        if sc.stamp:
            out.append(SfxEvent(time=round(t0 + 0.40 + n_cards * 0.34, 3), kind="notification"))
    elif sc.kind == "feature_ticker":
        out.append(SfxEvent(time=round(t0 + 0.12, 3), kind="slide_in"))
        out.append(SfxEvent(time=round(t0 + 0.48, 3), kind="snap"))
    elif sc.kind == "split_compare":
        out.append(SfxEvent(time=round(t0 + 0.35, 3), kind="slide_in"))
        out.append(SfxEvent(time=round(t0 + sc.duration * 0.55, 3), kind="snap"))
    elif sc.kind == "logo_parade":
        for i in range(4):
            out.append(SfxEvent(time=round(t0 + 0.15 + i * 0.18, 3), kind="snap"))
        out.append(SfxEvent(time=round(t0 + 0.88, 3), kind="ding"))
    elif sc.kind == "code_snippet":
        out.append(SfxEvent(time=round(t0 + 0.12, 3), kind="pop"))
        for k in range(6):
            out.append(SfxEvent(time=round(t0 + 0.28 + k * 0.22, 3), kind="key"))
        copy_t = t0 + sc.duration * 0.68
        out.append(SfxEvent(time=round(copy_t, 3), kind="click"))
        out.append(SfxEvent(time=round(copy_t + 0.12, 3), kind="ding"))
    elif sc.kind == "browser_sim":
        if sc.sim_mode == "status_flip":
            for i in range(max(2, min(4, len(sc.items) or 3))):
                out.append(SfxEvent(time=round(t0 + 0.55 + i * 0.28, 3), kind="pop"))
            out.append(SfxEvent(time=round(t0 + sc.duration * 0.62, 3), kind="click"))
            out.append(SfxEvent(time=round(t0 + sc.duration * 0.78, 3), kind="chime"))
        elif sc.sim_mode == "screenshot_walkthrough":
            out.append(SfxEvent(time=round(t0 + sc.duration * 0.36, 3), kind="click"))
            out.append(SfxEvent(time=round(t0 + sc.duration * 0.44, 3), kind="notification"))
        else:
            out.append(SfxEvent(time=round(t0 + 0.45, 3), kind="pop"))
            out.append(SfxEvent(time=round(t0 + 1.45, 3), kind="ding"))
    elif sc.kind in ("screenshot_scroll", "bento_grid"):
        out.append(SfxEvent(time=round(t0 + 0.18, 3), kind="slide_in"))
        out.append(SfxEvent(time=round(t0 + 0.55, 3), kind="pop"))
    elif sc.kind == "showcase_3d":
        out.append(SfxEvent(time=round(t0 + 0.14, 3), kind="slide_in"))
        for i in range(min(3, max(2, len(sc.regions) or 3))):
            out.append(SfxEvent(time=round(t0 + 0.38 + i * 0.45, 3), kind="snap"))
        out.append(SfxEvent(time=round(t0 + 1.35, 3), kind="notification"))
    elif sc.kind == "ui_explode":
        out.append(SfxEvent(time=round(t0 + 0.12, 3), kind="bass_drop"))
        for i in range(min(3, max(2, len(sc.regions) or 3))):
            out.append(SfxEvent(time=round(t0 + 0.25 + i * 0.38, 3), kind="pop"))
        out.append(SfxEvent(time=round(t0 + 1.35, 3), kind="sparkle"))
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

    if sc.transition in ("color_wipe", "wavy_curtain", "slide_left", "zoom_through", "morph_circle"):
        out.append(SfxEvent(time=round(max(0.0, t0 + sc.duration - 0.28), 3), kind="whoosh"))


def _snap_to_beat(dur: float, bpm: float, enabled: bool) -> float:
    if not enabled or bpm <= 0.0:
        return round(dur, 2)
    beat_dur = 60.0 / bpm
    beats = max(3, int(round(dur / beat_dur)))
    snapped = beats * beat_dur
    while snapped < 1.5:
        snapped += beat_dur
    return round(snapped, 2)


def build_storyboard(
    req: PromoRequest,
    audio_dir: Path | None = None,
    synthesize_audio: bool = False,
    uploads_dir: Path | None = None,
) -> Storyboard:
    width, height = RESOLUTIONS.get((req.aspect_ratio, req.quality), (960, 540))
    theme = _resolve_theme(req, uploads_dir=uploads_dir)
    scene_inputs = req.scenes if req.scenes else build_default_scenes(req, uploads_dir=uploads_dir)

    bpm = get_bpm_for_style(req.music_style)
    sync_active = bool(req.beat_sync and req.music_enabled and req.music_style != "none")

    scenes: list[SceneSpec] = []
    sfx_events: list[SfxEvent] = []
    cursor = 0.0

    region_cache: dict[str, list[dict]] = {}
    for idx, item in enumerate(scene_inputs):
        audio_path_str = None
        dur = float(item.duration)
        if synthesize_audio and req.voice_enabled and audio_dir is not None and item.narration.strip():
            wav_path = audio_dir / f"scene_{idx}.wav"
            speech_dur = synthesize_wav(item.narration, wav_path, rate=req.voice_rate, voice_name=req.voice_name)
            dur = round(max(dur, speech_dur + 0.45), 2)
            audio_path_str = str(wav_path)

        resolved_img = item.image_id or (
            req.image_ids[0]
            if (item.kind in ("browser_sim", "screenshot_scroll", "split_compare", "showcase_3d", "ui_explode") and req.image_ids)
            else None
        )
        resolved_regions = list(item.regions or [])
        if not resolved_regions and item.kind in ("showcase_3d", "ui_explode") and resolved_img and uploads_dir:
            if resolved_img not in region_cache and (uploads_dir / resolved_img).exists():
                try:
                    region_cache[resolved_img] = analyze_screenshot(uploads_dir / resolved_img).get("regions", [])
                except Exception:
                    region_cache[resolved_img] = []
            resolved_regions = region_cache.get(resolved_img, [])

        dur = _snap_to_beat(dur, bpm, sync_active)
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
            device_frame=item.device_frame,
            browser_url=item.browser_url or req.cta_url or f"{req.product_name.lower()}.app",
            typing_placeholder=item.typing_placeholder,
            typing_text=item.typing_text,
            button_label=item.button_label,
            success_text=item.success_text,
            image_id=resolved_img,
            image_ids=item.image_ids or req.image_ids,
            hotspot_x=item.hotspot_x,
            hotspot_y=item.hotspot_y,
            regions=resolved_regions,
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

    total_dur = round(cursor, 2)
    return Storyboard(
        id=uuid.uuid4().hex[:12],
        template=req.template,
        video_form=req.video_form,
        style_pack=req.style_pack,
        width=width,
        height=height,
        fps=req.fps,
        total_duration=total_dur,
        bpm=bpm,
        beat_grid=compute_beat_grid(total_dur, bpm) if sync_active else [],
        theme=theme,
        scenes=scenes,
        sfx_events=sorted(sfx_events, key=lambda e: e.time),
        logo_id=req.logo_id,
        cta_url=req.cta_url,
        product_name=req.product_name,
    )
