from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

import numpy as np


_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "can", "could",
        "did", "do", "does", "for", "from", "had", "has", "have", "he", "her", "here",
        "hers", "him", "his", "how", "i", "if", "in", "into", "is", "it", "its", "just",
        "may", "might", "more", "most", "much", "must", "no", "not", "of", "on", "or",
        "our", "out", "over", "own", "s", "same", "she", "should", "so", "some", "such",
        "t", "than", "that", "the", "their", "them", "then", "there", "these", "they",
        "this", "those", "through", "to", "too", "under", "up", "very", "was", "we",
        "were", "what", "when", "where", "which", "while", "who", "why", "will", "with",
        "would", "you", "your",
    }
)

_ABBREV_MAP = {
    "U.S.": "US_ABBR",
    "U.K.": "UK_ABBR",
    "E.U.": "EU_ABBR",
    "e.g.": "EG_ABBR",
    "i.e.": "IE_ABBR",
    "Dr.": "Dr_ABBR",
    "Mr.": "Mr_ABBR",
    "Mrs.": "Mrs_ABBR",
    "Ms.": "Ms_ABBR",
    "No.": "No_ABBR",
    "vs.": "vs_ABBR",
    "etc.": "etc_ABBR",
}

_ICON_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("user", ("sign in", "click", "browser", "consent", "approve", "voter", "citizen", "consumer", "customer", "student", "client", "user")),
    ("server", ("backend", "server", "api", "cloud", "database", "db", "node", "cache", "cluster", "endpoint", "microservice", "dns", "container", "docker")),
    ("scale", ("law", "bill", "parliament", "congress", "senate", "court", "committee", "vote", "policy", "regulation", "judge", "constitution", "critics", "supporters", "debate", "majority", "minister", "president")),
    ("chart", ("rate", "inflation", "gdp", "market", "growth", "price", "cost", "budget", "revenue", "percent", "spike", "interest", "loan", "mortgage", "bank", "tax", "demand", "supply")),
    ("document", ("draft", "reading", "clause", "document", "report", "contract", "record", "data", "profile", "scope", "code", "file", "rule")),
    ("shield", ("auth", "token", "security", "verify", "password", "lock", "encrypt", "assent", "protect", "privacy", "isolates", "safe")),
    ("clock", ("month", "year", "day", "hour", "minute", "second", "time", "timeline", "phase", "stage", "history", "delay", "wait")),
    ("bolt", ("trigger", "instant", "fast", "speed", "energy", "power", "electricity", "surge", "action", "deploy", "spark")),
    ("globe", ("global", "world", "nation", "nationwide", "country", "internet", "network", "climate", "earth", "international", "export", "import")),
]

_DOMAIN_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("tech_systems", ("api", "server", "client", "oauth", "token", "database", "sql", "cloud", "docker", "kubernetes", "http", "https", "dns", "browser", "backend", "algorithm", "encrypt", "cache", "code", "software", "ai", "model", "neural", "app", "packet", "hash", "hashing", "hash table", "digest", "checksum", "indexing", "password", "cipher", "binary", "compiler", "key-value", "function", "math")),
    ("politics_policy", ("bill", "law", "parliament", "congress", "senate", "house", "minister", "president", "election", "vote", "majority", "committee", "court", "policy", "government", "constitution", "regulation", "treaty", "tax", "public", "democracy", "assent", "lok sabha", "rajya sabha")),
    ("economics_finance", ("inflation", "central bank", "interest rate", "gdp", "market", "economy", "fiscal", "monetary", "loan", "mortgage", "debt", "currency", "stock", "bond", "supply", "demand", "tariff", "trade", "budget", "price")),
    ("science_howto", ("cell", "dna", "atom", "energy", "gravity", "climate", "carbon", "solar", "virus", "immune", "neuron", "reaction", "planet", "orbit", "wave", "physics", "biology", "chemistry", "heat", "pressure")),
]

