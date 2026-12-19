from __future__ import annotations

import uuid
from pathlib import Path

from .explainer_parser import parse_explainer_text, pick_icon
from .local_llm import parse_explainer_smart
from .models import PromoRequest, SceneInput, SceneSpec, SfxEvent, Storyboard
from .tts import analyze_music_beats, compute_beat_grid, estimate_speech_duration, get_bpm_for_style, synthesize_wav
from .vision import analyze_screenshot, classify_site_category, extract_palette_from_images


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
    "vox_editorial": {
        "id": "vox_editorial",
        "name": "Vox Editorial Ink",
        "description": "Warm newsprint grid, bold ink borders & documentary highlighter callouts.",
        "bg_top": "#F8F3E8",
        "bg_bottom": "#EBE2CF",
        "dot_color": "#CBC0AA",
        "surface": "#FFFDF8",
        "border": "#181410",
        "border_width": 3,
        "shadow_offset": 4,
        "shadow_color": "#181410",
        "text": "#14110F",
        "muted": "#5C5349",
        "accent": "#F59E0B",
        "accent_text": "#14110F",
        "success": "#0D9488",
        "card_palette": ["#FDE68A", "#BAE6FD", "#FECACA", "#BBF7D0"],
        "wipe_bg": "#F59E0B",
        "wipe_text": "#14110F",
        "curtain_color": "#181410",
    },
    "blueprint_tech": {
        "id": "blueprint_tech",
        "name": "System Blueprint Grid",
        "description": "Deep navy technical canvas with glowing cyan node connectors & schematics.",
        "bg_top": "#071122",
        "bg_bottom": "#0D1E3B",
        "dot_color": "#1E3A5F",
        "surface": "#0F2242",
        "border": "#38BDF8",
        "border_width": 2,
        "shadow_offset": 0,
        "shadow_color": "#000000",
        "text": "#F0F9FF",
        "muted": "#93C5FD",
        "accent": "#22D3EE",
        "accent_text": "#05192D",
        "success": "#34D399",
        "card_palette": ["#0EA5E9", "#2563EB", "#0D9488", "#6366F1"],
        "wipe_bg": "#22D3EE",
        "wipe_text": "#05192D",
        "curtain_color": "#020617",
    },
}

