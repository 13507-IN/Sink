from __future__ import annotations

import hashlib
import json
import re
import uuid
from collections import deque
from pathlib import Path
from typing import Any

import requests

from .local_llm import (
    DEFAULT_OLLAMA_URL,
    _extract_json_obj,
    _short,
    get_ollama_status,
    pick_best_local_model,
)
from .models import SceneInput
from .nlp_analyzer import analyze_content_dossier


# Rolling memory of recent plans so consecutive videos actively avoid repeating the same arc/opener
_RECENT_ARC_MEMORY: deque[str] = deque(maxlen=6)

TRANSITION_POOL = ["color_wipe", "slide_left", "zoom_through", "morph_circle", "wavy_curtain", "crossfade"]

# 8 genuinely distinct story blueprints (4-6 scenes, unique openers, middles, and endings)
NARRATIVE_ARCS: list[dict[str, Any]] = [
    {
        "id": "cold_stat_proof",
        "name": "Cold-Open Stat Hook → Proof → CTA",
        "mode": "product",
        "description": "Opens with a bold numeric stat grid, contrasts value, stamps features, tours UI, and closes cleanly.",
        "requires": {"stats": True},
        "slots": ["dot_matrix", "split_compare", "checklist_pop", "browser_sim", "brand_wipe"],
        "style_fit": {"dark_saas": 3, "blueprint_tech": 2, "neo_brutal": 1},
        "music_fit": "dark_focus_beat",
    },
    {
        "id": "problem_contrast_reveal",
        "name": "Pain Hook → Contrast → 3D Orbit → Outro",
        "mode": "product",
        "description": "Hooks with the core problem, slices before-vs-after, reveals the product in 3D orbit, adds proof, and converts.",
        "requires": {},
        "slots": ["kinetic_statement", "split_compare", "showcase_3d", "logo_parade", "typing_cta"],
        "style_fit": {"auto_brand": 3, "dark_saas": 2, "neo_brutal": 2},
        "music_fit": "upbeat_tech",
    },
    {
        "id": "visual_sprint_tour",
        "name": "3D Hero → Sliced UI → Marquee → Brand Stamp",
        "mode": "product",
        "description": "High-energy visual tour built around rich screenshots with Z-lifted UI components and rapid feature pills.",
        "requires": {"images": 1},
        "slots": ["brand_wipe", "ui_explode", "feature_ticker", "screenshot_scroll", "typing_cta"],
        "style_fit": {"auto_brand": 3, "paper_craft": 2, "dark_saas": 2},
        "music_fit": "clean_corporate",
    },
    {
        "id": "dev_code_first",
        "name": "Code-First Dev Spotlight → Flow → Metrics",
        "mode": "product",
        "description": "Leads with real developer workflow/code, maps the pipeline, pops highlights, and closes with a crisp CTA.",
        "requires": {"categories": {"dev_tool", "ai_tool"}},
        "slots": ["code_snippet", "flow_diagram", "checklist_pop", "brand_wipe"],
        "style_fit": {"blueprint_tech": 3, "dark_saas": 3},
        "music_fit": "dark_focus_beat",
    },
    {
        "id": "social_proof_sprint",
        "name": "Proof Parade → Bento Collage → Counter → CTA",
        "mode": "product",
        "description": "Opens with credibility, sweeps across a multi-image bento showcase, ticks key milestones, and converts.",
        "requires": {"images": 2},
        "slots": ["logo_parade", "kinetic_statement", "bento_grid", "counter_ticker", "brand_wipe"],
        "style_fit": {"editorial": 2, "paper_craft": 2, "auto_brand": 3},
        "music_fit": "clean_corporate",
    },
    {
        "id": "bento_story_pitch",
        "name": "Brand Flash → Bento → Checklist → Orbit → CTA",
        "mode": "product",
        "description": "Full 5-part launch pitch combining multi-image showcase, verified feature checklist, and 3D product focus.",
        "requires": {},
        "slots": ["brand_wipe", "bento_grid", "checklist_pop", "showcase_3d", "typing_cta"],
        "style_fit": {"auto_brand": 3, "neo_brutal": 2, "paper_craft": 2},
        "music_fit": "upbeat_tech",
    },
    {
        "id": "data_driven_pitch",
        "name": "Chart Spotlight → Card Pop → Device Sim → Outro",
        "mode": "product",
        "description": "Leads with concrete numbers, unpacks three crisp value cards, walks through the product, and ends with brand flash.",
        "requires": {"stats": True},
        "slots": ["chart_spotlight", "card_pop", "browser_sim", "feature_ticker", "brand_wipe"],
        "style_fit": {"dark_saas": 3, "editorial": 2, "blueprint_tech": 2},
        "music_fit": "warm_acoustic_pulse",
    },
    {
        "id": "craft_checklist_reel",
        "name": "Statement → Card Stack → Ticker → Proof → Outro",
        "mode": "product",
        "description": "Crisp minimalist narrative ideal for content-rich sites, communities, and clean product briefs.",
        "requires": {},
        "slots": ["kinetic_statement", "card_pop", "counter_ticker", "feature_ticker", "brand_wipe"],
        "style_fit": {"paper_craft": 3, "vox_editorial": 2, "editorial": 2},
        "music_fit": "warm_acoustic_pulse",
    },
    # Explainer arcs (used when template == topic_explainer)
    {
        "id": "explainer_stat_flow",
        "name": "Stat Hook → Workflow Diagram → Checklist → Takeaway",
        "mode": "explainer",
        "description": "Hooks with scale/numbers, walks step-by-step through the system, verifies key points, and summarizes.",
        "requires": {},
        "slots": ["dot_matrix", "flow_diagram", "checklist_pop", "brand_wipe"],
        "style_fit": {"blueprint_tech": 3, "dark_saas": 3},
        "music_fit": "dark_focus_beat",
    },
    {
        "id": "explainer_concept_web",
        "name": "Hook → Concept Map → Process Flow → Counter → Outro",
        "mode": "explainer",
        "description": "Frames the big idea, maps connected pillars, shows how steps execute, and closes with a crisp milestone strip.",
        "requires": {},
        "slots": ["kinetic_statement", "concept_map", "flow_diagram", "counter_ticker", "brand_wipe"],
        "style_fit": {"vox_editorial": 3, "blueprint_tech": 2, "dark_saas": 2},
        "music_fit": "ambient_pulse",
    },
    {
        "id": "explainer_timeline_debate",
        "name": "Brand Opener → Timeline → Debate Split → Summary",
        "mode": "explainer",
        "description": "Walks chronologically through events/stages, compares opposing views or trade-offs, and wraps cleanly.",
        "requires": {},
        "slots": ["brand_wipe", "timeline_track", "debate_split", "feature_ticker", "brand_wipe"],
        "style_fit": {"vox_editorial": 3, "editorial": 3},
        "music_fit": "cinematic_build",
    },
    {
        "id": "explainer_chart_story",
        "name": "Statement → Stat Chart → Concept Web → Checklist → Outro",
        "mode": "explainer",
        "description": "Turns numeric trends and concepts into animated bars, spokes, and verified takeaway rows.",
        "requires": {"stats": True},
        "slots": ["kinetic_statement", "chart_spotlight", "concept_map", "checklist_pop", "brand_wipe"],
        "style_fit": {"blueprint_tech": 2, "dark_saas": 3, "vox_editorial": 2},
        "music_fit": "warm_acoustic_pulse",
    },
]