_SEQUENCE_LEAD_RE = re.compile(
    r"^(?:first(?:ly)?|then|next|after(?:\s+that|\s+the\s+[\w\s]+)?|second(?:ly)?|third(?:ly)?|finally|lastly|meanwhile|once\s+[^,]+|when\s+[^,]+|step\s*\d+)\b[:,]?\s*",
    re.I,
)
_CAUSAL_SPLIT_RE = re.compile(
    r"\b(redirects?\s+(?:to|back)|sends?\s+(?:back|to)?|passes?\s+to|goes?\s+to|leads?\s+to|triggers?|converts?\s+into|results?\s+in|swaps?[^,.]*for|exchanges?[^,.]*for|fetches?[^,.]*from|grants?|cools?\s+down|raises?|lowers?|pushes?)\b",
    re.I,
)
_TRANSFORM_RE = re.compile(
    r"\b(transforms?|transforming|maps?|mapping|converts?|converting|turns?|turning|translates?|translating|encodes?|compresses?)\s+([^,.]{3,52}?)\s+(?:in)?to\s+([^,.]{3,52})",
    re.I,
)
_USED_IN_RE = re.compile(
    r"\b(?:used\s+(?:in|for)|such\s+as|including|known\s+as|called|implementation\s+of|examples?\s+include)\s+([^.;]{4,72})",
    re.I,
)
_SUBJECT_DEF_RE = re.compile(
    r"^([A-Z][A-Za-z0-9\-/\s]{1,28}?)\s+(?:is|are|refers\s+to|means|represents|works\s+by)\b"
)
_CONTRAST_RE = re.compile(
    r"\b(however|whereas|on the other hand|while|unlike|instead of|proponents argue|supporters argue|critics warn|critics say|pros and cons|in contrast|yet)\b",
    re.I,
)
_YEAR_RE = re.compile(r"\b(1[789]\d{2}|20\d{2})\b")
_STAT_RE = re.compile(
    r"(?:[$£€₹]\s?\d+(?:\.\d+)?(?:\s?(?:B|M|K|T|trillion|billion|million)\b)?|\b\d+(?:\.\d+)?(?:\s?%|x\b|\s+(?:percent|times|months?|years?|days?|seconds?|ms)\b))",
    re.I,
)


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip()


_DANGLING_TAIL = frozenset(
    {"to", "the", "a", "an", "of", "on", "in", "for", "by", "with", "from", "and", "or", "plus", "as", "at", "into", "is", "are", "was", "their"}
)
_ATTRIBUTION_RE = re.compile(
    r"^(?:however,?\s+|meanwhile,?\s+|yet,?\s+|on the other hand,?\s+)?(?:(?:supporters|proponents|advocates|critics|opponents)\s+(?:argue|warn|say|claim|contend|fear)\s+(?:that\s+)?)?",
    re.I,
)


def _short(text: str, max_chars: int = 44) -> str:
    s = _clean(text).strip(".,;:- ")
    if len(s) <= max_chars:
        return s
    cut = s[: max_chars - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    words = cut.rstrip(".,;:- ").split()
    while len(words) >= 3 and words[-1].lower() in _DANGLING_TAIL:
        words.pop()
    return " ".join(words).rstrip(".,;:- ")


def _smart_label(clause: str, max_words: int = 3, fallback: str = "Key Concept") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9\s%$₹€£\-/&]", " ", clause or "")
    words = [w for w in cleaned.split() if w.lower() not in {"the", "a", "an", "that", "this", "which", "when", "once", "if", "is", "are"}]
    chosen = words[:max_words]
    while len(chosen) >= 2 and chosen[-1].lower() in _DANGLING_TAIL:
        chosen.pop()
    if not chosen:
        chosen = (clause or fallback).split()[:max_words]
    out = " ".join(chosen).strip()
    if not out:
        return fallback
    return out[:1].upper() + out[1:]


def _strip_citations(raw: str) -> str:
    text = re.sub(r"\[\d+(?:,\s*\d+)*\]", "", raw)
    text = re.sub(r"[*_`#>]+", " ", text)
    return text.strip()


