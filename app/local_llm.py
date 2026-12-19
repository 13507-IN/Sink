from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path
from typing import Any

import requests

from .explainer_parser import classify_explainer_domain, parse_explainer_text, pick_icon


DEFAULT_OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
RECOMMENDED_MODEL = "qwen2.5:1.5b"

VALID_DOMAINS = {"tech_systems", "politics_policy", "economics_finance", "science_howto", "general_topic"}
VALID_FORMS = {"explainer_workflow", "explainer_timeline", "explainer_debate", "explainer_concept"}
VALID_STYLES = {"blueprint_tech", "vox_editorial", "paper_craft", "dark_saas", "editorial", "neo_brutal"}
VALID_MUSIC = {
    "ambient_pulse",
    "cinematic_build",
    "lo_fi_chill",
    "upbeat_tech",
    "clean_corporate",
    "dark_focus_beat",
    "warm_acoustic_pulse",
    "none",
}
VALID_ICONS = {"user", "server", "scale", "chart", "document", "shield", "clock", "bolt", "globe", "gear"}

_PREFERRED_ORDER = (
    "qwen2.5:3b",
    "qwen2.5:1.5b",
    "qwen2.5:7b",
    "llama3.2:3b",
    "llama3.2:1b",
    "phi3.5",
    "gemma2:2b",
    "qwen2.5",
    "llama3.2",
)

_SYSTEM_PROMPT = """Convert any explanatory text into clean JSON for animated diagram videos and voiceover.
Output ONLY valid JSON (no markdown, no prose).
Valid domains: tech_systems, politics_policy, economics_finance, science_howto, general_topic.
Valid visual_form: explainer_workflow, explainer_timeline, explainer_debate, explainer_concept.
Valid style_pack: blueprint_tech, vox_editorial, paper_craft, dark_saas, editorial.
Valid icons: user, server, scale, chart, document, shield, clock, bolt, globe, gear.

Rules:
- topic: short 1-4 word title (e.g. "Hashing", "OAuth 2.0", "How a Bill Becomes Law").
- flow_steps (3-4 nodes): title MUST be 2-4 words, action MUST be 1-2 short verb words ("maps", "verifies", "approves", "triggers", "outputs"), desc MUST be 4-7 words.
- pillars (3 items): distinct key takeaways or applications, title 2-3 words, desc 4-7 words.
- compare_items (only if text has pros/cons or debate): [{before, after}].
- timeline_items (only if text has dates/phases): [{badge, title, desc, icon}].
- *_narration: crisp, punchy 1-2 conversational spoken sentences (10-20 words, natural pauses with commas) explaining HOW and WHY clearly like a great tech/Reels creator.
- Never copy broken sentence fragments; never invent percentages/numbers not in the input.

Example JSON keys:
{
  "topic": "Hashing",
  "domain": "tech_systems",
  "visual_form": "explainer_workflow",
  "style_pack": "blueprint_tech",
  "hook_headline": "Turning any data into one fixed fingerprint",
  "hook_narration": "Think of hashing like creating a compact digital fingerprint for any piece of data.",
  "flow_headline": "How a Hash Function Works",
  "flow_steps": [
    {"badge": "INPUT", "title": "Any Input Data", "action": "feeds", "desc": "Keys, passwords, or files", "icon": "document"},
    {"badge": "MATH", "title": "Hash Function", "action": "outputs", "desc": "One-way scrambling math", "icon": "gear"},
    {"badge": "OUTPUT", "title": "Fixed Digest", "action": "powers", "desc": "Short unique hash code", "icon": "shield"}
  ],
  "flow_narration": "A hash function scrambles variable input through one-way math into a fixed-size hash code.",
  "pillars": [
    {"title": "Hash Tables", "desc": "Instant O(1) data lookup", "icon": "server"},
    {"title": "Password Safety", "desc": "Hides raw password text", "icon": "shield"},
    {"title": "Integrity Check", "desc": "Spots any file change", "icon": "bolt"}
  ],
  "pillars_narration": "Because hashes are deterministic and compact, systems rely on them for hash tables and password security.",
  "takeaway": "Any data in, one fixed fingerprint out",
  "takeaway_narration": "In short, hashing converts variable data into a compact fingerprint that powers fast lookup and security."
}"""