VIDEO_FORMS = [
    {
        "id": "explainer_workflow",
        "name": "Topic: Animated Workflow",
        "description": "Reads any process text & builds an animated node-and-pipe flowchart + voiceover.",
    },
    {
        "id": "explainer_timeline",
        "name": "Topic: Timeline & Rollout",
        "description": "Maps dates, bills, policy phases & historical progressions on a moving scrubber.",
    },
    {
        "id": "explainer_debate",
        "name": "Topic: Debate & Trade-offs",
        "description": "Compares opposing arguments, policy impacts & real metrics side by side.",
    },
    {
        "id": "explainer_concept",
        "name": "Topic: Concept Breakdown",
        "description": "Radiating hub-and-spoke diagram summarizing core pillars & takeaway for any subject.",
    },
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
    {"id": "flow_diagram", "name": "Workflow Node Pipeline", "description": "Connected diagram nodes with vector icons, glowing pulses & edge actions."},
    {"id": "timeline_track", "name": "Milestone Timeline Scrubber", "description": "Animated spine & moving playhead popping chronological stages/years."},
    {"id": "concept_map", "name": "Hub-and-Spoke Concept Web", "description": "Central topic radiating smooth animated connectors to key concept pillars."},
    {"id": "chart_spotlight", "name": "Animated Stat Bar Chart", "description": "Data bars climbing smoothly to percentages & numbers parsed from text."},
    {"id": "debate_split", "name": "Two-Sides Debate / Impact", "description": "Editorial dual-column comparison highlighting pros/cons or cause vs effect."},
    {"id": "dot_matrix", "name": "Dot-Matrix Stat Reveal", "description": "Animated glowing tile grid + oversized hero number & impact hook."},
    {"id": "checklist_pop", "name": "Animated Checklist Stamp", "description": "Rows slide in sequentially and stamp crisp vector checkmarks beat-by-beat."},
    {"id": "counter_ticker", "name": "Counter & Year/Step Ticker", "description": "Rapid hero fraction counter (e.g. 3/8 -> 8/8) + glowing step pill strip."},
    {"id": "brand_wipe", "name": "Brand Flash / Topic Outro", "description": "Full-bleed accent wipe with oversized title, glow & sparkles."},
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
        "id": "topic_explainer",
        "name": "Topic / Workflow Explainer",
        "status": "ready",
        "description": "Turns plain text on tech, politics, finance, or science into animated diagrams + voiceover.",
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


def _short_line(text: str, max_chars: int = 56) -> str:
    clean = " ".join((text or "").split())
    if len(clean) <= max_chars:
        return clean
    cut = clean[: max_chars - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(".,;:- ")


def _semantic_highlight(req_highlight: str, name: str, cat: str, v: int = 0) -> tuple[str, str]:
    subtexts = {
        "community": ["made for", "connecting", "built with"],
        "dev_tool": ["built for", "engineered for", "shipped for"],
        "design_craft": ["crafted for", "made for", "styled for"],
        "analytics": ["clarity for", "built for", "tuned for"],
        "commerce": ["designed for", "made for", "ready for"],
        "saas": ["built for", "made for", "powered for"],
    }
    highlights = {
        "community": ["your campus", "real peers", "campus life"],
        "dev_tool": ["fast builders", "clean APIs", "zero config"],
        "design_craft": ["bold creators", "visual flow", "studio craft"],
        "analytics": ["live clarity", "real signals", "fast answers"],
        "commerce": ["every drop", "smart carts", "brand growth"],
        "saas": ["modern teams", "daily flow", "fast shipping"],
    }
    sub_list = subtexts.get(cat, subtexts["saas"])
    hl_list = highlights.get(cat, highlights["saas"])
    subtext = sub_list[v % len(sub_list)]

    explicit = " ".join((req_highlight or "").split()).strip()
    name_low = name.strip().lower()
    if explicit and explicit.lower() != name_low and name_low not in explicit.lower() and len(explicit) <= 20:
        hl = explicit.lower()
    else:
        hl = hl_list[v % len(hl_list)]
        if hl.lower() == name_low or name_low in hl.lower():
            hl = "what's next"
    return subtext, hl


def _domain_metric_items(cat: str, name: str, card_items: list[dict], v: int) -> tuple[str, str, list[dict]]:
    t0 = _short_line(card_items[0]["title"], 18) if card_items else "Core Flow"
    t1 = _short_line(card_items[1]["title"], 18) if len(card_items) > 1 else "Speed"
    presets = {
        "community": ("CAMPUS PULSE", f"Inside {name} today", [{"label": t0, "after": "10k+"}, {"label": "Active circles", "after": "120+"}, {"label": "Verified peers", "after": "99%"}]),
        "dev_tool": ("BENCHMARK", f"Engineered with {name}", [{"label": t0, "after": "4.2x"}, {"label": "Cold start", "after": "< 40ms"}, {"label": "Uptime SLA", "after": "99.9%"}]),
        "design_craft": ("STUDIO OUTPUT", f"Created in {name}", [{"label": t0, "after": "60fps"}, {"label": "Export master", "after": "4K HD"}, {"label": "Render speed", "after": "< 15s"}]),
        "analytics": ("LIVE SIGNAL", "Real-time clarity", [{"label": t0, "after": "< 1s"}, {"label": "Accuracy", "after": "99.9%"}, {"label": "Setup time", "after": "2m"}]),
        "commerce": ("CONVERSION", f"Growing with {name}", [{"label": t0, "after": "+38%"}, {"label": "Checkout", "after": "0.9s"}, {"label": "Lift", "after": "3.1x"}]),
        "saas": ("IMPACT", f"How {name} scales", [{"label": t0, "after": "3.4x"}, {"label": t1, "after": "94%"}, {"label": "Setup", "after": "< 1m"}]),
    }
    badge, headline, items = presets.get(cat, presets["saas"])
    if v % 2 == 1 and len(items) == 3:
        items = [items[1], items[0], items[2]]
    return badge, headline, items


def _domain_compare_items(cat: str, name: str, card_items: list[dict]) -> tuple[str, list[dict]]:
    t0 = _short_line(card_items[0]["title"], 22) if card_items else "Instant flow"
    t1 = _short_line(card_items[1]["title"], 22) if len(card_items) > 1 else "Live sync"
    presets = {
        "community": (
            f"Campus life before & after {name}",
            [
                {"before": "Scattered group chats", "after": t0},
                {"before": "Dead noticeboards", "after": t1},
                {"before": "Missed updates", "after": "Verified feed"},
            ],
        ),
        "dev_tool": (
            f"Manual glue vs {name}",
            [
                {"before": "Fragile scripts", "after": t0},
                {"before": "Slow CI waits", "after": t1},
                {"before": "Blind logs", "after": "Live traces"},
            ],
        ),
        "design_craft": (
            "Static decks vs living craft",
            [
                {"before": "Flat templates", "after": t0},
                {"before": "Hours keyframing", "after": t1},
                {"before": "Same generic look", "after": "Custom rhythm"},
            ],
        ),
        "analytics": (
            "Guesswork vs live clarity",
            [
                {"before": "Delayed CSVs", "after": t0},
                {"before": "Blind funnels", "after": t1},
                {"before": "Manual reports", "after": "Live alerts"},
            ],
        ),
        "commerce": (
            "Slow stores vs instant buy",
            [
                {"before": "Leaky carts", "after": t0},
                {"before": "Clunky browse", "after": t1},
                {"before": "Hidden dropoff", "after": "Higher conversion"},
            ],
        ),
    }
    return presets.get(
        cat,
        (
            f"Old manual slog vs {name}",
            [
                {"before": "Repetitive busywork", "after": t0},
                {"before": "Broken spreadsheets", "after": t1},
                {"before": "Slow handoffs", "after": "Instant share"},
            ],
        ),
    )


def _domain_logos(cat: str, name: str, card_items: list[dict]) -> tuple[str, list[dict], str]:
    if cat == "community":
        titles = [{"title": _short_line(c["title"], 14)} for c in card_items[:3]]
        titles += [{"title": "Clubs"}, {"title": "Events"}, {"title": "Study"}, {"title": "Peers"}]
        return f"Connected across {name}", titles[:6], "Verified campus spaces"
    if cat == "dev_tool":
        return "Fits your stack", [{"title": "GitHub"}, {"title": "TypeScript"}, {"title": "Docker"}, {"title": "Vercel"}, {"title": "CLI"}, {"title": "REST"}], "Open & extensible"
    if cat == "design_craft":
        return "Built for modern studios", [{"title": "4K Video"}, {"title": "3D Orbit"}, {"title": "UI Slicer"}, {"title": "Paper"}, {"title": "Motion"}, {"title": "Audio"}], "Crafted without templates"
    return f"Teams shipping with {name}", [{"title": "Fast Setup"}, {"title": "Live Sync"}, {"title": "Workflows"}, {"title": "Insights"}, {"title": "API"}, {"title": "Cloud"}], f"Trusted across {name}"


def _build_explainer_scenes(
    req: PromoRequest,
    card_items: list[dict],
    hook: str,
    tagline: str,
    name: str,
    v: int,
) -> list[SceneInput]:
    """Build diagrammatic animated explainer scenes + spoken narration for any topic."""
    parsed: dict | None = dict(req.explainer_data) if isinstance(req.explainer_data, dict) and req.explainer_data else None
    if parsed is None and req.topic_text.strip() and len(req.topic_text.strip().split()) >= 6:
        try:
            parsed = parse_explainer_smart(
                req.topic_text,
                domain_hint=req.topic_domain or "auto",
                length_preset=req.explainer_length or "standard",
                brain_mode=req.brain_mode or "auto",
                model=req.llm_model,
            )
        except Exception:
            parsed = None

    domain = (parsed or {}).get("domain") or (req.topic_domain or "general_topic")
    topic = (parsed or {}).get("topic") or name
    hook_txt = (parsed or {}).get("hook") or hook
    hook_narr = (parsed or {}).get("hook_narration") or f"Here is how {topic} works. {hook_txt}"
    takeaway_txt = (parsed or {}).get("takeaway") or tagline
    takeaway_narr = (parsed or {}).get("takeaway_narration") or f"To recap: {takeaway_txt}"

    steps = list((parsed or {}).get("workflow_steps") or [])
    if not steps:
        steps = [
            {
                "badge": c.get("badge") or f"0{i+1}",
                "title": c["title"],
                "action": "flows to" if i < len(card_items) - 1 else "completes",
                "desc": c["desc"] or c["title"],
                "icon": pick_icon(f"{c['title']} {c['desc']}", domain),
                "narration": f"{c['title']}. {c['desc']}".strip(),
            }
            for i, c in enumerate(card_items[:4])
        ]

    pillars = list((parsed or {}).get("pillars") or [])
    if not pillars:
        pillars = list(steps)

    timeline_items = list((parsed or {}).get("timeline_items") or [])
    has_timeline = len(timeline_items) >= 2

    cmp_items = list((parsed or {}).get("compare_items") or [])
    has_debate = bool(cmp_items)
    cmp_hl = (parsed or {}).get("compare_headline") or f"Key Dynamics in {topic}"
    cmp_left = (parsed or {}).get("compare_left") or "Traditional View"
    cmp_right = (parsed or {}).get("compare_right") or "Core Mechanism"

    stat_items = list((parsed or {}).get("stat_items") or [])

    domain_badge_map = {
        "tech_systems": "TECH EXPLAINER",
        "politics_policy": "POLICY BRIEF",
        "economics_finance": "ECON BREAKDOWN",
        "science_howto": "HOW IT WORKS",
        "general_topic": "DEEP DIVE",
    }
    badge_lbl = domain_badge_map.get(domain, "EXPLAINED")

    flow_narr = (parsed or {}).get("workflow_narration") or " ".join(s.get("narration", s["title"]) for s in steps[:4])
    tl_narr = (parsed or {}).get("timeline_narration") or " ".join(t.get("narration", t["title"]) for t in timeline_items[:4])
    debate_narr = (parsed or {}).get("debate_narration") or " ".join(f"{c['before']} versus {c['after']}." for c in cmp_items[:3])
    pillar_narr = (parsed or {}).get("pillars_narration") or " ".join(p.get("narration", p["title"]) for p in pillars[:3])
    stat_narr = (parsed or {}).get("stat_narration") or "Key figures stand out here."

    sc_hook = SceneInput(
        id="sc_exp_hook",
        kind="kinetic_statement",
        duration=3.2,
        transition="zoom_through",
        badge=badge_lbl,
        headline=hook_txt,
        highlight=topic.lower() if len(topic) <= 22 else "how it works",
        narration=hook_narr,
    )
    sc_intro_wipe = SceneInput(
        id="sc_exp_intro",
        kind="brand_wipe",
        duration=2.8,
        transition="morph_circle",
        badge=badge_lbl,
        headline=topic.upper(),
        subtext="explained simply",
        highlight=badge_lbl.lower(),
        narration=hook_narr,
    )
    t_lower = topic.lower()
    flow_hl = (parsed or {}).get("flow_headline") or (f"{topic} step by step" if (t_lower.startswith(("how ", "why ")) and len(topic) <= 26) else (f"How {topic} works step by step" if len(topic) <= 24 else "How the workflow connects"))
    tl_hl = f"{topic} unfolds" if (t_lower.startswith(("how ", "why ")) and len(topic) <= 30) else (f"How {topic} unfolds" if len(topic) <= 26 else "Key stages over time")

    sc_flow = SceneInput(
        id="sc_exp_flow",
        kind="flow_diagram",
        duration=4.6,
        transition="slide_left",
        badge="WORKFLOW",
        headline=flow_hl,
        items=steps[:4],
        narration=flow_narr,
    )
    sc_timeline = SceneInput(
        id="sc_exp_timeline",
        kind="timeline_track",
        duration=4.5,
        transition="morph_circle",
        badge="TIMELINE",
        headline=tl_hl,
        items=timeline_items[:4],
        narration=tl_narr,
    )
    sc_concept = SceneInput(
        id="sc_exp_concept",
        kind="concept_map",
        duration=4.2,
        transition="color_wipe",
        badge="CORE PILLARS",
        headline=topic,
        subtext=hook_txt,
        items=pillars[:4],
        narration=pillar_narr,
    )
    sc_debate = SceneInput(
        id="sc_exp_debate",
        kind="debate_split",
        duration=4.2,
        transition="slide_left",
        badge="PERSPECTIVES",
        headline=cmp_hl,
        subtext=cmp_left,
        highlight=cmp_right,
        items=cmp_items[:3],
        narration=debate_narr,
    )
    sc_cards = SceneInput(
        id="sc_exp_cards",
        kind="card_pop",
        duration=3.4,
        transition="wavy_curtain",
        items=[{"title": p["title"], "desc": p["desc"], "badge": p.get("badge") or f"0{i+1}"} for i, p in enumerate(pillars[:3])],
        stamp="key takeaways",
        narration=pillar_narr,
    )
    sc_chart = (
        SceneInput(
            id="sc_exp_chart",
            kind="chart_spotlight",
            duration=4.0,
            transition="color_wipe",
            badge="BY THE NUMBERS",
            headline="Numbers mentioned in context",
            items=stat_items[:4],
            narration=stat_narr,
        )
        if stat_items
        else SceneInput(
            id="sc_exp_ticker",
            kind="feature_ticker",
            duration=3.2,
            transition="color_wipe",
            badge="RECAP",
            headline=topic,
            items=pillars[:4],
            narration=pillar_narr,
        )
    )
    sc_outro = SceneInput(
        id="sc_exp_outro",
        kind="brand_wipe",
        duration=2.8,
        transition="none",
        badge="SUMMARY",
        headline=topic.upper(),
        subtext="key takeaway",
        highlight=takeaway_txt[:34] if len(takeaway_txt) <= 34 else badge_lbl.lower(),
        narration=takeaway_narr,
    )

    eff_form = req.video_form if req.video_form in (
        "explainer_workflow",
        "explainer_timeline",
        "explainer_debate",
        "explainer_concept",
    ) else (parsed or {}).get("suggested_form", "explainer_workflow")

    # Respect an explicitly selected structure only when the source has the
    # evidence that structure needs. Otherwise fall back to the available
    # workflow/concept material instead of rendering empty or invented scenes.
    if eff_form == "explainer_timeline" and not has_timeline:
        eff_form = "explainer_workflow" if len(steps) >= 3 else "explainer_concept"
    elif eff_form == "explainer_debate" and not has_debate:
        eff_form = "explainer_workflow" if len(steps) >= 3 else "explainer_concept"

    if eff_form == "explainer_timeline":
        if v == 1:
            middle = sc_debate if has_debate else sc_concept
            return [sc_intro_wipe, sc_timeline, middle, sc_chart, sc_outro]
        if v == 2:
            return [sc_hook, sc_timeline, sc_concept, sc_outro]
        return [sc_hook, sc_timeline, sc_flow, sc_chart, sc_outro]

    if eff_form == "explainer_debate":
        if v == 1:
            return [sc_intro_wipe, sc_debate, sc_concept, sc_flow, sc_outro]
        if v == 2:
            middle = sc_timeline if has_timeline else sc_concept
            return [sc_hook, sc_debate, middle, sc_outro]
        return [sc_hook, sc_debate, sc_chart, sc_cards, sc_outro]

    if eff_form == "explainer_concept":
        if v == 1:
            return [sc_hook, sc_concept, sc_flow, sc_cards, sc_outro]
        if v == 2:
            middle = sc_debate if has_debate else sc_flow
            return [sc_intro_wipe, sc_concept, middle, sc_chart, sc_outro]
        return [sc_intro_wipe, sc_concept, sc_cards, sc_flow, sc_outro]

    # Default: explainer_workflow — keep it focused & non-repetitive (Hook -> Flow -> Chart/Concept -> Summary)
    if v == 1:
        if has_debate:
            return [sc_intro_wipe, sc_flow, sc_debate, sc_cards, sc_outro]
        return [sc_intro_wipe, sc_flow, sc_concept, sc_cards, sc_outro]
    if v == 2:
        return [sc_hook, sc_concept, sc_flow, sc_chart, sc_outro]
    if req.explainer_length == "deep":
        mid = sc_chart if stat_items else sc_concept
        return [sc_hook, sc_flow, mid, sc_cards, sc_outro]
    return [sc_hook, sc_flow, sc_chart if stat_items else sc_concept, sc_outro]


def build_default_scenes(req: PromoRequest, uploads_dir: Path | None = None) -> list[SceneInput]:
    """
    Generate genuinely different video structures based on `video_form`,
    website domain (`site_category`), sequence recipe (`variation`),
    uploaded screenshots (with automatic hotspot & tall-page detection),
    or extracted screen-recording highlight clips.
    """
    name = req.product_name.strip() or "PulseDesk"
    clean_url = req.cta_url.strip() or f"{name.lower().replace(' ', '')}.app"
    raw_tagline = req.tagline.strip() or f"Ship faster with {name}, right in your workflow."
    tagline = _short_line(raw_tagline, 58)
    raw_hook = req.problem_hook.strip() or tagline
    hook = _short_line(raw_hook, 52)

    cat = req.site_category.strip() or classify_site_category(name, raw_tagline, raw_hook)
    v = req.variation % 3
    intro_sub, intro_hl = _semantic_highlight(req.highlight_phrase, name, cat, v)

    feats = req.features or []
    card_items = [
        {"title": _short_line(f.title.strip(), 28), "desc": _short_line(f.description.strip(), 46), "badge": f.badge.strip() or f"0{i+1}"}
        for i, f in enumerate(feats[:4])
        if f.title.strip()
    ]
    if not card_items:
        defaults_by_cat = {
            "community": [
                {"title": "Verified Campus Circles", "desc": "Real students & verified clubs", "badge": "01"},
                {"title": "Live Events & Feed", "desc": "Stay synced with campus life", "badge": "02"},
                {"title": "Peer Spaces", "desc": "Notes, groups, and meetups", "badge": "03"},
            ],
            "dev_tool": [
                {"title": "Typed SDK & CLI", "desc": "Integrate in minutes", "badge": "01"},
                {"title": "Instant Deploys", "desc": "Zero boilerplate setup", "badge": "02"},
                {"title": "Live Telemetry", "desc": "Real-time trace inspection", "badge": "03"},
            ],
        }
        card_items = defaults_by_cat.get(
            cat,
            [
                {"title": "Fast Setup", "desc": "Start in under a minute", "badge": "01"},
                {"title": "Smart Workflow", "desc": "Eliminate repetitive steps", "badge": "02"},
                {"title": "Instant Share", "desc": "Publish anywhere", "badge": "03"},
            ],
        )

    # Inspect uploaded screenshots for hotspots & full-page scroll detection
    shot_meta: list[tuple[str, dict]] = []
    for img_id in req.image_ids[:6]:
        meta = {"is_tall": False, "hotspot_x": 0.55, "hotspot_y": 0.45, "regions": []}
        if uploads_dir and (uploads_dir / img_id).exists():
            try:
                meta = analyze_screenshot(uploads_dir / img_id)
            except Exception:
                pass
        shot_meta.append((img_id, meta))

    def _shot(idx: int) -> tuple[str | None, dict]:
        if not shot_meta:
            return None, {"hotspot_x": 0.55, "hotspot_y": 0.45, "is_tall": False, "regions": []}
        return shot_meta[idx % len(shot_meta)]

    form = req.video_form
    default_device = "phone" if req.aspect_ratio == "9:16" else "laptop"

    if form in ("explainer_workflow", "explainer_timeline", "explainer_debate", "explainer_concept") or req.template == "topic_explainer":
        return _build_explainer_scenes(req, card_items, hook, tagline, name, v)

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

    cta_label = _short_line(req.cta_text.strip() or "try it free today", 24)
    cta_btn = _short_line(req.cta_text.strip() or "GET STARTED", 20).upper()
    domain_email = f"hello@{clean_url.split('/')[0]}" if "." in clean_url else "hello@example.com"
    cmp_hl, cmp_items = _domain_compare_items(cat, name, card_items)
    met_badge, met_hl, met_items = _domain_metric_items(cat, name, card_items, v)
    logo_hl, logo_items, logo_sub = _domain_logos(cat, name, card_items)

    # --- FORM 0A: 3D ORBIT & UI COMPONENT SLICER ---
    if form == "orbit_3d":
        s0_id, s0_meta = _shot(0)
        s1_id, s1_meta = _shot(1)
        s2_id, _ = _shot(2)
        if v == 1:
            return [
                SceneInput(
                    id="sc_3d_hook",
                    kind="kinetic_statement",
                    duration=2.4,
                    transition="zoom_through",
                    badge="INSIDE LOOK",
                    headline=hook,
                    highlight=intro_hl,
                    narration=hook,
                ),
                SceneInput(
                    id="sc_3d_explode",
                    kind="ui_explode",
                    duration=3.6,
                    transition="morph_circle",
                    headline=f"Key parts inside {name}",
                    image_id=s0_id,
                    regions=s0_meta.get("regions", []),
                    items=card_items[:3],
                ),
                SceneInput(
                    id="sc_3d_orbit",
                    kind="showcase_3d",
                    duration=3.8,
                    transition="slide_left",
                    badge="3D ORBIT",
                    headline=tagline,
                    browser_url=clean_url,
                    image_id=s1_id,
                    regions=s1_meta.get("regions", []),
                    items=card_items[:3],
                ),
                SceneInput(
                    id="sc_3d_cards",
                    kind="card_pop",
                    duration=3.0,
                    transition="color_wipe",
                    items=card_items[:3],
                    stamp=f"built on {name}",
                ),
                SceneInput(
                    id="sc_3d_outro",
                    kind="brand_wipe",
                    duration=2.5,
                    transition="none",
                    headline=name.upper(),
                    subtext=cta_label,
                    highlight=clean_url,
                ),
            ]
        if v == 2:
            return [
                SceneInput(
                    id="sc_3d_intro",
                    kind="brand_wipe",
                    duration=2.3,
                    transition="morph_circle",
                    headline=name.upper(),
                    subtext=intro_sub,
                    highlight=intro_hl,
                    badge="REAL UI",
                ),
                SceneInput(
                    id="sc_3d_orbit",
                    kind="showcase_3d",
                    duration=3.8,
                    transition="zoom_through",
                    badge="3D CALLOUTS",
                    headline=f"Explore {name}",
                    browser_url=clean_url,
                    image_id=s0_id,
                    regions=s0_meta.get("regions", []),
                    items=card_items[:3],
                ),
                SceneInput(
                    id="sc_3d_explode",
                    kind="ui_explode",
                    duration=3.5,
                    transition="slide_left",
                    headline="Layers pulled right from the page",
                    image_id=s1_id,
                    regions=s1_meta.get("regions", []),
                    items=card_items[:3],
                ),
                SceneInput(
                    id="sc_3d_compare",
                    kind="split_compare",
                    duration=3.3,
                    transition="color_wipe",
                    headline=cmp_hl,
                    image_id=s2_id,
                    items=cmp_items,
                ),
                SceneInput(
                    id="sc_3d_cta",
                    kind="typing_cta",
                    duration=3.4,
                    transition="none",
                    headline=cta_label.lower(),
                    highlight=intro_hl,
                    typing_placeholder="you@domain.com",
                    typing_text=domain_email,
                    button_label=cta_btn,
                    success_text=clean_url,
                ),
            ]
        return [
            SceneInput(
                id="sc_3d_intro",
                kind="brand_wipe",
                duration=2.3,
                transition="morph_circle",
                headline=name.upper(),
                subtext=intro_sub,
                highlight=intro_hl,
                badge="3D SHOWCASE",
            ),
            SceneInput(
                id="sc_3d_orbit",
                kind="showcase_3d",
                duration=3.8,
                transition="zoom_through",
                badge="3D CALLOUTS",
                headline=f"Inside {name}",
                browser_url=clean_url,
                image_id=s0_id,
                regions=s0_meta.get("regions", []),
                items=card_items[:3],
            ),
            SceneInput(
                id="sc_3d_explode",
                kind="ui_explode",
                duration=3.6,
                transition="slide_left",
                headline="Key modules pulled right from the UI",
                image_id=s1_id,
                regions=s1_meta.get("regions", []),
                items=card_items[:3],
            ),
            SceneInput(
                id="sc_3d_ticker",
                kind="feature_ticker",
                duration=2.9,
                transition="color_wipe",
                badge="HIGHLIGHTS",
                headline=tagline,
                items=card_items,
            ),
            SceneInput(
                id="sc_3d_outro",
                kind="brand_wipe",
                duration=2.5,
                transition="none",
                headline=name.upper(),
                subtext=cta_label,
                highlight=clean_url,
            ),
        ]

    # --- FORM 0B: TACTILE PAPER CRAFT & STOP-MOTION COLLAGE ---
    if form == "craft_collage":
        s0_id, s0_meta = _shot(0)
        s1_id, s1_meta = _shot(1)
        if v == 1:
            return [
                SceneInput(
                    id="sc_craft_intro",
                    kind="brand_wipe",
                    duration=2.3,
                    transition="morph_circle",
                    headline=name.upper(),
                    subtext=intro_sub,
                    highlight=intro_hl,
                    badge="CRAFT EDITION",
                ),
                SceneInput(
                    id="sc_craft_orbit",
                    kind="showcase_3d",
                    duration=3.7,
                    transition="zoom_through",
                    badge="LIVE CUTOUT",
                    headline=tagline,
                    browser_url=clean_url,
                    image_id=s0_id,
                    regions=s0_meta.get("regions", []),
                    items=card_items[:3],
                ),
                SceneInput(
                    id="sc_craft_cmp",
                    kind="split_compare",
                    duration=3.3,
                    transition="slide_left",
                    headline=cmp_hl,
                    image_id=s1_id,
                    items=cmp_items,
                ),
                SceneInput(
                    id="sc_craft_cards",
                    kind="card_pop",
                    duration=3.1,
                    transition="color_wipe",
                    items=card_items[:3],
                    stamp=f"made with {name}",
                ),
                SceneInput(
                    id="sc_craft_outro",
                    kind="brand_wipe",
                    duration=2.5,
                    transition="none",
                    headline=name.upper(),
                    subtext=cta_label,
                    highlight=clean_url,
                ),
            ]
        if v == 2:
            bento_imgs = [img_id for img_id, _ in shot_meta[:4]]
            return [
                SceneInput(
                    id="sc_craft_hook",
                    kind="kinetic_statement",
                    duration=2.5,
                    transition="wavy_curtain",
                    badge="STOP-MOTION",
                    headline=hook,
                    highlight=intro_hl,
                ),
                SceneInput(
                    id="sc_craft_explode",
                    kind="ui_explode",
                    duration=3.5,
                    transition="morph_circle",
                    headline=f"Real pieces from {name}",
                    image_id=s0_id,
                    regions=s0_meta.get("regions", []),
                    items=card_items[:3],
                ),
                SceneInput(
                    id="sc_craft_bento",
                    kind="bento_grid",
                    duration=3.5,
                    transition="slide_left",
                    badge="CUTOUT BOARD",
                    headline=tagline,
                    image_ids=bento_imgs,
                    items=card_items[:3],
                ),
                SceneInput(
                    id="sc_craft_ticker",
                    kind="feature_ticker",
                    duration=2.9,
                    transition="color_wipe",
                    badge="EVERY DETAIL",
                    headline=f"Everything inside {name}",
                    items=card_items,
                ),
                SceneInput(
                    id="sc_craft_cta",
                    kind="typing_cta",
                    duration=3.3,
                    transition="none",
                    headline=cta_label.lower(),
                    highlight=intro_hl,
                    typing_placeholder="you@domain.com",
                    typing_text=domain_email,
                    button_label=cta_btn,
                    success_text=clean_url,
                ),
            ]
        return [
            SceneInput(
                id="sc_craft_hook",
                kind="kinetic_statement",
                duration=2.6,
                transition="wavy_curtain",
                badge="HANDCRAFTED",
                headline=hook,
                highlight=intro_hl,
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
                image_id=s0_id,
                regions=s0_meta.get("regions", []),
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
                image_id=s1_id,
                regions=s1_meta.get("regions", []),
                items=card_items[:3],
            ),
            SceneInput(
                id="sc_craft_outro",
                kind="brand_wipe",
                duration=2.5,
                transition="none",
                headline=name.upper(),
                subtext=cta_label,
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
                highlight=_short_line(tagline, 30),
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
        scenes = []
        if v == 1:
            scenes.append(
                SceneInput(
                    id="sc_tour_intro",
                    kind="brand_wipe",
                    duration=2.3,
                    transition="morph_circle",
                    headline=name.upper(),
                    subtext=intro_sub,
                    highlight=intro_hl,
                    badge="LIVE TOUR",
                    narration=f"Meet {name}. {tagline}",
                )
            )
            if shot_meta:
                s0_id, s0_meta = _shot(0)
                scenes.append(
                    SceneInput(
                        id="sc_tour_3d",
                        kind="showcase_3d",
                        duration=3.6,
                        transition="zoom_through",
                        badge="FIRST LOOK",
                        headline=f"Inside {name}",
                        browser_url=clean_url,
                        image_id=s0_id,
                        regions=s0_meta.get("regions", []),
                        items=card_items[:3],
                    )
                )
        else:
            scenes.append(
                SceneInput(
                    id="sc_tour_intro",
                    kind="kinetic_statement",
                    duration=2.5,
                    transition="zoom_through",
                    badge="WALKTHROUGH",
                    headline=hook,
                    highlight=intro_hl,
                    narration=f"Meet {name}. {tagline}",
                )
            )

        tour_shots = shot_meta[1:4] if (v == 1 and len(shot_meta) > 1) else shot_meta[:4]
        if tour_shots:
            for idx, (img_id, meta) in enumerate(tour_shots):
                feat_lbl = card_items[idx]["title"] if idx < len(card_items) else f"View {idx+1}"
                feat_desc = card_items[idx]["desc"] if idx < len(card_items) else "Interactive product view"
                is_last = idx == len(tour_shots) - 1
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
        if v == 1:
            scenes.append(
                SceneInput(
                    id="sc_tour_ticker",
                    kind="feature_ticker",
                    duration=2.8,
                    transition="color_wipe",
                    badge="HIGHLIGHTS",
                    headline=tagline,
                    items=card_items,
                )
            )
        elif v == 2 and shot_meta:
            sl_id, sl_meta = _shot(len(shot_meta) - 1)
            scenes.append(
                SceneInput(
                    id="sc_tour_explode",
                    kind="ui_explode",
                    duration=3.4,
                    transition="color_wipe",
                    headline=f"Built inside {name}",
                    image_id=sl_id,
                    regions=sl_meta.get("regions", []),
                    items=card_items[:3],
                )
            )

        if v == 2:
            scenes.append(
                SceneInput(
                    id="sc_tour_cta",
                    kind="typing_cta",
                    duration=3.3,
                    transition="none",
                    headline=cta_label.lower(),
                    highlight=intro_hl,
                    typing_placeholder="you@domain.com",
                    typing_text=domain_email,
                    button_label=cta_btn,
                    success_text=clean_url,
                    narration=f"Visit {clean_url}",
                )
            )
        else:
            scenes.append(
                SceneInput(
                    id="sc_tour_outro",
                    kind="brand_wipe",
                    duration=2.5,
                    transition="none",
                    headline=name.upper(),
                    subtext=cta_label,
                    highlight=clean_url,
                    narration=f"Visit {clean_url}",
                )
            )
        return scenes

    # --- FORM 2: BENTO & SPLIT-SCREEN SHOWCASE ---
    if form == "bento_showcase":
        bento_imgs = [img_id for img_id, _ in shot_meta[:4]]
        bento_shift = {"community": 1, "analytics": 1, "design_craft": 2, "commerce": 2}.get(cat, 0)
        bv = (req.variation + bento_shift) % 3
        s0_id, s0_meta = _shot(0)
        s1_id, _ = _shot(1)

        if bv == 1:
            return [
                SceneInput(
                    id="sc_bento_hook",
                    kind="kinetic_statement",
                    duration=2.5,
                    transition="zoom_through",
                    badge="SPOTLIGHT",
                    headline=hook,
                    highlight=intro_hl,
                    narration=hook,
                ),
                SceneInput(
                    id="sc_bento_3d",
                    kind="showcase_3d",
                    duration=3.6,
                    transition="slide_left",
                    badge="INSIDE VIEW",
                    headline=f"Inside {name}",
                    browser_url=clean_url,
                    image_id=s0_id,
                    regions=s0_meta.get("regions", []),
                    items=card_items[:3],
                ),
                SceneInput(
                    id="sc_bento_grid",
                    kind="bento_grid",
                    duration=3.6,
                    transition="morph_circle",
                    badge="ALL VIEWS",
                    headline=tagline,
                    image_ids=bento_imgs,
                    items=card_items[:3],
                    narration=tagline,
                ),
                SceneInput(
                    id="sc_bento_compare",
                    kind="split_compare",
                    duration=3.3,
                    transition="color_wipe",
                    headline=cmp_hl,
                    image_id=s1_id,
                    items=cmp_items,
                ),
                SceneInput(
                    id="sc_bento_outro",
                    kind="brand_wipe",
                    duration=2.5,
                    transition="none",
                    headline=name.upper(),
                    subtext=cta_label,
                    highlight=clean_url,
                ),
            ]

        if bv == 2:
            return [
                SceneInput(
                    id="sc_bento_intro",
                    kind="brand_wipe",
                    duration=2.3,
                    transition="morph_circle",
                    headline=name.upper(),
                    subtext=intro_sub,
                    highlight=intro_hl,
                    badge="HIGHLIGHTS",
                ),
                SceneInput(
                    id="sc_bento_explode",
                    kind="ui_explode",
                    duration=3.6,
                    transition="slide_left",
                    headline=f"Key parts inside {name}",
                    image_id=s0_id,
                    regions=s0_meta.get("regions", []),
                    items=card_items[:3],
                ),
                SceneInput(
                    id="sc_bento_cards",
                    kind="card_pop",
                    duration=3.1,
                    transition="zoom_through",
                    items=card_items[:3],
                    stamp=f"only on {name}",
                ),
                SceneInput(
                    id="sc_bento_grid",
                    kind="bento_grid",
                    duration=3.5,
                    transition="color_wipe",
                    badge="IN ACTION",
                    headline=tagline,
                    image_ids=bento_imgs,
                    items=card_items[:3],
                ),
                SceneInput(
                    id="sc_bento_cta",
                    kind="typing_cta",
                    duration=3.4,
                    transition="none",
                    headline=cta_label.lower(),
                    highlight=intro_hl,
                    typing_placeholder="you@domain.com",
                    typing_text=domain_email,
                    button_label=cta_btn,
                    success_text=clean_url,
                ),
            ]

        return [
            SceneInput(
                id="sc_bento_intro",
                kind="brand_wipe",
                duration=2.4,
                transition="morph_circle",
                headline=name.upper(),
                subtext=intro_sub,
                highlight=intro_hl,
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
                badge=met_badge,
                headline=met_hl,
                device_frame="browser",
                sim_mode="metric_counter",
                browser_url=clean_url,
                items=met_items,
            ),
            SceneInput(
                id="sc_bento_outro",
                kind="brand_wipe",
                duration=2.5,
                transition="none",
                headline=name.upper(),
                subtext=cta_label,
                highlight=clean_url,
            ),
        ]

    # --- FORM 3: PROBLEM -> SOLUTION TEASER ---
    if form == "problem_solution":
        s0_id, s0_meta = _shot(0)
        if v == 1:
            return [
                SceneInput(
                    id="sc_ps_hook",
                    kind="kinetic_statement",
                    duration=2.5,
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
                    headline=cmp_hl,
                    image_id=s0_id,
                    items=cmp_items,
                ),
                SceneInput(
                    id="sc_ps_3d",
                    kind="showcase_3d",
                    duration=3.6,
                    transition="zoom_through",
                    badge="THE FIX",
                    headline=tagline,
                    browser_url=clean_url,
                    image_id=s0_id,
                    regions=s0_meta.get("regions", []),
                    items=card_items[:3],
                ),
                SceneInput(
                    id="sc_ps_ticker",
                    kind="feature_ticker",
                    duration=2.9,
                    transition="color_wipe",
                    badge="INCLUDED",
                    headline=f"Every tool inside {name}",
                    items=card_items,
                ),
                SceneInput(
                    id="sc_ps_outro",
                    kind="brand_wipe",
                    duration=2.5,
                    transition="none",
                    headline=name.upper(),
                    subtext=cta_label,
                    highlight=clean_url,
                ),
            ]
        if v == 2:
            return [
                SceneInput(
                    id="sc_ps_intro",
                    kind="brand_wipe",
                    duration=2.3,
                    transition="morph_circle",
                    headline=name.upper(),
                    subtext=intro_sub,
                    highlight=intro_hl,
                ),
                SceneInput(
                    id="sc_ps_hook",
                    kind="kinetic_statement",
                    duration=2.5,
                    transition="zoom_through",
                    badge="WHY CHANGE",
                    headline=hook,
                    highlight="upgrade today.",
                ),
                SceneInput(
                    id="sc_ps_explode",
                    kind="ui_explode",
                    duration=3.5,
                    transition="slide_left",
                    headline=f"How {name} solves it",
                    image_id=s0_id,
                    regions=s0_meta.get("regions", []),
                    items=card_items[:3],
                ),
                SceneInput(
                    id="sc_ps_logos",
                    kind="logo_parade",
                    duration=2.8,
                    transition="color_wipe",
                    headline=logo_hl,
                    items=logo_items,
                    subtext=logo_sub,
                ),
                SceneInput(
                    id="sc_ps_cta",
                    kind="typing_cta",
                    duration=3.4,
                    transition="none",
                    headline=cta_label.lower(),
                    highlight=intro_hl,
                    typing_placeholder="you@domain.com",
                    typing_text=domain_email,
                    button_label=cta_btn,
                    success_text=clean_url,
                ),
            ]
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
                headline=cmp_hl,
                image_id=s0_id,
                items=cmp_items,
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
                    kind="screenshot_scroll" if s0_meta["is_tall"] else "browser_sim",
                    duration=3.5,
                    transition="color_wipe",
                    badge="THE FIX",
                    headline=tagline,
                    device_frame=default_device,
                    browser_url=clean_url,
                    image_id=s0_id,
                    sim_mode="screenshot_walkthrough",
                    hotspot_x=s0_meta["hotspot_x"],
                    hotspot_y=s0_meta["hotspot_y"],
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
                subtext=cta_label,
                highlight=clean_url,
            )
        )
        return scenes

    # --- FORM 5B: BEFORE / AFTER COMPARISON AD ---
    if form == "comparison_ad":
        s0_id, _ = _shot(0)
        return [
            SceneInput(
                id="sc_cmp_hook",
                kind="kinetic_statement",
                duration=2.5,
                transition="slide_left",
                badge="WHY SWITCH",
                headline=hook,
                highlight=f"switch to {name}",
                narration=hook,
            ),
            SceneInput(
                id="sc_cmp_split",
                kind="split_compare",
                duration=3.6,
                transition="morph_circle",
                headline=cmp_hl,
                image_id=s0_id,
                items=cmp_items,
            ),
            SceneInput(
                id="sc_cmp_metrics",
                kind="browser_sim",
                duration=3.2,
                transition="zoom_through",
                badge=met_badge,
                headline=met_hl,
                device_frame="browser",
                sim_mode="metric_counter",
                browser_url=clean_url,
                items=met_items,
            ),
            SceneInput(
                id="sc_cmp_logos",
                kind="logo_parade",
                duration=2.9,
                transition="color_wipe",
                headline=logo_hl,
                items=logo_items,
                subtext=logo_sub,
            ),
            SceneInput(
                id="sc_cmp_outro",
                kind="brand_wipe",
                duration=2.5,
                transition="none",
                headline=name.upper(),
                subtext=cta_label,
                highlight=clean_url,
            ),
        ]

    # --- FORM 6: DEVELOPER / CLI / API SPOTLIGHT ---
    if form == "dev_spotlight":
        s0_id, s0_meta = _shot(0)
        slug = name.lower().replace(" ", "-")
        fn_arg = card_items[0]["title"].lower().replace(" ", "_") if card_items else "deploy"
        code_items = [
            {"title": f'import {{ client }} from "{slug}";'},
            {"title": ""},
            {"title": f"const sdk = client({{ env: 'prod' }});"},
            {"title": "// Trigger workflow with zero boilerplate"},
            {"title": f"const job = await sdk.run('{fn_arg}');"},
            {"title": 'console.log("Deployed:", job.url);'},
        ]
        if v == 1:
            return [
                SceneInput(
                    id="sc_dev_intro",
                    kind="brand_wipe",
                    duration=2.3,
                    transition="zoom_through",
                    headline=name.upper(),
                    subtext=intro_sub,
                    highlight=intro_hl,
                    badge="DEV RELEASE",
                ),
                SceneInput(
                    id="sc_dev_explode",
                    kind="ui_explode",
                    duration=3.5,
                    transition="slide_left",
                    headline="Inspect every pipeline block",
                    image_id=s0_id,
                    regions=s0_meta.get("regions", []),
                    items=card_items[:3],
                ),
                SceneInput(
                    id="sc_dev_code",
                    kind="code_snippet",
                    duration=4.0,
                    transition="morph_circle",
                    headline="Integrate in 5 lines of code",
                    browser_url=f"{slug}.ts",
                    items=code_items,
                ),
                SceneInput(
                    id="sc_dev_logos",
                    kind="logo_parade",
                    duration=2.8,
                    transition="color_wipe",
                    headline=logo_hl,
                    items=logo_items,
                    subtext=logo_sub,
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
        return [
            SceneInput(
                id="sc_dev_intro",
                kind="brand_wipe",
                duration=2.3,
                transition="zoom_through",
                headline=name.upper(),
                subtext=intro_sub,
                highlight=intro_hl,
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
                device_frame=default_device,
                sim_mode="screenshot_walkthrough" if s0_id else "status_flip",
                browser_url=f"api.{clean_url}",
                image_id=s0_id,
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
    s0_id, s0_meta = _shot(0)
    s1_id, _ = _shot(1)
    if v == 1:
        return [
            SceneInput(
                id="sc_hook",
                kind="kinetic_statement",
                duration=2.5,
                transition="zoom_through",
                badge="LAUNCHING NOW",
                headline=hook,
                highlight=intro_hl,
                narration=hook,
            ),
            SceneInput(
                id="sc_orbit",
                kind="showcase_3d",
                duration=3.7,
                transition="slide_left",
                badge="FIRST LOOK",
                headline=tagline,
                browser_url=clean_url,
                image_id=s0_id,
                regions=s0_meta.get("regions", []),
                items=card_items[:3],
            ),
            SceneInput(
                id="sc_cards",
                kind="card_pop",
                duration=3.0,
                transition="morph_circle",
                items=card_items[:3],
                stamp="shipping now.",
            ),
            SceneInput(
                id="sc_logos",
                kind="logo_parade",
                duration=2.8,
                transition="color_wipe",
                headline=logo_hl,
                items=logo_items,
                subtext=logo_sub,
            ),
            SceneInput(
                id="sc_outro",
                kind="brand_wipe",
                duration=2.5,
                transition="none",
                headline=name.upper(),
                subtext=cta_label,
                highlight=clean_url,
            ),
        ]
    if v == 2:
        return [
            SceneInput(
                id="sc_intro",
                kind="brand_wipe",
                duration=2.3,
                transition="morph_circle",
                headline=name.upper(),
                subtext=intro_sub,
                highlight=intro_hl,
                badge="NEW LAUNCH",
            ),
            SceneInput(
                id="sc_explode",
                kind="ui_explode",
                duration=3.5,
                transition="slide_left",
                headline=f"Inside {name}",
                image_id=s0_id,
                regions=s0_meta.get("regions", []),
                items=card_items[:3],
            ),
            SceneInput(
                id="sc_cmp",
                kind="split_compare",
                duration=3.3,
                transition="zoom_through",
                headline=cmp_hl,
                image_id=s1_id,
                items=cmp_items,
            ),
            SceneInput(
                id="sc_ticker",
                kind="feature_ticker",
                duration=2.9,
                transition="color_wipe",
                badge="CAPABILITIES",
                headline=tagline,
                items=card_items,
            ),
            SceneInput(
                id="sc_waitlist",
                kind="typing_cta",
                duration=3.4,
                transition="none",
                headline=cta_label.lower(),
                highlight=intro_hl,
                typing_placeholder="you@domain.com",
                typing_text=domain_email,
                button_label=cta_btn,
                success_text="You're in.",
            ),
        ]
    return [
        SceneInput(
            id="sc_intro",
            kind="brand_wipe",
            duration=2.4,
            transition="morph_circle",
            headline=name.upper(),
            subtext=intro_sub,
            highlight=intro_hl,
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
            highlight=intro_hl,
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
            image_id=s0_id,
            items=[{"label": item["title"], "before": "PENDING", "after": "READY"} for item in card_items[:3]],
            button_label="run workflow",
            success_text="verified & live",
            hotspot_x=s0_meta["hotspot_x"],
            hotspot_y=s0_meta["hotspot_y"],
        ),
        SceneInput(
            id="sc_logos",
            kind="logo_parade",
            duration=2.8,
            transition="slide_left",
            headline=logo_hl,
            items=logo_items,
            subtext=logo_sub,
        ),
        SceneInput(
            id="sc_waitlist",
            kind="typing_cta",
            duration=3.6,
            transition="color_wipe",
            headline="early access",
            highlight="starts today.",
            typing_placeholder="you@domain.com",
            typing_text=domain_email,
            button_label=cta_btn,
            success_text="You're in.",
        ),
        SceneInput(
            id="sc_outro",
            kind="brand_wipe",
            duration=2.5,
            transition="none",
            headline=name.upper(),
            subtext=cta_label,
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
    elif sc.kind == "flow_diagram":
        n_steps = max(2, min(4, len(sc.items) or 3))
        out.append(SfxEvent(time=round(t0 + 0.12, 3), kind="slide_in"))
        for i in range(n_steps):
            out.append(SfxEvent(time=round(t0 + 0.35 + i * 0.65, 3), kind="pop"))
    elif sc.kind == "timeline_track":
        n_steps = max(2, min(4, len(sc.items) or 3))
        out.append(SfxEvent(time=round(t0 + 0.12, 3), kind="slide_in"))
        for i in range(n_steps):
            out.append(SfxEvent(time=round(t0 + 0.40 + i * 0.65, 3), kind="snap"))
    elif sc.kind == "concept_map":
        out.append(SfxEvent(time=round(t0 + 0.15, 3), kind="pop"))
        out.append(SfxEvent(time=round(t0 + 0.65, 3), kind="sparkle"))
    elif sc.kind == "chart_spotlight":
        out.append(SfxEvent(time=round(t0 + 0.25, 3), kind="slide_in"))
        out.append(SfxEvent(time=round(t0 + 1.15, 3), kind="ding"))
    elif sc.kind == "debate_split":
        out.append(SfxEvent(time=round(t0 + 0.22, 3), kind="slide_in"))
        out.append(SfxEvent(time=round(t0 + 0.85, 3), kind="snap"))
    elif sc.kind == "dot_matrix":
        out.append(SfxEvent(time=round(t0 + 0.08, 3), kind="bass_drop"))
        for k in range(5):
            out.append(SfxEvent(time=round(t0 + 0.20 + k * 0.14, 3), kind="key"))
        out.append(SfxEvent(time=round(t0 + 0.95, 3), kind="pop"))
    elif sc.kind == "checklist_pop":
        n_rows = max(3, min(6, len(sc.items) or 4))
        for i in range(n_rows):
            out.append(SfxEvent(time=round(t0 + 0.22 + i * 0.28, 3), kind="snap"))
        out.append(SfxEvent(time=round(t0 + 0.35 + n_rows * 0.28, 3), kind="ding"))
    elif sc.kind == "counter_ticker":
        steps = max(4, min(7, len(sc.items) or 6))
        for i in range(steps):
            out.append(SfxEvent(time=round(t0 + 0.25 + i * 0.19, 3), kind="key"))
        out.append(SfxEvent(time=round(t0 + 0.32 + steps * 0.19, 3), kind="notification"))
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


def _snap_to_beat(dur: float, bpm: float, enabled: bool, cursor: float = 0.0, custom_beats: list[float] | None = None) -> float:
    if not enabled or bpm <= 0.0:
        return round(dur, 2)
    if custom_beats and len(custom_beats) >= 3:
        target_end = cursor + max(1.5, dur)
        valid = [b for b in custom_beats if b - cursor >= 1.5]
        if valid:
            best_b = min(valid, key=lambda b: abs(b - target_end))
            if abs(best_b - target_end) <= 1.1:
                return round(best_b - cursor, 2)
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
    custom_beats: list[float] = list(req.custom_beats or [])
    if req.music_enabled and req.custom_music_id and uploads_dir and not custom_beats:
        custom_path = uploads_dir / req.custom_music_id
        if custom_path.exists():
            try:
                info = analyze_music_beats(custom_path)
                bpm = float(info.get("bpm") or bpm)
                custom_beats = [float(b) for b in info.get("beat_times", [])]
            except Exception:
                pass
    if req.custom_bpm and req.custom_bpm >= 60.0:
        bpm = float(req.custom_bpm)

    sync_active = bool(req.beat_sync and ((req.music_enabled and req.music_style != "none") or custom_beats))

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
        elif not synthesize_audio and req.voice_enabled and item.narration.strip():
            est = estimate_speech_duration(item.narration, rate=req.voice_rate)
            dur = round(max(dur, est), 2)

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

        dur = _snap_to_beat(dur, bpm, sync_active, cursor=cursor, custom_beats=custom_beats)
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
    final_beats = (
        [round(b, 3) for b in custom_beats if 0.0 <= b <= total_dur + 0.05]
        if (sync_active and custom_beats)
        else (compute_beat_grid(total_dur, bpm) if sync_active else [])
    )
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
        beat_grid=final_beats,
        theme=theme,
        scenes=scenes,
        sfx_events=sorted(sfx_events, key=lambda e: e.time),
        logo_id=req.logo_id,
        cta_url=req.cta_url,
        product_name=req.product_name,
        captions_enabled=bool(req.captions_enabled and req.voice_enabled),
    )