_DIRECTOR_SYSTEM_PROMPT = """You are a senior short-form video director & scriptwriter.
Given structured NLP evidence from a website or topic AND a target sequence of scene kinds, output ONLY valid JSON (no markdown, no prose).

Rules:
- Use ONLY facts, features, keywords, and numbers present in the provided EVIDENCE. NEVER invent percentages, prices, ratings, or user counts.
- Make every scene serve a distinct job in the narrative arc. Never repeat the same headline or bullet twice.
- Keep headlines crisp (4-9 words). Keep subtexts short (4-10 words). Keep narration natural, punchy, conversational (10-18 words per scene, like a great Reels / SaaS launch video).
- Keep exact scene kinds in the requested slot order, OR rearrange middle scenes if it creates a stronger story.

JSON schema:
{
  "video_title": "short 3-6 word title",
  "angle": "1-sentence creative angle tailored to this site/topic",
  "why_this_plan": "1-2 sentences explaining why this scene sequence & tone fits this content",
  "scenes": [
    {
      "kind": "<scene_kind>",
      "purpose": "2-4 word role (e.g. Hook, Contrast, Proof)",
      "badge": "1-2 words uppercase",
      "headline": "punchy on-screen headline",
      "highlight": "short 1-4 word accent sticker or stat (only real numbers)",
      "subtext": "short supporting phrase",
      "narration": "conversational spoken line for voiceover",
      "items": [{"badge": "01", "title": "short label", "desc": "short detail"}]
    }
  ]
}"""


def _clean(s: Any) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip()


def _allowed_numbers(dossier: dict[str, Any], raw_text: str) -> set[str]:
    nums: set[str] = set()
    blob = f"{dossier.get('title', '')} {dossier.get('tagline', '')} {raw_text}"
    for st in dossier.get("stats") or []:
        blob += " " + str(st.get("value") or "") + " " + str(st.get("context") or "")
    for m in re.findall(r"\d+(?:\.\d+)?", blob):
        nums.add(m)
    return nums


