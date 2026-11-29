from __future__ import annotations

import uuid
from pathlib import Path

from .models import PromoRequest, SceneInput, SceneSpec, SfxEvent, Storyboard
from .tts import synthesize_wav


RESOLUTIONS: dict[tuple[str, str], tuple[int, int]] = {
    ("9:16", "draft"): (540, 960),
    ("9:16", "hd"): (1080, 1920),
    ("16:9", "draft"): (960, 540),
    ("16:9", "hd"): (1920, 1080),
    ("1:1", "draft"): (640, 640),
    ("1:1", "hd"): (1080, 1080),
}

STYLE_PACKS: dict[str, dict] = {
    "neo_brutal": {
        "id": "neo_brutal",
        "name": "Neo-Brutalist Launch",
        "description": "Cream dot-grid paper, electric yellow wipes, hard shadows, tilted stickers & interactive browser UI.",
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
        "description": "Deep slate backdrop, glowing indigo highlights, crisp 1px cards and smooth camera zooms.",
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
        "description": "Warm off-white studio paper, crisp charcoal ink, vermilion stickers and clean framing.",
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

SCENE_TYPES = [
    {"id": "brand_wipe", "name": "Brand Flash / Outro", "description": "Full-bleed accent wipe with oversized title, sparkles & highlight."},
    {"id": "kinetic_statement", "name": "TL;DR Statement", "description": "Tag pill + kinetic sentence + tilted sticker highlight."},
    {"id": "card_pop", "name": "Staggered Card Pop", "description": "Colorful neo-brutalist pills popping in sequentially + stamp."},
    {"id": "browser_sim", "name": "Interactive Browser Sim", "description": "Live browser window with animated cursor clicks, flips, counters or screenshot zoom."},
    {"id": "typing_cta", "name": "Typing Form -> Success", "description": "Types input live, cursor clicks button, morphs into confirmation card."},
]

TEMPLATES = [
    {
        "id": "product_promo",
        "name": "Interactive Product Launch",
        "status": "ready",
        "description": "Kinetic wipes, tilted highlights, interactive browser clicks, live typing CTA & UI SFX.",
    },
    {
        "id": "listicle_short",
        "name": "Top-N Listicle Short",
        "status": "planned",
        "description": "Countdown tips or ranked items with fast pacing (uses same storyboard IR).",
    },
    {
        "id": "changelog_reel",
        "name": "Release / Changelog Reel",
        "status": "planned",
        "description": "Turn release notes or git tags into launch clips.",
    },
]


def _resolve_theme(req: PromoRequest) -> dict:
    theme = dict(STYLE_PACKS.get(req.style_pack, STYLE_PACKS["neo_brutal"]))
    if req.accent_color and req.accent_color.startswith("#") and len(req.accent_color) in (4, 7):
        theme["accent"] = req.accent_color
        theme["wipe_bg"] = req.accent_color
    return theme


def build_default_scenes(req: PromoRequest) -> list[SceneInput]:
    """Generate a punchy 6-scene interactive launch sequence deterministically (zero LLM)."""
    name = req.product_name.strip() or "PulseDesk"
    clean_url = req.cta_url.strip() or f"{name.lower().replace(' ', '')}.app"
    tagline = req.tagline.strip() or f"Ship faster with {name}, right in your workflow."
    hook = req.problem_hook.strip() or tagline

    # Pick a crisp 1-3 word highlight from hook or highlight_phrase
    highlight = req.highlight_phrase.strip()
    if not highlight:
        words = hook.split()
        highlight = " ".join(words[-2:]) if len(words) >= 3 else name

    feats = req.features or []
    card_items = [
        {"title": f.title.strip(), "desc": f.description.strip(), "badge": f.badge.strip() or f"0{i+1}"}
        for i, f in enumerate(feats[:4])
    ]
    if not card_items:
        card_items = [
            {"title": "build", "desc": "Setup in seconds", "badge": "01"},
            {"title": "automate", "desc": "Zero manual work", "badge": "02"},
            {"title": "launch", "desc": "Live in one click", "badge": "03"},
        ]

    has_shot = bool(req.image_ids)
    sim_mode = "screenshot_walkthrough" if has_shot else "status_flip"

    return [
        SceneInput(
            id="sc_intro",
            kind="brand_wipe",
            duration=2.5,
            transition="color_wipe",
            headline=name.upper(),
            subtext=f"we built",
            highlight=highlight.lower() if len(highlight) <= 18 else name.lower(),
            badge="NEW LAUNCH",
            narration=f"Meet {name}.",
        ),
        SceneInput(
            id="sc_tldr",
            kind="kinetic_statement",
            duration=2.8,
            transition="color_wipe",
            badge="TL;DR",
            headline=hook,
            highlight=highlight,
            subtext=tagline if hook != tagline else "",
            narration=hook,
        ),
        SceneInput(
            id="sc_cards",
            kind="card_pop",
            duration=3.2,
            transition="wavy_curtain",
            badge="HOW IT WORKS",
            headline=f"Everything {name} unlocks",
            items=card_items,
            stamp="shipping now.",
            narration=", ".join(item["title"] for item in card_items),
        ),
        SceneInput(
            id="sc_browser",
            kind="browser_sim",
            duration=4.6,
            transition="color_wipe",
            headline="watch it in action.",
            badge="live preview",
            sim_mode=sim_mode,
            browser_url=f"{clean_url}/play",
            image_id=req.image_ids[0] if has_shot else None,
            items=[
                {"label": item["title"], "before": "PENDING", "after": "READY"}
                for item in card_items[:4]
            ],
            button_label="run workflow",
            success_text="verified & live",
            hotspot_x=0.58,
            hotspot_y=0.48,
            narration=f"See {name} in action.",
        ),
        SceneInput(
            id="sc_waitlist",
            kind="typing_cta",
            duration=3.8,
            transition="color_wipe",
            headline="early access",
            highlight="starts today.",
            typing_placeholder="you@company.com",
            typing_text=f"hello@{clean_url.split('/')[0]}" if "." in clean_url else "hello@example.com",
            button_label=req.cta_text.strip().upper() or "JOIN NOW",
            success_text="You're in.",
            narration=f"{req.cta_text}.",
        ),
        SceneInput(
            id="sc_outro",
            kind="brand_wipe",
            duration=2.6,
            transition="none",
            headline=name.upper(),
            subtext=req.cta_text.strip() or "try it free today",
            highlight=clean_url,
            badge="OUTRO",
            narration=f"Visit {clean_url}",
        ),
    ]


def _emit_scene_sfx(sc: SceneSpec, out: list[SfxEvent]) -> None:
    t0 = sc.start_time
    if sc.kind == "brand_wipe":
        out.append(SfxEvent(time=round(t0 + 0.08, 3), kind="pop"))
        out.append(SfxEvent(time=round(t0 + 0.55, 3), kind="pop"))
    elif sc.kind == "kinetic_statement":
        out.append(SfxEvent(time=round(t0 + 0.10, 3), kind="pop"))
        out.append(SfxEvent(time=round(t0 + 0.85, 3), kind="pop"))
    elif sc.kind == "card_pop":
        n_cards = max(1, min(4, len(sc.items) or 3))
        for i in range(n_cards):
            out.append(SfxEvent(time=round(t0 + 0.22 + i * 0.34, 3), kind="pop"))
        if sc.stamp:
            out.append(SfxEvent(time=round(t0 + 0.40 + n_cards * 0.34, 3), kind="chime"))
    elif sc.kind == "browser_sim":
        if sc.sim_mode == "status_flip":
            n_rows = max(2, min(4, len(sc.items) or 3))
            for i in range(n_rows):
                out.append(SfxEvent(time=round(t0 + 0.55 + i * 0.28, 3), kind="pop"))
            out.append(SfxEvent(time=round(t0 + sc.duration * 0.62, 3), kind="click"))
            out.append(SfxEvent(time=round(t0 + sc.duration * 0.78, 3), kind="chime"))
        elif sc.sim_mode == "screenshot_walkthrough":
            out.append(SfxEvent(time=round(t0 + sc.duration * 0.36, 3), kind="click"))
            out.append(SfxEvent(time=round(t0 + sc.duration * 0.42, 3), kind="pop"))
        else:
            out.append(SfxEvent(time=round(t0 + 0.45, 3), kind="pop"))
            out.append(SfxEvent(time=round(t0 + sc.duration * 0.68, 3), kind="click"))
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
) -> Storyboard:
    width, height = RESOLUTIONS.get((req.aspect_ratio, req.quality), (960, 540))
    theme = _resolve_theme(req)
    scene_inputs = req.scenes if req.scenes else build_default_scenes(req)

    scenes: list[SceneSpec] = []
    sfx_events: list[SfxEvent] = []
    cursor = 0.0

    for idx, item in enumerate(scene_inputs):
        audio_path_str = None
        dur = float(item.duration)
        if synthesize_audio and req.voice_enabled and audio_dir is not None and item.narration.strip():
            wav_path = audio_dir / f"scene_{idx}.wav"
            speech_dur = synthesize_wav(
                item.narration,
                wav_path,
                rate=req.voice_rate,
                voice_name=req.voice_name,
            )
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
            image_id=item.image_id or (req.image_ids[0] if (item.kind == "browser_sim" and req.image_ids) else None),
            hotspot_x=item.hotspot_x,
            hotspot_y=item.hotspot_y,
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