def _is_ollama_installed() -> bool:
    if shutil.which("ollama"):
        return True
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app and (Path(local_app) / "Programs" / "Ollama" / "ollama.exe").exists():
        return True
    return False


def get_ollama_status(base_url: str = DEFAULT_OLLAMA_URL) -> dict[str, Any]:
    installed = _is_ollama_installed()
    try:
        res = requests.get(f"{base_url}/api/tags", timeout=1.5)
        if res.ok:
            data = res.json()
            models = [m.get("name", "").strip() for m in data.get("models", []) if m.get("name")]
            return {
                "installed": True,
                "running": True,
                "models": models,
                "recommended_model": RECOMMENDED_MODEL,
                "active_default": pick_best_local_model(None, models),
            }
    except Exception:
        pass
    return {
        "installed": installed,
        "running": False,
        "models": [],
        "recommended_model": RECOMMENDED_MODEL,
        "active_default": None,
    }


def pick_best_local_model(requested: str | None, available: list[str]) -> str | None:
    if not available:
        return None
    if requested and requested in available:
        return requested
    if requested:
        req_low = requested.lower()
        for m in available:
            if m.lower().startswith(req_low):
                return m
    for pref in _PREFERRED_ORDER:
        for m in available:
            if m.lower() == pref or m.lower().startswith(pref):
                return m
    return available[0]


def pull_ollama_model(model: str = RECOMMENDED_MODEL, base_url: str = DEFAULT_OLLAMA_URL) -> dict[str, Any]:
    """Synchronously pull a local Ollama model (used by explicit API pull action)."""
    res = requests.post(
        f"{base_url}/api/pull",
        json={"name": model, "stream": False},
        timeout=600,
    )
    if not res.ok:
        raise RuntimeError(f"Ollama pull failed ({res.status_code}): {res.text[:240]}")
    return {"model": model, "status": "ready", "detail": res.json()}


def _clean(s: Any) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip()


_DANGLING_END = frozenset({"a", "an", "the", "of", "to", "in", "on", "for", "by", "with", "into", "any", "and", "or"})


def _short(s: Any, max_chars: int = 44) -> str:
    txt = _clean(s).strip(".,;:- ")
    if len(txt) <= max_chars:
        return txt
    cut = txt[: max_chars - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    words = cut.rstrip(".,;:- ").split()
    while len(words) >= 3 and words[-1].lower() in _DANGLING_END:
        words.pop()
    return " ".join(words).rstrip(".,;:- ")


def _extract_json_obj(raw_content: str) -> dict[str, Any]:
    text = (raw_content or "").strip()
    if not text:
        raise ValueError("Empty response from local LLM")
    # Strip markdown code fences if a small model emitted them anyway
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I | re.S).strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        raise ValueError("Local LLM did not return valid JSON")
    obj = json.loads(m.group(0))
    if not isinstance(obj, dict):
        raise ValueError("Local LLM JSON root is not an object")
    return obj


def _safe_icon(val: Any, context_txt: str, domain: str) -> str:
    cand = _clean(val).lower()
    if cand in VALID_ICONS:
        return cand
    return pick_icon(context_txt, domain)