def _split_sentences(raw_text: str) -> tuple[str | None, list[str]]:
    text = _strip_citations(raw_text)
    raw_lines = [_clean(ln) for ln in text.splitlines() if _clean(ln)]
    if not raw_lines:
        return None, []

    explicit_title: str | None = None
    first = raw_lines[0]
    if len(raw_lines) >= 2 and len(first.split()) <= 10 and not first.endswith("."):
        explicit_title = first.rstrip(":").strip()
        body = " ".join(raw_lines[1:])
    else:
        # Check if first sentence looks like a short header before a period followed by more sentences
        body = "\n".join(raw_lines)

    # Restore bullets/numbered lines as sentence boundaries
    body = re.sub(r"(?:^|\n)\s*(?:[-•*]|\d+[.)]|step\s*\d+[:.]?)\s+", ". ", body, flags=re.I)
    body = body.replace("\n", " ")

    protected = body
    for k, v in _ABBREV_MAP.items():
        protected = protected.replace(k, v)
    protected = re.sub(r"(\d)\.(\d)", r"\1DECIMAL_DOT\2", protected)

    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", protected) if p.strip()]
    sentences: list[str] = []
    for p in parts:
        restored = p
        for k, v in _ABBREV_MAP.items():
            restored = restored.replace(v, k)
        restored = _clean(restored.replace("DECIMAL_DOT", "."))
        if len(restored.split()) >= 3:
            sentences.append(restored)

    if explicit_title is None and len(sentences) >= 2 and len(sentences[0].split()) <= 8:
        explicit_title = sentences[0].rstrip(".!?")
        sentences = sentences[1:]
    return explicit_title, sentences


def classify_explainer_domain(text: str, domain_hint: str = "auto") -> str:
    if domain_hint and domain_hint != "auto":
        return domain_hint
    blob = f" {text.lower()} "
    best_domain = "general_topic"
    best_score = 0
    for domain, kws in _DOMAIN_RULES:
        score = sum(blob.count(kw) for kw in kws)
        if score > best_score:
            best_score = score
            best_domain = domain
    return best_domain if best_score >= 2 else "general_topic"


def pick_icon(text: str, domain: str = "general_topic") -> str:
    low = (text or "").lower()
    for icon, kws in _ICON_RULES:
        if any(w in low for w in kws):
            return icon
    fallback = {
        "tech_systems": "server",
        "politics_policy": "scale",
        "economics_finance": "chart",
        "science_howto": "bolt",
    }
    return fallback.get(domain, "gear")


def _rank_sentences_textrank(sentences: list[str]) -> list[tuple[int, float]]:
    n = len(sentences)
    if n == 0:
        return []
    if n == 1:
        return [(0, 1.0)]

    tokenized: list[Counter[str]] = []
    df: Counter[str] = Counter()
    for s in sentences:
        toks = [w for w in re.findall(r"[a-z0-9]{2,}", s.lower()) if w not in _STOPWORDS]
        c = Counter(toks)
        tokenized.append(c)
        for t in c:
            df[t] += 1

    vocab = {t: idx for idx, t in enumerate(df.keys())}
    if not vocab:
        return [(i, 1.0 - i * 0.05) for i in range(n)]

    mat = np.zeros((n, len(vocab)), dtype=np.float64)
    for i, c in enumerate(tokenized):
        for t, freq in c.items():
            idf = math.log((n + 1.0) / (df[t] + 1.0)) + 1.0
            mat[i, vocab[t]] = freq * idf
        norm = np.linalg.norm(mat[i])
        if norm > 1e-8:
            mat[i] /= norm

    sim = mat @ mat.T
    np.fill_diagonal(sim, 0.0)
    row_sums = sim.sum(axis=1, keepdims=True)
    trans = np.where(row_sums > 1e-8, sim / np.maximum(row_sums, 1e-8), 1.0 / n)

    scores = np.full(n, 1.0 / n, dtype=np.float64)
    d = 0.85
    for _ in range(16):
        scores = (1.0 - d) / n + d * (trans.T @ scores)

    # Slight position boost for thesis sentence and concluding takeaway
    out: list[tuple[int, float]] = []
    for i, sc in enumerate(scores):
        pos_bonus = 0.08 if i == 0 else (0.04 if i == n - 1 else 0.0)
        out.append((i, float(sc) + pos_bonus))
    out.sort(key=lambda x: x[1], reverse=True)
    return out