def _pick_unique_arc(
    dossier: dict[str, Any],
    mode: str,
    image_count: int,
    variation: int = 0,
    seed_text: str = "",
) -> dict[str, Any]:
    """
    Choose a narrative arc matched to site/topic evidence while actively avoiding
    recently generated arcs & opening scene kinds.
    """
    cat = (dossier.get("profile") or {}).get("primary_category", "saas")
    has_stats = len(dossier.get("stats") or []) >= 1
    has_code = len(dossier.get("code_snippets") or []) >= 1 or cat in ("dev_tool", "ai_tool")
    has_compare = len(dossier.get("comparisons") or []) >= 1

    candidates: list[tuple[float, dict[str, Any]]] = []
    recent_list = list(_RECENT_ARC_MEMORY)
    recent_openers = {r.split(":", 1)[1] for r in recent_list[-2:] if ":" in r}
    recent_ids = [r.split(":", 1)[0] for r in recent_list]

    h_val = int(hashlib.md5(f"{seed_text}:{variation}".encode("utf-8")).hexdigest()[:8], 16)

    for idx, arc in enumerate(NARRATIVE_ARCS):
        if arc["mode"] != mode:
            continue
        req = arc.get("requires") or {}
        score = 5.0

        # Evidence matching boosts & hard/soft gates
        if req.get("stats") and not has_stats:
            score -= 4.5
        elif req.get("stats") and has_stats:
            score += 2.6

        min_imgs = req.get("images", 0)
        if image_count < min_imgs:
            score -= 3.5
        elif min_imgs > 0 and image_count >= min_imgs:
            score += 2.2

        req_cats = req.get("categories")
        if req_cats:
            if cat in req_cats or has_code:
                score += 3.0
            else:
                score -= 5.0

        if "split_compare" in arc["slots"] and has_compare:
            score += 1.4
        if "debate_split" in arc["slots"] and has_compare:
            score += 2.5
        if cat == "edtech" and ("checklist_pop" in arc["slots"] or "counter_ticker" in arc["slots"]):
            score += 1.8
        if cat == "community" and ("bento_grid" in arc["slots"] or "showcase_3d" in arc["slots"]):
            score += 1.8
        if cat == "analytics" and ("chart_spotlight" in arc["slots"] or "dot_matrix" in arc["slots"]):
            score += 2.0

        # Strong anti-repetition penalty so every video feels genuinely fresh!
        arc_id = arc["id"]
        if arc_id in recent_ids[-3:]:
            score -= 5.5
        elif arc_id in recent_ids:
            score -= 2.4
        opener = arc["slots"][0]
        if opener in recent_openers:
            score -= 2.0

        # Deterministic rotation based on variation + content signature
        if ((h_val + idx) % 4) == (variation % 4):
            score += 1.35

        candidates.append((score, arc))

    candidates.sort(key=lambda x: x[0], reverse=True)
    # Pick cleanly among top eligible choices using variation index so Remix always cycles visibly
    top_n = min(3, len(candidates))
    chosen = candidates[variation % max(1, top_n)][1] if variation > 0 and top_n > 1 else candidates[0][1]

    # Optionally rearrange middle non-ending scenes on higher variation seeds for unique rhythm!
    arc_copy = {**chosen, "slots": list(chosen["slots"])}
    if variation > 0 and len(arc_copy["slots"]) >= 4:
        mid = arc_copy["slots"][1:-1]
        shift = variation % len(mid)
        if shift > 0:
            arc_copy["slots"] = [arc_copy["slots"][0]] + mid[shift:] + mid[:shift] + [arc_copy["slots"][-1]]

    # Filter unavailable image-only slots cleanly if user has zero images
    if image_count == 0:
        replaced: list[str] = []
        for sk in arc_copy["slots"]:
            if sk in ("bento_grid", "screenshot_scroll", "ui_explode"):
                replaced.append("card_pop" if "card_pop" not in replaced else "feature_ticker")
            else:
                replaced.append(sk)
        arc_copy["slots"] = replaced

    # Avoid code_snippet if no dev/code signals exist
    if not has_code:
        arc_copy["slots"] = ["flow_diagram" if sk == "code_snippet" else sk for sk in arc_copy["slots"]]

    # De-duplicate consecutive identical scene kinds
    deduped: list[str] = []
    for sk in arc_copy["slots"]:
        if not deduped or deduped[-1] != sk:
            deduped.append(sk)
    arc_copy["slots"] = deduped

    _RECENT_ARC_MEMORY.append(f"{arc_copy['id']}:{arc_copy['slots'][0]}")
    return arc_copy


def _pick_style_and_music(arc: dict[str, Any], cat: str, has_images: bool) -> tuple[str, str]:
    style_fit = arc.get("style_fit") or {}
    if cat in ("dev_tool", "ai_tool"):
        style = "blueprint_tech" if "blueprint_tech" in style_fit else "dark_saas"
    elif cat == "politics_policy":
        style = "vox_editorial"
    elif cat == "design_craft":
        style = "paper_craft"
    elif cat in ("analytics", "fintech", "edtech"):
        style = "dark_saas"
    elif has_images:
        style = "auto_brand"
    else:
        style = next(iter(style_fit.keys()), "dark_saas")
    music = arc.get("music_fit") or "clean_corporate"
    return style, music


def _assign_images(scenes_raw: list[dict[str, Any]], all_image_ids: list[str], image_catalog: list[dict[str, Any]]) -> None:
    """Assign distinct scraped + uploaded images to visual scenes so screenshots rarely repeat back-to-back."""
    if not all_image_ids:
        return
    role_map = {str(m.get("file_id")): str(m.get("role") or "screenshot") for m in image_catalog if m.get("file_id")}
    tall_ids = [fid for fid in all_image_ids if role_map.get(fid) == "tall_page"]
    hero_ids = [fid for fid in all_image_ids if role_map.get(fid) in ("hero", "screenshot")]
    ordered_pool = hero_ids + [fid for fid in all_image_ids if fid not in hero_ids]

    cursor = 0
    for sc in scenes_raw:
        k = sc.get("kind")
        if k == "bento_grid":
            sc["image_ids"] = ordered_pool[: min(4, len(ordered_pool))]
            sc["image_id"] = ordered_pool[0]
        elif k == "screenshot_scroll":
            chosen = tall_ids[0] if tall_ids else ordered_pool[cursor % len(ordered_pool)]
            sc["image_id"] = chosen
            cursor += 1
        elif k in ("showcase_3d", "ui_explode", "browser_sim", "split_compare"):
            sc["image_id"] = ordered_pool[cursor % len(ordered_pool)]
            cursor += 1