def _normalize_llm_payload(raw_llm: dict[str, Any], raw_text: str, domain_hint: str, length_preset: str) -> dict[str, Any]:
    """Validate & enrich LLM JSON with strict bounds and safe fallback slots."""
    base = parse_explainer_text(raw_text, domain_hint=domain_hint, length_preset=length_preset)

    domain = _clean(raw_llm.get("domain"))
    if domain_hint and domain_hint != "auto":
        domain = domain_hint
    elif domain not in VALID_DOMAINS:
        domain = base["domain"] or classify_explainer_domain(raw_text)

    topic = _short(raw_llm.get("topic") or base["topic"], 42) or base["topic"]
    visual_form = _clean(raw_llm.get("visual_form"))
    if visual_form not in VALID_FORMS:
        visual_form = base["suggested_form"]
    if visual_form == "explainer_timeline" and len(base["timeline_items"]) < 2:
        visual_form = base["suggested_form"]
    elif visual_form == "explainer_debate" and not base["compare_items"]:
        visual_form = base["suggested_form"]

    style_pack = _clean(raw_llm.get("style_pack"))
    if style_pack not in VALID_STYLES:
        style_pack = base["suggested_style"]

    music_style = _clean(raw_llm.get("music_style"))
    if music_style not in VALID_MUSIC:
        music_style = base["suggested_music"]

    hook = _short(raw_llm.get("hook_headline") or raw_llm.get("hook") or base["hook"], 72) or base["hook"]
    hook_narr = _clean(raw_llm.get("hook_narration")) or base["hook_narration"]
    takeaway = _short(raw_llm.get("takeaway") or base["takeaway"], 68) or base["takeaway"]
    takeaway_narr = _clean(raw_llm.get("takeaway_narration")) or base["takeaway_narration"]

    max_items = 3 if length_preset == "short" else 4

    # Workflow steps
    llm_steps = raw_llm.get("flow_steps") if isinstance(raw_llm.get("flow_steps"), list) else []
    flow_steps: list[dict[str, str]] = []
    for idx, st in enumerate(llm_steps[:max_items]):
        if not isinstance(st, dict) or not _clean(st.get("title")):
            continue
        title = _short(st.get("title"), 24)
        desc = _short(st.get("desc"), 46)
        action = _short(st.get("action") or ("next" if idx < len(llm_steps) - 1 else "done"), 16).lower()
        flow_steps.append(
            {
                "badge": _short(st.get("badge") or f"0{idx + 1}", 12).upper(),
                "title": title,
                "action": action,
                "desc": desc or title,
                "icon": _safe_icon(st.get("icon"), f"{title} {desc}", domain),
                "narration": _clean(st.get("narration")) or f"{title}: {desc}".strip(": "),
            }
        )
    if len(flow_steps) < 2:
        flow_steps = base["workflow_steps"]

    # Pillars
    llm_pillars = raw_llm.get("pillars") if isinstance(raw_llm.get("pillars"), list) else []
    pillars: list[dict[str, str]] = []
    seen_pillar_titles: set[str] = set()
    seen_pillar_descs: set[str] = set()
    for idx, pl in enumerate(llm_pillars[:max_items]):
        if not isinstance(pl, dict) or not _clean(pl.get("title")):
            continue
        title = _short(pl.get("title"), 24)
        desc = _short(pl.get("desc"), 46)
        title_key = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
        desc_key = re.sub(r"[^a-z0-9]+", " ", (desc or title).lower()).strip()
        if not title_key or title_key in seen_pillar_titles or desc_key in seen_pillar_descs:
            continue
        seen_pillar_titles.add(title_key)
        seen_pillar_descs.add(desc_key)
        pillars.append(
            {
                "badge": _short(pl.get("badge") or f"0{idx + 1}", 12).upper(),
                "title": title,
                "desc": desc or title,
                "icon": _safe_icon(pl.get("icon"), f"{title} {desc}", domain),
                "narration": _clean(pl.get("narration")) or f"{title}. {desc}".strip(". "),
            }
        )
    if len(pillars) < 2:
        pillars = base["pillars"]

    # Timeline items
    llm_tl = raw_llm.get("timeline_items") if isinstance(raw_llm.get("timeline_items"), list) else []
    timeline_items: list[dict[str, str]] = []
    for idx, tl in enumerate(llm_tl[:max_items]):
        if not isinstance(tl, dict) or not _clean(tl.get("title")):
            continue
        title = _short(tl.get("title"), 24)
        desc = _short(tl.get("desc"), 46)
        timeline_items.append(
            {
                "badge": _short(tl.get("badge") or f"STAGE {idx + 1}", 14).upper(),
                "title": title,
                "desc": desc or title,
                "icon": _safe_icon(tl.get("icon"), f"{title} {desc}", domain),
                "narration": _clean(tl.get("narration")) or f"{title}. {desc}".strip(". "),
            }
        )
    # A workflow is not a timeline. Only retain model-created milestones when
    # the source parser independently found at least two chronological markers.
    if len(base["timeline_items"]) < 2:
        timeline_items = []
    elif len(timeline_items) < 2:
        timeline_items = base["timeline_items"]

    # Debate / comparison pairs
    llm_cmp = raw_llm.get("compare_items") if isinstance(raw_llm.get("compare_items"), list) else []
    compare_items: list[dict[str, str]] = []
    for cp in llm_cmp[:3]:
        if not isinstance(cp, dict):
            continue
        b = _short(cp.get("before"), 54)
        a = _short(cp.get("after"), 54)
        if b and a:
            compare_items.append({"before": b, "after": a, "narration": f"{b} versus {a}."})
    # Do not let a model invent a debate/comparison when the source contains no
    # contrast to explain. The parser's extraction is the source-evidence gate.
    if not base["compare_items"]:
        compare_items = []
    elif not compare_items:
        compare_items = base["compare_items"]

    # Stats (strictly retain real numeric tokens only if numeric digits exist)
    llm_stats = raw_llm.get("stats") if isinstance(raw_llm.get("stats"), list) else []
    stat_items: list[dict[str, Any]] = []
    source_stat_digits = {
        digit
        for item in base["stat_items"]
        for digit in re.findall(r"\d+(?:\.\d+)?", str(item.get("after") or ""))
    }
    for st in llm_stats[:4]:
        if not isinstance(st, dict):
            continue
        val = _short(st.get("after") or st.get("value") or "", 16)
        lbl = _short(st.get("label") or "", 26)
        if not lbl or not re.search(r"\d", val):
            continue
        # A matching number somewhere in the text is not enough: require a
        # metric with that value to have been extracted from the source.
        digits = re.findall(r"\d+(?:\.\d+)?", val)
        if not digits or any(d not in source_stat_digits for d in digits):
            continue
        try:
            pct = float(st.get("pct") or 65.0)
        except Exception:
            pct = 65.0
        stat_items.append(
            {
                "label": lbl,
                "after": val,
                "pct": min(100.0, max(12.0, pct)),
                "desc": _short(st.get("desc") or "", 54),
                "icon": _safe_icon(st.get("icon"), lbl, domain),
                "narration": _clean(st.get("narration")) or f"{lbl}: {val}.",
            }
        )
    if not stat_items:
        stat_items = base["stat_items"]

    return {
        "topic": topic,
        "domain": domain,
        "hook": hook,
        "hook_narration": hook_narr,
        "takeaway": takeaway,
        "takeaway_narration": takeaway_narr,
        "suggested_form": visual_form,
        "suggested_style": style_pack,
        "suggested_music": music_style,
        "flow_headline": _short(raw_llm.get("flow_headline") or "", 52),
        "workflow_steps": flow_steps,
        "timeline_items": timeline_items,
        "compare_headline": _short(raw_llm.get("compare_headline") or base["compare_headline"], 50),
        "compare_left": _short(raw_llm.get("compare_left") or base["compare_left"], 24),
        "compare_right": _short(raw_llm.get("compare_right") or base["compare_right"], 24),
        "compare_items": compare_items,
        "stat_items": stat_items,
        "pillars": pillars,
        "workflow_narration": _clean(raw_llm.get("flow_narration")) or base["workflow_narration"],
        "timeline_narration": _clean(raw_llm.get("timeline_narration")) or base["timeline_narration"],
        "debate_narration": _clean(raw_llm.get("debate_narration")) or base["debate_narration"],
        "stat_narration": _clean(raw_llm.get("stat_narration")) or base["stat_narration"],
        "pillars_narration": _clean(raw_llm.get("pillars_narration")) or base["pillars_narration"],
    }