def _extract_transformation_flow(sentences: list[str], topic: str, domain: str) -> list[dict[str, str]]:
    """Build real Input -> Process -> Output -> Application nodes when text explains a transformation."""
    joined = " ".join(sentences)
    matches = list(_TRANSFORM_RE.finditer(joined))
    if not matches:
        return []

    def _score_match(m: re.Match[str]) -> int:
        tgt = m.group(3).lower()
        sc = len(tgt)
        if any(w in tgt for w in ("another", "other", "new", "some")):
            sc -= 25
        if any(w in tgt for w in ("fixed", "hash", "digest", "code", "law", "token", "signal", "energy")):
            sc += 30
        return sc

    tm = max(matches, key=_score_match)
    verb_raw = _clean(tm.group(1)).lower()
    verb = "maps" if "map" in verb_raw else ("transforms" if "transform" in verb_raw else ("converts" if "convert" in verb_raw else verb_raw))
    raw_in = _clean(tm.group(2))
    raw_out = _clean(tm.group(3))

    def _strip_quantifiers(s: str) -> str:
        s = re.sub(r"^(?:any|given|a|an|the)\s+", "", s, flags=re.I)
        s = re.sub(r"^(?:given)\s+", "", s, flags=re.I)
        return _clean(s)

    in_clean = _strip_quantifiers(raw_in)
    if "arbitrary size" in in_clean.lower():
        in_clean = "Arbitrary Input"
    out_clean = _strip_quantifiers(raw_out)
    out_lbl = re.sub(r"\s+called\s+.*$", "", out_clean, flags=re.I)
    if "values" in out_lbl.lower() and "fixed" in out_clean.lower():
        out_lbl = "Fixed Hash Code"

    in_title = _short(_smart_label(in_clean, max_words=3, fallback="Input Data"), 22)
    out_title = _short(_smart_label(out_lbl, max_words=3, fallback="Output Value"), 22)

    mech_title = f"{topic} Process"
    if domain == "tech_systems":
        for cand in sentences:
            fn_m = re.search(r"\b([A-Za-z0-9\-]+\s+function|algorithm|math(?:ematical)?\s+function|engine|server|protocol)\b", cand, re.I)
            if fn_m:
                mech_title = _short(_smart_label(fn_m.group(1), max_words=3, fallback=mech_title), 22)
                break
    elif len(topic.split()) <= 2:
        mech_title = f"{topic} Engine"

    # Extract concise sentence narrations paired nicely
    in_narr = sentences[0]
    out_narr = next((s for s in sentences if _TRANSFORM_RE.search(s) and s != in_narr), sentences[min(1, len(sentences) - 1)])

    steps = [
        {
            "badge": "INPUT",
            "title": in_title,
            "action": verb if len(verb) <= 12 else "feeds",
            "desc": _short(in_clean, 40) or "Original input",
            "icon": "document",
            "narration": in_narr,
        },
        {
            "badge": "PROCESS",
            "title": mech_title,
            "action": "outputs",
            "desc": "One-way mapping" if "one-way" in joined.lower() else "Core transformation",
            "icon": "gear",
            "narration": out_narr if out_narr != in_narr else sentences[min(1, len(sentences) - 1)],
        },
        {
            "badge": "OUTPUT",
            "title": out_title,
            "action": "used in",
            "desc": _short(out_clean, 40) or "Fixed output code",
            "icon": "shield",
            "narration": out_narr,
        },
    ]

    # Add 4th node for practical applications if mentioned ("used in A, B, and C" / "hash tables")
    um = _USED_IN_RE.search(joined)
    if um:
        uses_txt = re.sub(r"\band\b", ",", um.group(1), flags=re.I)
        uses = [_clean(u) for u in uses_txt.split(",") if len(_clean(u).split()) >= 1][:3]
        if uses:
            steps.append(
                {
                    "badge": "USE CASES",
                    "title": _short(_smart_label(uses[0], max_words=3, fallback="Applications"), 22),
                    "action": "done",
                    "desc": _short(", ".join(uses), 42),
                    "icon": "server",
                    "narration": next((s for s in sentences if _USED_IN_RE.search(s)), sentences[-1]),
                }
            )
    return steps