def _build_scene_defaults_from_dossier(
    kind: str,
    idx: int,
    total: int,
    dossier: dict[str, Any],
    product_name: str,
    tagline: str,
    cta_url: str,
    cta_text: str,
    variation: int,
) -> dict[str, Any]:
    """Build grounded, evidence-backed scene defaults for any slot kind."""
    cat = (dossier.get("profile") or {}).get("primary_category", "saas")
    features = dossier.get("features") or []
    stats = dossier.get("stats") or []
    comparisons = dossier.get("comparisons") or []
    key_sents = dossier.get("key_sentences") or []
    keywords = [k["term"] for k in (dossier.get("keywords") or [])[:8]]
    quotes = dossier.get("quotes") or []
    code_snips = dossier.get("code_snippets") or []

    def _feat_items(limit: int = 4) -> list[dict[str, str]]:
        out: list[dict[str, str]] = []
        for i, f in enumerate(features[:limit]):
            title = _short(f.get("title") or "", 28)
            desc = _short(f.get("description") or "", 48)
            if title:
                out.append({"badge": f.get("badge") or f"0{i + 1}", "title": title, "desc": desc})
        if not out:
            for i, kw in enumerate(keywords[:limit]):
                out.append({"badge": f"0{i + 1}", "title": kw.title(), "desc": f"Core pillar of {product_name}"})
        return out or [{"badge": "01", "title": product_name, "desc": _short(tagline, 46)}]

    trans = TRANSITION_POOL[(idx + variation) % len(TRANSITION_POOL)] if idx < total - 1 else "none"
    is_outro = idx == total - 1

    # Pick natural, specific copy from real extracted sentences/action verbs/quotes (zero Ollama!)
    def _sent(txt: str) -> str:
        t = _clean(txt).strip(" ,;:")
        if not t:
            return ""
        t = t[0].upper() + t[1:]
        return t if t[-1] in ".!?" else t + "."

    verbs = dossier.get("action_verbs") or []
    lead_verb = verbs[0].title() if verbs else "Build"
    best_sent = _sent(key_sents[0]["text"] if key_sents else tagline)
    alt_sent = _sent(key_sents[1]["text"] if len(key_sents) > 1 else tagline)
    best_phrase = (dossier.get("keyphrases") or [product_name])[0].title()
    chk_headlines = [
        f"{lead_verb} smarter with {product_name}",
        f"What makes {product_name} click",
        f"Built for {best_phrase[:28]}",
    ]

    if kind == "brand_wipe":
        if is_outro:
            return {
                "kind": kind,
                "purpose": "Call to Action",
                "duration": 2.6,
                "transition": "none",
                "headline": product_name.upper(),
                "subtext": _short(cta_text or "Try it today", 36),
                "highlight": cta_url or product_name.lower().replace(" ", "") + ".com",
                "badge": "OUTRO",
                "narration": _sent(f"{_short(cta_text or 'Check out', 28)} — visit {cta_url or product_name} today"),
            }
        return {
            "kind": kind,
            "purpose": "Brand Reveal",
            "duration": 2.3,
            "transition": trans,
            "headline": product_name.upper(),
            "subtext": _short(f"built for {cat.replace('_', ' ')}", 28),
            "highlight": _short(best_phrase if len(best_phrase) <= 18 else (keywords[0] if keywords else "speed"), 18),
            "badge": "INTRO",
            "narration": _sent(f"Meet {product_name}. {_short(best_sent, 85)}"),
        }

    if kind == "dot_matrix":
        st = stats[0] if stats else {"value": f"{max(3, len(features))}", "label": "Core Pillars", "context": best_sent}
        ctx_clean = _sent(_short(st.get("context") or tagline, 72))
        return {
            "kind": kind,
            "purpose": "Numeric Hook",
            "duration": 3.3,
            "transition": trans,
            "badge": _short(st.get("label") or "KEY STAT", 16).upper(),
            "highlight": str(st.get("value") or "100%"),
            "headline": _short(st.get("context") or best_sent, 56),
            "subtext": _short(alt_sent if alt_sent != best_sent else tagline, 48),
            "narration": f"{st.get('value')} {st.get('label')}. {ctx_clean}",
        }

    if kind == "checklist_pop":
        items = _feat_items(4)
        top_names = [it["title"] for it in items[:3]]
        return {
            "kind": kind,
            "purpose": "Verified Value List",
            "duration": 3.5,
            "transition": trans,
            "badge": "INCLUDED",
            "headline": _short(chk_headlines[variation % len(chk_headlines)], 48),
            "items": items,
            "narration": f"{lead_verb} faster with {', '.join(top_names[:-1]) + ', and ' + top_names[-1] if len(top_names) > 1 else top_names[0]}.",
        }

    if kind == "counter_ticker":
        items = _feat_items(6)
        strip = [{"badge": (it["title"].split()[0][:8] if it["title"] else f"S{i+1}")} for i, it in enumerate(items)]
        while len(strip) < 4:
            strip.append({"badge": f"0{len(strip)+1}"})
        return {
            "kind": kind,
            "purpose": "Momentum Counter",
            "duration": 3.3,
            "transition": trans,
            "badge": "COVERAGE",
            "headline": _short(f"Key pillars covered by {product_name}", 52),
            "highlight": f"1/{len(strip)}",
            "subtext": _short(tagline, 52),
            "items": strip[:8],
            "narration": f"Step by step, {product_name} covers all {len(strip)} essentials.",
        }

    if kind == "split_compare" or kind == "debate_split":
        if comparisons:
            cmp_items = comparisons[:3]
        else:
            cmp_items = [
                {"before": "Manual guesswork", "after": _feat_items(1)[0]["title"]},
                {"before": "Scattered tools", "after": f"Unified in {product_name}"},
            ]
        return {
            "kind": kind,
            "purpose": "Contrast & Proof",
            "duration": 3.6,
            "transition": trans,
            "badge": "COMPARE",
            "headline": f"Before vs With {product_name}" if kind == "split_compare" else "Key Trade-Offs",
            "subtext": "Before" if kind == "split_compare" else "Side A",
            "highlight": product_name if kind == "split_compare" else "Side B",
            "items": cmp_items,
            "narration": f"Instead of {cmp_items[0]['before']}, you get {cmp_items[0]['after']}.",
        }

    if kind == "chart_spotlight":
        c_items = stats[:3] if stats else [{"label": f["title"][:20], "after": "100%", "pct": 80 - i * 12} for i, f in enumerate(_feat_items(3))]
        return {
            "kind": kind,
            "purpose": "Data Spotlight",
            "duration": 3.6,
            "transition": trans,
            "badge": "DATA",
            "headline": f"Numbers behind {product_name}",
            "items": c_items,
            "narration": f"Here are the metrics driving {product_name}.",
        }

    if kind == "code_snippet":
        code_txt = code_snips[0] if code_snips else f"import {re.sub(r'[^a-zA-Z0-9]', '', product_name).lower() or 'sdk'}\n# ship faster with {product_name}"
        return {
            "kind": kind,
            "purpose": "Developer Workflow",
            "duration": 3.7,
            "transition": trans,
            "badge": "CODE",
            "headline": f"Build fast with {product_name}",
            "browser_url": f"{re.sub(r'[^a-z0-9]', '-', product_name.lower()).strip('-') or 'app'}.ts",
            "subtext": code_txt[:180],
            "items": [{"title": ln} for ln in code_txt.splitlines()[:5] if ln.strip()],
            "narration": f"Drop {product_name} straight into your stack with minimal setup.",
        }

    if kind == "logo_parade":
        sub = quotes[0] if quotes else (f"Rated {stats[0]['value']}" if stats and "/" in str(stats[0].get("value")) else "Built for modern teams")
        brand_items = [{"title": kw.title()} for kw in keywords[:6]] or [{"title": f["title"][:14]} for f in features[:6]]
        return {
            "kind": kind,
            "purpose": "Social Proof",
            "duration": 2.9,
            "transition": trans,
            "badge": "HIGHLIGHTS",
            "headline": _short(quotes[0] if quotes else f"Built around what matters", 54),
            "subtext": _short(sub, 56),
            "items": brand_items[:6],
            "narration": _short(quotes[0] if quotes else f"Trusted for {_short(', '.join(keywords[:3]), 40)}.", 95),
        }

    if kind == "bento_grid":
        return {
            "kind": kind,
            "purpose": "Visual Showcase",
            "duration": 3.6,
            "transition": trans,
            "headline": _short(tagline, 56),
            "narration": f"Take a quick look inside {product_name} across its core views.",
        }

    if kind == "showcase_3d" or kind == "ui_explode":
        return {
            "kind": kind,
            "purpose": "3D Product Reveal" if kind == "showcase_3d" else "UI Deep Dive",
            "duration": 3.7,
            "transition": trans,
            "badge": "INSIDE UI",
            "headline": _short(_feat_items(1)[0]["title"] + " in focus", 52),
            "browser_url": cta_url or product_name.lower() + ".app",
            "items": _feat_items(3),
            "narration": f"Zooming right into {product_name}'s interface and core components.",
        }

    if kind == "screenshot_scroll":
        return {
            "kind": kind,
            "purpose": "Full Page Tour",
            "duration": 3.5,
            "transition": trans,
            "headline": f"Tour {product_name}",
            "subtext": _short(tagline, 42),
            "browser_url": cta_url or product_name.lower() + ".app",
            "narration": f"Here is the full {product_name} experience from top to bottom.",
        }

    if kind == "browser_sim":
        return {
            "kind": kind,
            "purpose": "Interactive Demo",
            "duration": 3.5,
            "transition": trans,
            "badge": "LIVE DEMO",
            "headline": "See it in action",
            "browser_url": cta_url or product_name.lower() + ".app",
            "button_label": _short(cta_text or "LAUNCH", 16).upper(),
            "success_text": "Done!",
            "items": [{"label": it["title"][:22], "before": "PENDING", "after": "READY"} for it in _feat_items(3)],
            "narration": f"Watch how effortlessly {product_name} moves from setup to live output.",
        }

    if kind == "feature_ticker":
        items = _feat_items(5)
        return {
            "kind": kind,
            "purpose": "Feature Sprint",
            "duration": 3.0,
            "transition": trans,
            "badge": "ALL IN ONE",
            "headline": _short(tagline, 48),
            "items": items,
            "narration": f"Packed with {', '.join(it['title'] for it in items[:3])}, all in one place.",
        }

    if kind == "card_pop":
        items = _feat_items(3)
        return {
            "kind": kind,
            "purpose": "Core Takeaways",
            "duration": 3.2,
            "transition": trans,
            "headline": f"Why {product_name}",
            "items": items,
            "stamp": "READY",
            "narration": f"Three big wins: {', '.join(it['title'] for it in items[:3])}.",
        }

    if kind == "flow_diagram":
        items = _feat_items(3)
        for i, it in enumerate(items):
            it["action"] = ["starts", "drives", "outputs"][i % 3]
            it["icon"] = ["document", "gear", "shield"][i % 3]
        return {
            "kind": kind,
            "purpose": "Workflow Diagram",
            "duration": 4.2,
            "transition": trans,
            "badge": "HOW IT WORKS",
            "headline": f"How {product_name} works",
            "items": items,
            "narration": f"First {items[0]['title']}, then it connects straight into {items[-1]['title']}.",
        }

    if kind == "timeline_track":
        items = _feat_items(3)
        for i, it in enumerate(items):
            it["badge"] = f"STEP {i + 1}"
            it["icon"] = ["document", "bolt", "shield"][i % 3]
        return {
            "kind": kind,
            "purpose": "Timeline Journey",
            "duration": 4.0,
            "transition": trans,
            "badge": "TIMELINE",
            "headline": f"{product_name} step by step",
            "items": items,
            "narration": f"Tracing each milestone from {items[0]['title']} to {items[-1]['title']}.",
        }

    if kind == "concept_map":
        items = _feat_items(3)
        return {
            "kind": kind,
            "purpose": "Concept Pillars",
            "duration": 3.8,
            "transition": trans,
            "badge": "KEY IDEAS",
            "headline": _short(product_name, 34),
            "items": items,
            "narration": f"Everything ties back to {', '.join(it['title'] for it in items[:3])}.",
        }

    if kind == "typing_cta":
        return {
            "kind": kind,
            "purpose": "Conversion CTA",
            "duration": 3.4,
            "transition": "none",
            "headline": _short(cta_text or "Get started", 26),
            "highlight": "today",
            "typing_placeholder": f"you@{cta_url or 'example.com'}",
            "typing_text": f"hello@{cta_url or 'example.com'}",
            "button_label": "TRY NOW",
            "success_text": "You're in!",
            "narration": f"Ready to jump in? Check out {cta_url or product_name} today.",
        }

    # kinetic_statement default
    hook_sent = key_sents[0]["text"] if key_sents else tagline
    return {
        "kind": "kinetic_statement",
        "purpose": "Opening Hook",
        "duration": 2.9,
        "transition": trans,
        "badge": cat.replace("_", " ").upper()[:18],
        "headline": _short(hook_sent, 58),
        "highlight": _short(keywords[0] if keywords else product_name, 22),
        "narration": _short(hook_sent, 110),
    }