def parse_explainer_with_ollama(
    text: str,
    domain_hint: str = "auto",
    length_preset: str = "standard",
    model: str | None = None,
    base_url: str = DEFAULT_OLLAMA_URL,
) -> dict[str, Any]:
    """Use a local Ollama model to extract deep semantic structure + voiceover scripts."""
    raw = (text or "").strip()
    if len(raw.split()) < 6:
        raise ValueError("Please enter a short paragraph or workflow description (at least a few sentences).")

    status = get_ollama_status(base_url=base_url)
    if not status["running"]:
        raise RuntimeError("Ollama server is not running on http://127.0.0.1:11434")

    chosen = pick_best_local_model(model, status["models"])
    if not chosen:
        raise RuntimeError(f"No Ollama models installed yet. Pull `{RECOMMENDED_MODEL}` first.")

    user_prompt = (
        f"Domain hint: {domain_hint}, length: {length_preset}.\n"
        f"Explain & structure this input text:\n\"\"\"\n{raw[:2600]}\n\"\"\""
    )

    resp = requests.post(
        f"{base_url}/api/chat",
        json={
            "model": chosen,
            "stream": False,
            "format": "json",
            "keep_alive": "20m",
            "options": {"temperature": 0.15, "num_ctx": 1536, "num_predict": 620},
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        },
        timeout=150,
    )
    if not resp.ok:
        raise RuntimeError(f"Ollama returned HTTP {resp.status_code}: {resp.text[:240]}")

    payload = resp.json()
    content = (payload.get("message") or {}).get("content", "")
    parsed_json = _extract_json_obj(content)
    normalized = _normalize_llm_payload(parsed_json, raw, domain_hint, length_preset)
    normalized["engine"] = f"ollama:{chosen}"
    normalized["used_llm"] = True
    return normalized