def _extract_workflow_steps(raw_text: str, sentences: list[str], domain: str, topic: str = "") -> list[dict[str, str]]:
    steps: list[dict[str, str]] = []

    # 1. Explicit arrow chain e.g. "Client -> Auth Server -> API"
    for line in raw_text.splitlines():
        if "->" in line or "→" in line:
            chunks = [_clean(c) for c in re.split(r"->|→", line) if _clean(c)]
            if len(chunks) >= 2:
                for idx, chunk in enumerate(chunks[:5]):
                    lbl = _short(chunk, 24)
                    steps.append(
                        {
                            "badge": f"STEP 0{idx + 1}",
                            "title": lbl,
                            "action": "flows to" if idx < len(chunks) - 1 else "complete",
                            "desc": lbl,
                            "icon": pick_icon(chunk, domain),
                            "narration": chunk,
                        }
                    )
                return steps

    # 2. Explicit sequential / causal steps (First, Next, Then, redirects, swaps, passes)
    candidate_idxs: list[int] = []
    for idx, sent in enumerate(sentences):
        if _CONTRAST_RE.search(sent) and not _SEQUENCE_LEAD_RE.match(sent):
            continue
        if _SEQUENCE_LEAD_RE.match(sent) or _CAUSAL_SPLIT_RE.search(sent):
            candidate_idxs.append(idx)

    # 3. For conceptual/descriptive explanations ("transforms X into Y", "maps A to B"),
    # prefer building a real Input -> Mechanism -> Output -> Application diagram!
    if len(candidate_idxs) < 2:
        transform_steps = _extract_transformation_flow(sentences, topic or "Core", domain)
        if len(transform_steps) >= 3:
            return transform_steps

    # 4. Chronological fallback if no explicit cues matched
    if len(candidate_idxs) < 2 and len(sentences) >= 3:
        candidate_idxs = [i for i, s in enumerate(sentences) if not _CONTRAST_RE.search(s)][:4]

    seen_icons: list[str] = []
    for step_num, idx in enumerate(candidate_idxs[:4], start=1):
        sent = sentences[idx]
        stripped = _SEQUENCE_LEAD_RE.sub("", sent).strip()
        verb_match = _CAUSAL_SPLIT_RE.search(stripped)
        action = "next"
        title = _smart_label(stripped, max_words=3, fallback=f"Stage {step_num}")
        if verb_match:
            action_raw = _clean(verb_match.group(1)).lower()
            action = _short(action_raw, 18)
            left_part = stripped[: verb_match.start()].strip(" ,")
            right_part = stripped[verb_match.end() :].strip(" ,.")
            if len(left_part.split()) >= 2:
                title = _smart_label(left_part, max_words=3, fallback=title)
            elif len(right_part.split()) >= 2:
                title = _smart_label(right_part, max_words=3, fallback=title)
        icon = pick_icon(sent, domain)
        if icon in seen_icons:
            icon_rules_map = dict(_ICON_RULES)
            for alt in ("user", "document", "server", "shield", "bolt", "globe", "gear"):
                if alt != icon and alt not in seen_icons and any(k in sent.lower() for k in icon_rules_map.get(alt, ())):
                    icon = alt
                    break
        seen_icons.append(icon)
        steps.append(
            {
                "badge": f"0{step_num}",
                "title": _short(title, 24),
                "action": action,
                "desc": _short(stripped, 46),
                "icon": icon,
                "narration": sent,
            }
        )
    return steps