def _draft_with_ollama(
    dossier: dict[str, Any],
    arc: dict[str, Any],
    raw_text: str,
    model: str | None = None,
    base_url: str = DEFAULT_OLLAMA_URL,
) -> tuple[dict[str, Any], str]:
    status = get_ollama_status(base_url=base_url)
    if not status["running"]:
        raise RuntimeError("Ollama server is not running on http://127.0.0.1:11434")
    chosen = pick_best_local_model(model, status["models"])
    if not chosen:
        raise RuntimeError("No local Ollama models installed.")

    compact_evidence = {
        "title": dossier["title"],
        "tagline": dossier["tagline"],
        "category": dossier["profile"]["primary_category"],
        "secondary_tags": dossier["profile"]["secondary_tags"],
        "audience": dossier["profile"]["audience_hint"],
        "tone": dossier["profile"]["tone"],
        "keywords": [k["term"] for k in dossier["keywords"][:10]],
        "keyphrases": dossier["keyphrases"][:6],
        "features": [{"title": f.get("title"), "desc": f.get("description", "")[:90]} for f in dossier["features"][:5]],
        "real_stats": [{"label": s.get("label"), "value": s.get("value")} for s in dossier["stats"][:4]],
        "comparisons": dossier["comparisons"][:2],
        "quotes": dossier["quotes"][:2],
        "key_facts": [ks["text"][:140] for ks in dossier["key_sentences"][:4]],
        "images_available": len(dossier["image_catalog"]),
    }
    user_prompt = (
        f"Narrative Arc: {arc['name']} — {arc['description']}\n"
        f"Requested Scene Slots (keep length 4-6, rearrange middle only if stronger): {arc['slots']}\n"
        f"EVIDENCE JSON:\n{json.dumps(compact_evidence, ensure_ascii=False)}"
    )

    resp = requests.post(
        f"{base_url}/api/chat",
        json={
            "model": chosen,
            "stream": False,
            "format": "json",
            "keep_alive": "20m",
            "options": {"temperature": 0.35, "num_ctx": 2048, "num_predict": 780},
            "messages": [
                {"role": "system", "content": _DIRECTOR_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        },
        timeout=120,
    )
    if not resp.ok:
        raise RuntimeError(f"Ollama HTTP {resp.status_code}: {resp.text[:180]}")
    content = (resp.json().get("message") or {}).get("content", "")
    return _extract_json_obj(content), chosen


def _sanitize_hallucinated_numbers(text: str, allowed_nums: set[str], fallback: str) -> str:
    found = re.findall(r"\d+(?:\.\d+)?", text or "")
    for n in found:
        if n not in allowed_nums and n not in ("1", "2", "3", "4", "5", "2024", "2025", "2026"):
            return fallback
    return text


def create_video_plan(
    *,
    title: str,
    tagline: str = "",
    raw_text: str = "",
    cta_url: str = "",
    cta_text: str = "Try it today",
    features: list[dict[str, Any]] | None = None,
    sections: list[dict[str, Any]] | None = None,
    stats_hint: list[dict[str, Any]] | None = None,
    quotes_hint: list[str] | None = None,
    code_hint: list[str] | None = None,
    image_ids: list[str] | None = None,
    image_catalog: list[dict[str, Any]] | None = None,
    dossier: dict[str, Any] | None = None,
    mode: str = "product",
    variation: int = 0,
    brain_mode: str = "zero_llm",
    model: str | None = None,
    aspect_ratio: str = "16:9",
) -> dict[str, Any]:
    """
    Create a grounded, uniquely structured Video Plan & Script before rendering:
    1) Pure-Python NLP dossier (keywords, keyphrases, category, audience, tone, stats, comparisons)
    2) Anti-repetition dynamic narrative arc selector (8 blueprints, varied scene order/length)
    3) Optional local Ollama script director (auto fallback to deterministic NLP planner)
    4) Strict number grounding + smart image assignment across scraped & user-uploaded assets
    """
    merged_imgs: list[str] = []
    for fid in (image_ids or []):
        if fid and fid not in merged_imgs:
            merged_imgs.append(fid)
    for m in (image_catalog or []):
        fid = str(m.get("file_id") or "")
        if fid and fid not in merged_imgs:
            merged_imgs.append(fid)

    active_dossier = dossier or analyze_content_dossier(
        title=title,
        tagline=tagline,
        full_text=raw_text or " ".join(f"{f.get('title', '')} {f.get('description', '')}" for f in (features or [])),
        sections=sections,
        stats_hint=stats_hint,
        quotes_hint=quotes_hint,
        code_hint=code_hint,
        image_catalog=image_catalog,
        features=features,
    )

    cat = active_dossier["profile"]["primary_category"]
    arc = _pick_unique_arc(
        dossier=active_dossier,
        mode="explainer" if mode == "explainer" else "product",
        image_count=len(merged_imgs),
        variation=variation,
        seed_text=f"{title}:{tagline}",
    )
    suggested_style, suggested_music = _pick_style_and_music(arc, cat, bool(merged_imgs))
    allowed_nums = _allowed_numbers(active_dossier, raw_text)

    # Start with grounded deterministic skeleton for every chosen slot
    base_scenes: list[dict[str, Any]] = [
        _build_scene_defaults_from_dossier(
            kind=sk,
            idx=i,
            total=len(arc["slots"]),
            dossier=active_dossier,
            product_name=title,
            tagline=tagline or active_dossier["tagline"],
            cta_url=cta_url,
            cta_text=cta_text,
            variation=variation,
        )
        for i, sk in enumerate(arc["slots"])
    ]

    used_llm = False
    engine = "nlp_director"
    llm_notice = ""
    angle = f"Position {title} for {active_dossier['profile']['audience_hint']} using a {active_dossier['profile']['tone']} tone."
    why_this_plan = (
        f"Selected '{arc['name']}' because the page classified as '{cat}' "
        f"with {len(merged_imgs)} visual asset(s), {len(active_dossier['stats'])} real stat(s), "
        f"and {len(active_dossier['features'])} feature point(s)."
    )
    video_title = f"{title}: {_short(arc['name'], 32)}"

    if brain_mode != "zero_llm":
        try:
            llm_obj, chosen_model = _draft_with_ollama(active_dossier, arc, raw_text, model=model)
            used_llm = True
            engine = f"ollama:{chosen_model}"
            video_title = _short(llm_obj.get("video_title") or video_title, 54)
            angle = _clean(llm_obj.get("angle")) or angle
            why_this_plan = _clean(llm_obj.get("why_this_plan")) or why_this_plan
            llm_scenes = llm_obj.get("scenes") if isinstance(llm_obj.get("scenes"), list) else []

            for i, base_sc in enumerate(base_scenes):
                if i >= len(llm_scenes) or not isinstance(llm_scenes[i], dict):
                    continue
                ls = llm_scenes[i]
                hl = _short(ls.get("headline") or "", 62)
                if hl:
                    base_sc["headline"] = _sanitize_hallucinated_numbers(hl, allowed_nums, base_sc.get("headline", ""))
                sub = _short(ls.get("subtext") or "", 60)
                if sub:
                    base_sc["subtext"] = _sanitize_hallucinated_numbers(sub, allowed_nums, base_sc.get("subtext", ""))
                hlight = _short(ls.get("highlight") or "", 24)
                if hlight and base_sc["kind"] not in ("dot_matrix", "counter_ticker"):
                    base_sc["highlight"] = _sanitize_hallucinated_numbers(hlight, allowed_nums, base_sc.get("highlight", ""))
                narr = _clean(ls.get("narration") or "")
                if len(narr.split()) >= 4:
                    base_sc["narration"] = _sanitize_hallucinated_numbers(narr, allowed_nums, base_sc.get("narration", ""))
                purpose = _short(ls.get("purpose") or "", 28)
                if purpose:
                    base_sc["purpose"] = purpose
                badge = _short(ls.get("badge") or "", 16).upper()
                if badge:
                    base_sc["badge"] = badge
                if isinstance(ls.get("items"), list) and len(ls["items"]) >= 2 and base_sc["kind"] in ("card_pop", "checklist_pop", "feature_ticker"):
                    clean_items = []
                    for j, it in enumerate(ls["items"][:5]):
                        if isinstance(it, dict) and _clean(it.get("title")):
                            clean_items.append({
                                "badge": _short(it.get("badge") or f"0{j + 1}", 10).upper(),
                                "title": _short(it.get("title"), 30),
                                "desc": _short(it.get("desc") or "", 46),
                            })
                    if len(clean_items) >= 2:
                        base_sc["items"] = clean_items
        except Exception as exc:
            llm_notice = str(exc)
            engine = "nlp_director_fallback"
            if brain_mode == "local_llm":
                raise

    # Assign scraped + user-uploaded images smartly across visual scenes
    _assign_images(base_scenes, merged_imgs, image_catalog or active_dossier.get("image_catalog") or [])

    # Convert into clean SceneInput dicts ready for /api/preview & /api/render
    scene_inputs: list[dict[str, Any]] = []
    plan_steps: list[dict[str, Any]] = []
    for i, sc in enumerate(base_scenes):
        sid = f"plan_{uuid.uuid4().hex[:6]}_{i + 1}"
        device = "phone" if aspect_ratio == "9:16" else "laptop"
        si = SceneInput(
            id=sid,
            kind=sc["kind"],
            duration=float(sc.get("duration") or 3.2),
            transition=sc.get("transition") or ("none" if i == len(base_scenes) - 1 else "slide_left"),
            badge=str(sc.get("badge") or ""),
            headline=str(sc.get("headline") or ""),
            highlight=str(sc.get("highlight") or ""),
            subtext=str(sc.get("subtext") or ""),
            stamp=str(sc.get("stamp") or ""),
            items=list(sc.get("items") or []),
            device_frame=device,
            browser_url=str(sc.get("browser_url") or cta_url or ""),
            typing_placeholder=str(sc.get("typing_placeholder") or "you@example.com"),
            typing_text=str(sc.get("typing_text") or "hello@example.com"),
            button_label=str(sc.get("button_label") or "TRY NOW"),
            success_text=str(sc.get("success_text") or "Done!"),
            image_id=sc.get("image_id"),
            image_ids=list(sc.get("image_ids") or []),
            narration=str(sc.get("narration") or ""),
        ).model_dump()
        scene_inputs.append(si)
        plan_steps.append({
            "step": i + 1,
            "kind": sc["kind"],
            "purpose": sc.get("purpose") or sc["kind"].replace("_", " ").title(),
            "headline": si["headline"],
            "narration": si["narration"],
            "has_image": bool(si.get("image_id") or si.get("image_ids")),
        })

    script_summary = " ".join(s["narration"] for s in plan_steps if s["narration"]).strip()

    return {
        "plan_id": uuid.uuid4().hex[:10],
        "video_title": video_title,
        "engine": engine,
        "used_llm": used_llm,
        "llm_notice": llm_notice,
        "arc_id": arc["id"],
        "arc_name": arc["name"],
        "scene_order": [s["kind"] for s in scene_inputs],
        "site_category": cat,
        "secondary_tags": active_dossier["profile"]["secondary_tags"],
        "confidence": active_dossier["profile"]["confidence"],
        "audience": active_dossier["profile"]["audience_hint"],
        "tone": active_dossier["profile"]["tone"],
        "angle": angle,
        "why_this_plan": why_this_plan,
        "keywords": [k["term"] for k in active_dossier["keywords"][:12]],
        "keyphrases": active_dossier["keyphrases"][:8],
        "stats_found": active_dossier["stats"][:5],
        "images_used": len(merged_imgs),
        "suggested_style": suggested_style,
        "suggested_music": suggested_music,
        "script_summary": script_summary,
        "plan_steps": plan_steps,
        "scenes": scene_inputs,
        "dossier": active_dossier,
    }