def parse_explainer_smart(
    text: str,
    domain_hint: str = "auto",
    length_preset: str = "standard",
    brain_mode: str = "auto",
    model: str | None = None,
    base_url: str = DEFAULT_OLLAMA_URL,
) -> dict[str, Any]:
    """
    Unified explainer analyzer:
    - brain_mode="zero_llm": deterministic zero-LLM parser only
    - brain_mode="local_llm": require local Ollama model
    - brain_mode="auto": try local Ollama first, smoothly fall back to deterministic parser if unavailable
    """
    if brain_mode == "zero_llm":
        res = parse_explainer_text(text, domain_hint=domain_hint, length_preset=length_preset)
        res["engine"] = "zero_llm"
        res["used_llm"] = False
        return res

    if brain_mode == "local_llm":
        return parse_explainer_with_ollama(
            text,
            domain_hint=domain_hint,
            length_preset=length_preset,
            model=model,
            base_url=base_url,
        )

    # Auto mode: prefer local Ollama when ready, otherwise seamlessly fall back
    status = get_ollama_status(base_url=base_url)
    if status["running"] and status["models"]:
        try:
            return parse_explainer_with_ollama(
                text,
                domain_hint=domain_hint,
                length_preset=length_preset,
                model=model,
                base_url=base_url,
            )
        except Exception as exc:
            fallback = parse_explainer_text(text, domain_hint=domain_hint, length_preset=length_preset)
            fallback["engine"] = "zero_llm_fallback"
            fallback["used_llm"] = False
            fallback["llm_notice"] = str(exc)
            return fallback

    fallback = parse_explainer_text(text, domain_hint=domain_hint, length_preset=length_preset)
    fallback["engine"] = "zero_llm_fallback"
    fallback["used_llm"] = False
    fallback["llm_notice"] = (
        "No local Ollama model downloaded yet." if status["running"] else "Ollama is not running yet."
    )
    return fallback