def _extract_timeline_items(sentences: list[str], domain: str) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    for idx, sent in enumerate(sentences):
        ym = _YEAR_RE.search(sent)
        seq_m = re.match(
            r"^(First|Second|Third|Then|Next|Finally|Phase\s*\d+|Stage\s*\d+|Step\s*\d+|"
            r"After\s+(?:that|the\s+[^,]+)|Once\s+[^,]+|"
            r"In\s+\d+\s+to\s+\d+\s+\w+|Over\s+[^,]+)",
            sent,
            re.I,
        )
        marker = None
        if ym:
            marker = ym.group(1)
        elif seq_m:
            marker = _short(seq_m.group(1), 16).upper()
        if marker:
            body = _SEQUENCE_LEAD_RE.sub("", sent)
            if ym:
                body = re.sub(r"^(?:In|Around|Since|By)\s+" + re.escape(ym.group(1)) + r"[,]?\s*", "", body, flags=re.I)
            items.append(
                {
                    "badge": marker,
                    "title": _short(_smart_label(body, max_words=3, fallback=f"Milestone {len(items)+1}"), 26),
                    "desc": _short(body, 48),
                    "icon": pick_icon(sent, domain),
                    "narration": sent,
                }
            )
        if len(items) >= 4:
            break
    return items


def _extract_compare_items(sentences: list[str]) -> tuple[str, str, str, list[dict[str, str]]]:
    left_hdr = "Challenge / Action"
    right_hdr = "Impact / Trade-off"
    headline = "Two Perspectives"
    pairs: list[dict[str, str]] = []

    for i, sent in enumerate(sentences):
        low = sent.lower()
        if "supporters" in low or "proponents" in low or "critics" in low:
            left_hdr = "Supporters Argue"
            right_hdr = "Critics Warn"
            headline = "Both Sides of the Debate"
        elif "unlike" in low or "instead of" in low or "legacy" in low or "old " in low:
            left_hdr = "Old Limitation"
            right_hdr = "New Mechanism"
            headline = "How the Approach Changes"

        if _CONTRAST_RE.search(sent):
            parts = re.split(r",\s*(?:whereas|while|but|however)\s+|\s+vs\.?\s+", sent, maxsplit=1, flags=re.I)
            if len(parts) == 2 and len(parts[0].split()) >= 2 and len(parts[1].split()) >= 2:
                left_c = _clean(_ATTRIBUTION_RE.sub("", parts[0]))
                right_c = _clean(_ATTRIBUTION_RE.sub("", parts[1]))
                left_c = left_c[:1].upper() + left_c[1:] if left_c else parts[0]
                right_c = right_c[:1].upper() + right_c[1:] if right_c else parts[1]
                pairs.append({"before": _short(left_c, 58), "after": _short(right_c, 58), "narration": sent})
            elif i > 0:
                prev_clause = sentences[i - 1]
                cur_clause = _clean(_ATTRIBUTION_RE.sub("", _CONTRAST_RE.sub("", sent).strip(" ,.")))
                pairs.append({"before": _short(prev_clause, 58), "after": _short(cur_clause, 58), "narration": f"{prev_clause} {sent}"})
        if len(pairs) >= 3:
            break

    return headline, left_hdr, right_hdr, pairs


def _extract_stats(sentences: list[str], domain: str) -> list[dict[str, Any]]:
    stats: list[dict[str, Any]] = []
    seen_vals: set[str] = set()
    noise_stat_words = _STOPWORDS | _DANGLING_TAIL | {"reduces", "increases", "above", "below", "over", "around", "toward", "nearly", "almost", "than"}
    for sent in sentences:
        for m in _STAT_RE.finditer(sent):
            val = _clean(m.group(0))
            if val in seen_vals or re.fullmatch(r"(19|20)\d{2}", val):
                continue
            seen_vals.add(val)
            raw_left = sent[max(0, m.start() - 56) : m.start()]
            if m.start() > 56 and " " in raw_left:
                raw_left = raw_left.split(" ", 1)[1]
            left_words = [w for w in re.findall(r"[A-Za-z0-9\-]+", raw_left) if w.lower() not in noise_stat_words]
            raw_right = sent[m.end() : m.end() + 48]
            right_words = [w for w in re.findall(r"[A-Za-z0-9\-]+", raw_right) if w.lower() not in noise_stat_words]
            chosen = left_words[-2:] if left_words else right_words[:2]
            label_src = " ".join(chosen) if chosen else "Key Metric"
            label = _short(label_src[:1].upper() + label_src[1:], 26)
            # Numeric magnitude for animated bar height
            num_m = re.search(r"(\d+(?:\.\d+)?)", val)
            num_val = float(num_m.group(1)) if num_m else 50.0
            if "%" in val:
                pct = min(100.0, max(12.0, num_val))
            else:
                pct = min(96.0, max(25.0, 28.0 + math.log1p(num_val) * 16.0))
            stats.append(
                {
                    "label": label,
                    "after": val,
                    "pct": round(pct, 1),
                    "desc": _short(sent, 58),
                    "icon": pick_icon(sent, domain),
                    "narration": sent,
                }
            )
            if len(stats) >= 4:
                return stats
    return stats


def _extract_topic_title(explicit_title: str | None, sentences: list[str]) -> str:
    if explicit_title:
        return _short(explicit_title, 44)
    if not sentences:
        return "Topic Breakdown"
    s0 = sentences[0]
    m_how = re.match(r"^(How\s+[^,.!?]{4,38}|Why\s+[^,.!?]{4,38})", s0, re.I)
    if m_how:
        return _short(m_how.group(1), 44)
    m_def = _SUBJECT_DEF_RE.match(s0)
    if m_def and 1 <= len(m_def.group(1).split()) <= 4:
        return _short(m_def.group(1), 36)
    return _short(_smart_label(s0, max_words=4, fallback="Topic Explained"), 40)


def _extract_concept_pillars(sentences: list[str], ranked: list[tuple[int, float]], domain: str, limit: int = 4) -> list[dict[str, str]]:
    """Extract distinct applications, enumerated items & key properties for Concept Map / Cards."""
    pillars: list[dict[str, str]] = []
    seen_titles: set[str] = set()
    seen_descs: set[str] = set()

    def content_key(value: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()

    # 1. Harvest explicit lists ("used in password storage, indexing, and data integrity")
    for sent in sentences:
        um = re.search(r"\bused\s+(?:in|for)\s+([^.;]{4,85})", sent, re.I)
        if um:
            raw_list = re.sub(r"\band\b", ",", um.group(1), flags=re.I)
            for item in raw_list.split(","):
                c = _clean(item)
                if len(c.split()) >= 1 and len(c) >= 4:
                    t = _short(_smart_label(c, max_words=3, fallback=c), 24)
                    desc = f"Real-world use: {t.lower()}"
                    title_key = content_key(t)
                    desc_key = content_key(desc)
                    if title_key and title_key not in seen_titles and desc_key not in seen_descs:
                        seen_titles.add(title_key)
                        seen_descs.add(desc_key)
                        pillars.append(
                            {
                                "badge": f"0{len(pillars) + 1}",
                                "title": t,
                                "desc": desc,
                                "icon": pick_icon(c, domain),
                                "narration": sent,
                            }
                        )
                        if len(pillars) >= limit:
                            return pillars

    # 2. Fill remaining slots with TextRank sentences
    used_sents = {content_key(p["narration"]) for p in pillars}
    for idx, _ in ranked:
        s = sentences[idx]
        sentence_key = content_key(s)
        if not sentence_key or sentence_key in used_sents:
            continue
        body = _SEQUENCE_LEAD_RE.sub("", s)
        m_def = _SUBJECT_DEF_RE.match(body)
        clause = body[m_def.end() :].strip() if m_def else body
        clause = re.sub(r"^(?:is|are|refers\s+to|means|represents)\s+", "", clause, flags=re.I)
        clause = re.sub(r"^(?:the\s+|a\s+|an\s+)?(?:process|method|way|technique)\s+(?:of|to)\s+", "", clause, flags=re.I)
        t = _short(_smart_label(clause or body, max_words=3, fallback=f"Key Point {len(pillars) + 1}"), 24)
        desc = _short(body, 46)
        title_key = content_key(t)
        desc_key = content_key(desc)
        if title_key and title_key not in seen_titles and desc_key not in seen_descs:
            seen_titles.add(title_key)
            seen_descs.add(desc_key)
            pillars.append(
                {
                    "badge": f"0{len(pillars) + 1}",
                    "title": t,
                    "desc": desc,
                    "icon": pick_icon(s, domain),
                    "narration": s,
                }
            )
        used_sents.add(sentence_key)
        if len(pillars) >= limit:
            break
    return pillars


def _spoken_bridge(items: list[dict[str, Any]], max_items: int = 3, max_words: int = 32) -> str:
    lines: list[str] = []
    word_budget = 0
    for it in items[:max_items]:
        seg = _clean(it.get("narration") or it.get("desc") or it.get("title") or "")
        if not seg:
            continue
        seg_words = len(seg.split())
        if lines and word_budget + seg_words > max_words:
            break
        lines.append(seg)
        word_budget += seg_words
    return " ".join(lines)


def parse_explainer_text(
    text: str,
    domain_hint: str = "auto",
    length_preset: str = "standard",
) -> dict[str, Any]:
    """
    Zero-LLM deterministic parser for any explanatory text (tech systems,
    politics/law, economics, science, or general concepts).
    Returns structured workflow steps, timeline milestones, debates, stats,
    core concept pillars, and natural spoken narration segments.
    """
    raw = (text or "").strip()
    if len(raw.split()) < 6:
        raise ValueError("Please enter a short paragraph or workflow description (at least a few sentences).")

    explicit_title, sentences = _split_sentences(raw)
    if not sentences:
        sentences = [_clean(raw)]

    domain = classify_explainer_domain(raw, domain_hint=domain_hint)
    topic = _extract_topic_title(explicit_title, sentences)

    ranked = _rank_sentences_textrank(sentences)
    hook_sentence = sentences[0]
    takeaway_sentence = sentences[-1] if len(sentences) > 1 else sentences[0]

    workflow_steps = _extract_workflow_steps(raw, sentences, domain, topic=topic)
    timeline_items = _extract_timeline_items(sentences, domain)
    cmp_headline, cmp_left_hdr, cmp_right_hdr, compare_items = _extract_compare_items(sentences)
    stat_items = _extract_stats(sentences, domain)

    max_pillars = 3 if length_preset == "short" else 4
    pillars = _extract_concept_pillars(sentences, ranked, domain, limit=max_pillars)

    # Choose optimal explainer form deterministically from real textual structure
    explicit_year_count = sum(1 for item in timeline_items if re.fullmatch(r"(1[789]\d{2}|20\d{2})", item["badge"]))
    if explicit_year_count >= 2 or (len(timeline_items) >= 3 and domain == "politics_policy" and not compare_items):
        suggested_form = "explainer_timeline"
    elif len(compare_items) >= 2 or (len(compare_items) >= 1 and len(workflow_steps) < 3):
        suggested_form = "explainer_debate"
    elif len(workflow_steps) >= 3:
        suggested_form = "explainer_workflow"
    else:
        suggested_form = "explainer_concept"

    style_map = {
        "tech_systems": "blueprint_tech",
        "politics_policy": "vox_editorial",
        "economics_finance": "vox_editorial",
        "science_howto": "dark_saas",
        "general_topic": "paper_craft",
    }
    music_map = {
        "tech_systems": "ambient_pulse",
        "politics_policy": "cinematic_build",
        "economics_finance": "cinematic_build",
        "science_howto": "lo_fi_chill",
        "general_topic": "lo_fi_chill",
    }

    return {
        "topic": topic,
        "domain": domain,
        "hook": _short(hook_sentence, 58),
        "hook_narration": hook_sentence,
        "takeaway": _short(takeaway_sentence, 56),
        "takeaway_narration": takeaway_sentence,
        "suggested_form": suggested_form,
        "suggested_style": style_map.get(domain, "vox_editorial"),
        "suggested_music": music_map.get(domain, "ambient_pulse"),
        "workflow_steps": workflow_steps,
        "timeline_items": timeline_items,
        "compare_headline": cmp_headline,
        "compare_left": cmp_left_hdr,
        "compare_right": cmp_right_hdr,
        "compare_items": compare_items,
        "stat_items": stat_items,
        "pillars": pillars,
        "workflow_narration": _spoken_bridge(workflow_steps, 4),
        "timeline_narration": _spoken_bridge(timeline_items, 4),
        "debate_narration": _spoken_bridge(compare_items, 3),
        "stat_narration": _spoken_bridge(stat_items, 3),
        "pillars_narration": _spoken_bridge(pillars, 3),
    }
