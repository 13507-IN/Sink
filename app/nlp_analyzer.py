from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

import numpy as np


STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by", "can", "could",
    "do", "does", "did", "for", "from", "get", "gets", "got", "had", "has", "have", "he",
    "her", "here", "hers", "him", "his", "how", "i", "if", "in", "into", "is", "it", "its",
    "just", "let", "like", "make", "makes", "may", "me", "more", "most", "much", "my", "no",
    "not", "now", "of", "on", "one", "only", "or", "other", "our", "out", "over", "own",
    "page", "re", "s", "same", "see", "she", "should", "site", "so", "some", "such", "t",
    "take", "than", "that", "the", "their", "them", "then", "there", "these", "they", "this",
    "those", "through", "to", "too", "up", "us", "use", "used", "using", "very", "want",
    "was", "way", "we", "well", "were", "what", "when", "where", "which", "while", "who",
    "why", "will", "with", "work", "works", "would", "you", "your", "all", "also", "about",
    "after", "again", "any", "because", "before", "both", "even", "every", "first", "free",
    "go", "great", "help", "helps", "home", "click", "sign", "login", "log", "menu", "cookie",
    "cookies", "privacy", "terms", "policy", "rights", "reserved", "copyright", "learn",
    "read", "view", "back", "next", "new", "best", "easy", "easily", "need", "needs",
    "know", "give", "gives", "without", "within", "always", "never", "really", "actually",
    "really", "thing", "things", "something", "everything", "anything", "nothing", "still",
    "many", "much", "few", "each", "between", "under", "above", "below", "off", "down",
})

ACTION_VERBS = frozenset({
    "automate", "build", "ship", "launch", "deploy", "track", "monitor", "analyze", "scale",
    "connect", "sync", "integrate", "collaborate", "verify", "secure", "protect", "optimize",
    "accelerate", "streamline", "discover", "explore", "manage", "organize", "create",
    "design", "generate", "convert", "transform", "publish", "share", "save", "reduce",
    "eliminate", "boost", "grow", "compare", "schedule", "debug", "test", "measure",
    "visualize", "summarize", "explain", "learn", "practice", "search", "index", "encrypt",
})

CATEGORY_LEXICON: dict[str, dict[str, float]] = {
    "dev_tool": {
        "api": 2.4, "sdk": 2.6, "cli": 2.6, "developer": 2.0, "developers": 2.0, "code": 1.8,
        "github": 2.5, "open source": 2.4, "deploy": 2.0, "deployment": 2.0, "sql": 2.4,
        "database": 1.9, "endpoint": 2.2, "terminal": 2.1, "typescript": 2.2, "python": 1.9,
        "javascript": 1.9, "webhook": 2.4, "docker": 2.4, "kubernetes": 2.4, "rest": 1.5,
        "graphql": 2.3, "runtime": 2.1, "backend": 1.8, "latency": 1.8, "debug": 2.0,
        "repository": 1.9, "framework": 1.7, "pipeline": 1.7, "ci/cd": 2.5,
    },
    "ai_tool": {
        "ai": 2.2, "llm": 2.6, "model": 1.8, "models": 1.8, "agent": 2.2, "agents": 2.2,
        "prompt": 2.1, "automation": 1.9, "copilot": 2.4, "neural": 2.2, "machine learning": 2.6,
        "nlp": 2.5, "embeddings": 2.5, "vector": 2.0, "inference": 2.3, "rag": 2.4,
        "voiceover": 2.0, "summarize": 1.8, "assistant": 1.7, "generative": 2.3,
    },
    "community": {
        "campus": 2.8, "student": 2.5, "students": 2.5, "college": 2.6, "university": 2.5,
        "community": 2.2, "club": 2.2, "clubs": 2.2, "social": 1.6, "alumni": 2.6,
        "peer": 2.2, "peers": 2.2, "meetup": 2.3, "events": 1.8, "network": 1.7,
        "forum": 2.2, "group": 1.4, "members": 1.8, "verified": 1.4,
    },
    "edtech": {
        "course": 2.4, "courses": 2.4, "exam": 2.6, "exams": 2.6, "pyq": 3.0, "gate": 1.8,
        "study": 2.2, "quiz": 2.3, "tutor": 2.4, "curriculum": 2.5, "syllabus": 2.6,
        "practice": 1.9, "lesson": 2.2, "lessons": 2.2, "certificate": 2.2, "learning": 1.9,
        "flashcard": 2.5, "homework": 2.4, "prep": 2.2, "test series": 2.6,
    },
    "analytics": {
        "analytics": 2.6, "metric": 2.1, "metrics": 2.1, "dashboard": 2.0, "funnel": 2.5,
        "telemetry": 2.4, "tracking": 1.9, "conversion": 2.2, "retention": 2.2, "cohort": 2.4,
        "report": 1.8, "reports": 1.8, "insights": 1.8, "kpi": 2.4, "observability": 2.5,
        "realtime": 1.9, "real-time": 1.9, "chart": 1.7, "revenue": 1.6,
    },
    "fintech": {
        "payment": 2.4, "payments": 2.4, "billing": 2.3, "invoice": 2.5, "invoices": 2.5,
        "bank": 2.0, "banking": 2.2, "fintech": 2.8, "treasury": 2.5, "payroll": 2.5,
        "accounting": 2.4, "checkout": 1.8, "crypto": 2.2, "wallet": 2.0, "tax": 2.0,
        "interest rate": 2.6, "inflation": 2.6, "finance": 2.1, "budget": 1.8,
    },
    "commerce": {
        "shop": 2.4, "store": 2.2, "cart": 2.5, "checkout": 2.2, "shipping": 2.4,
        "order": 1.7, "orders": 1.8, "merchandise": 2.4, "fashion": 2.4, "apparel": 2.5,
        "discount": 2.0, "sale": 1.8, "marketplace": 2.4, "buy": 1.7, "inventory": 2.2,
        "product catalog": 2.5, "delivery": 1.9,
    },
    "design_craft": {
        "design": 2.0, "studio": 1.8, "canvas": 2.2, "figma": 2.6, "prototype": 2.4,
        "video": 2.0, "animation": 2.3, "motion": 2.1, "illustration": 2.4, "sketch": 2.2,
        "photo": 1.9, "editor": 1.8, "creative": 2.0, "typography": 2.4, "brand kit": 2.3,
        "render": 2.0, "template": 1.6, "templates": 1.6, "collage": 2.2,
    },
    "politics_policy": {
        "parliament": 2.8, "congress": 2.8, "senate": 2.7, "bill": 2.2, "law": 2.2,
        "policy": 2.4, "government": 2.4, "minister": 2.5, "election": 2.6, "vote": 2.2,
        "amendment": 2.6, "committee": 2.2, "regulation": 2.2, "constitution": 2.6,
        "legislation": 2.7, "president": 2.1, "taxpayer": 2.2, "oversight": 2.1,
    },
    "science_howto": {
        "experiment": 2.4, "molecule": 2.6, "energy": 1.9, "physics": 2.5, "chemistry": 2.5,
        "biology": 2.5, "climate": 2.2, "algorithm": 2.3, "theorem": 2.5, "quantum": 2.6,
        "reaction": 2.2, "cell": 2.1, "protein": 2.5, "orbit": 2.0, "signal": 1.8,
        "voltage": 2.4, "circuit": 2.4, "hashing": 2.6, "encryption": 2.5,
    },
    "portfolio": {
        "portfolio": 2.8, "case study": 2.5, "case studies": 2.5, "selected work": 2.6,
        "agency": 2.4, "founder": 1.9, "hire me": 2.8, "projects": 1.6, "clients": 1.8,
        "freelance": 2.6, "resume": 2.5,
    },
    "saas": {
        "workspace": 1.9, "workflow": 1.9, "workflows": 1.9, "team": 1.5, "teams": 1.5,
        "platform": 1.5, "inbox": 2.1, "tickets": 2.2, "crm": 2.5, "saas": 2.6,
        "onboarding": 2.1, "enterprise": 1.7, "collaboration": 1.9, "productivity": 2.0,
        "schedule": 1.7, "calendar": 1.7, "project management": 2.5, "support": 1.5,
    },
}

AUDIENCE_BY_CATEGORY: dict[str, str] = {
    "dev_tool": "software engineers & technical teams",
    "ai_tool": "builders, founders & automation teams",
    "community": "students, clubs & community members",
    "edtech": "learners & exam aspirants",
    "analytics": "product managers & growth teams",
    "fintech": "finance leads & startup operators",
    "commerce": "online shoppers & brand buyers",
    "design_craft": "designers, creators & marketers",
    "politics_policy": "curious citizens & policy readers",
    "science_howto": "students & curious tech learners",
    "portfolio": "clients, recruiters & collaborators",
    "saas": "modern product & operations teams",
}

TONE_BY_CATEGORY: dict[str, str] = {
    "dev_tool": "sharp, technical & no-fluff",
    "ai_tool": "bold, futuristic & crisp",
    "community": "energetic, relatable & social",
    "edtech": "clear, motivating & punchy",
    "analytics": "data-first, crisp & confident",
    "fintech": "trustworthy, calm & sharp",
    "commerce": "vibrant, visual & desire-driven",
    "design_craft": "tactile, creative & playful",
    "politics_policy": "editorial, balanced & insightful",
    "science_howto": "clear, visual & curiosity-sparking",
    "portfolio": "confident, minimal & visual",
    "saas": "clean, fast-paced & outcome-focused",
}

_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9+#\-./]{1,28}")
_SENT_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")
_STAT_RE = re.compile(
    r"(?P<val>(?:[$€£₹]\s?\d[\d,.]*(?:\s?[kKmMbB])?(?:/mo|/yr|/month|/year)?|"
    r"\d[\d,.]*\s?%|"
    r"\d+(?:\.\d+)?\s?[xX]\b|"
    r"\d[\d,.]*\s?\+|"
    r"\d+(?:\.\d+)?\s?/\s?(?:5|10|100)\b|"
    r"\b\d+(?:\.\d+)?\s?(?:ms|sec|secs|seconds|min|mins|minutes|hours|hrs|days|users|teams|customers|downloads|stars|questions|years)\b))",
    re.I,
)
_COMPARE_MARKERS = ("instead of", "unlike", "compared to", "whereas", "while ", "without ", "versus", " vs ")


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def _tokenize(text: str) -> list[str]:
    out: list[str] = []
    for raw in _TOKEN_RE.findall(text or ""):
        low = raw.lower().strip(".-/")
        if len(low) < 2 or low in STOPWORDS or low.isdigit():
            continue
        out.append(low)
    return out


def split_sentences(text: str) -> list[str]:
    parts = _SENT_SPLIT_RE.split((text or "").strip())
    out: list[str] = []
    seen: set[str] = set()
    for p in parts:
        c = _clean(p)
        if len(c.split()) < 4 or len(c) > 280:
            continue
        key = c.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
    return out


def extract_keywords_and_phrases(
    title: str,
    full_text: str,
    top_k: int = 12,
) -> tuple[list[dict[str, Any]], list[str]]:
    """
    Lightweight YAKE-inspired keyword & bigram/trigram phrase extractor in pure Python.
    Weights frequency, early position bias, title boost, and proper-noun casing.
    """
    combined = f"{title}. {full_text}".strip()
    tokens = _tokenize(combined)
    if not tokens:
        return [], []

    title_tokens = set(_tokenize(title))
    counts = Counter(tokens)
    first_pos: dict[str, int] = {}
    for idx, tok in enumerate(tokens):
        if tok not in first_pos:
            first_pos[tok] = idx

    # Detect capitalized entity occurrences inside body text
    cap_counts: Counter[str] = Counter()
    for m in re.finditer(r"\b([A-Z][a-zA-Z0-9+]{2,})\b", full_text or ""):
        w = m.group(1).lower()
        if w not in STOPWORDS:
            cap_counts[w] += 1

    n_tok = max(1, len(tokens))
    scored: list[dict[str, Any]] = []
    for word, cnt in counts.items():
        if len(word) < 3 and word not in ("ai", "ml", "ui", "ux", "id", "os"):
            continue
        tf_score = math.log1p(cnt) * 1.4
        pos_bias = 1.0 + max(0.0, (1.0 - first_pos.get(word, n_tok) / float(n_tok))) * 0.85
        title_boost = 1.55 if word in title_tokens else 1.0
        cap_boost = 1.0 + min(0.6, cap_counts.get(word, 0) * 0.14)
        verb_boost = 1.12 if word in ACTION_VERBS else 1.0
        score = round(tf_score * pos_bias * title_boost * cap_boost * verb_boost, 3)
        scored.append({"term": word, "score": score, "count": cnt})

    scored.sort(key=lambda x: x["score"], reverse=True)
    top_keywords = scored[:top_k]

    # Bigram & trigram keyphrase extraction from raw text preserving word adjacency
    phrase_counts: Counter[str] = Counter()
    words_raw = re.findall(r"[A-Za-z0-9+#\-']+", combined)
    norm_words = [w.lower().strip("'-") for w in words_raw]
    for size in (2, 3):
        for i in range(len(norm_words) - size + 1):
            chunk = norm_words[i : i + size]
            if chunk[0] in STOPWORDS or chunk[-1] in STOPWORDS:
                continue
            if any(len(w) < 2 or w.isdigit() for w in chunk):
                continue
            if sum(1 for w in chunk if w in STOPWORDS) > (1 if size == 3 else 0):
                continue
            phrase = " ".join(chunk)
            phrase_counts[phrase] += 1

    # Prefer phrases containing high-scoring keywords or appearing multiple times
    kw_map = {k["term"]: k["score"] for k in top_keywords[:20]}
    phrase_scored: list[tuple[float, str]] = []
    for ph, cnt in phrase_counts.items():
        if cnt < 2 and not any(w in title_tokens for w in ph.split()):
            continue
        kw_sum = sum(kw_map.get(w, 0.25) for w in ph.split())
        p_score = (kw_sum * 0.65) + math.log1p(cnt) * 2.1
        phrase_scored.append((p_score, ph))
    phrase_scored.sort(key=lambda x: x[0], reverse=True)

    keyphrases: list[str] = []
    seen_ph: set[str] = set()
    for _, ph in phrase_scored:
        if any(ph in ex or ex in ph for ex in seen_ph):
            continue
        seen_ph.add(ph)
        keyphrases.append(ph)
        if len(keyphrases) >= 8:
            break

    return top_keywords, keyphrases


def score_sentences_textrank(
    text: str,
    keywords: list[dict[str, Any]],
    top_k: int = 6,
) -> list[dict[str, Any]]:
    """
    Lightweight TF-IDF / TextRank-style sentence ranker using NumPy similarity matrix.
    Surfaces the highest-signal informative sentences (facts, workflows, outcomes).
    """
    sents = split_sentences(text)
    if not sents:
        return []
    if len(sents) == 1:
        return [{"text": sents[0], "score": 1.0, "has_stat": bool(_STAT_RE.search(sents[0]))}]

    sents = sents[:48]
    kw_weights = {k["term"]: float(k["score"]) for k in keywords[:18]}

    # Build sparse-to-dense TF vector over vocabulary
    sent_toks = [_tokenize(s) for s in sents]
    df: Counter[str] = Counter()
    for toks in sent_toks:
        for t in set(toks):
            df[t] += 1
    vocab = [w for w, c in df.items() if c >= 1 and (c < len(sents) or len(sents) <= 3)]
    v_idx = {w: i for i, w in enumerate(vocab)}
    n_s = len(sents)
    n_v = max(1, len(vocab))

    mat = np.zeros((n_s, n_v), dtype=np.float32)
    for i, toks in enumerate(sent_toks):
        if not toks:
            continue
        tc = Counter(toks)
        for w, c in tc.items():
            j = v_idx.get(w)
            if j is None:
                continue
            idf = math.log((n_s + 1.0) / (df[w] + 1.0)) + 1.0
            mat[i, j] = (1.0 + math.log(c)) * idf

    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    norm_mat = mat / norms
    sim = norm_mat @ norm_mat.T
    np.fill_diagonal(sim, 0.0)

    # Power-iteration centrality (fast 10 steps)
    ranks = np.ones(n_s, dtype=np.float32) / float(n_s)
    row_sums = sim.sum(axis=1, keepdims=True)
    row_sums[row_sums == 0] = 1.0
    trans = sim / row_sums
    for _ in range(10):
        ranks = 0.15 / n_s + 0.85 * (trans.T @ ranks)

    results: list[dict[str, Any]] = []
    for i, s in enumerate(sents):
        toks = sent_toks[i]
        kw_hit = sum(kw_weights.get(t, 0.0) for t in set(toks))
        stat_bonus = 1.35 if _STAT_RE.search(s) else 1.0
        verb_bonus = 1.15 if any(t in ACTION_VERBS for t in toks) else 1.0
        len_ok = 1.0 if 7 <= len(s.split()) <= 26 else 0.72
        score = float((ranks[i] * 8.0 + kw_hit * 0.22) * stat_bonus * verb_bonus * len_ok)
        results.append({"text": s, "score": round(score, 3), "has_stat": bool(_STAT_RE.search(s)), "pos": i})

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_k]


def extract_stats(text: str, max_items: int = 5) -> list[dict[str, Any]]:
    """Extract grounded numeric metrics, prices, speeds, percentages, or scale stats from source text."""
    found: list[dict[str, Any]] = []
    seen_vals: set[str] = set()
    for sent in split_sentences(text):
        for m in _STAT_RE.finditer(sent):
            val = _clean(m.group("val"))
            vkey = val.lower().replace(" ", "")
            # Ignore plain years or lone small counters that aren't stats
            if vkey in seen_vals or re.fullmatch(r"(19|20)\d{2}", val):
                continue
            start_i = max(0, m.start() - 34)
            end_i = min(len(sent), m.end() + 34)
            ctx = _clean(sent[start_i:end_i])
            # Derive concise label from nearby non-stopword tokens
            before_words = [w for w in _tokenize(sent[max(0, m.start() - 38) : m.start()]) if not w.isdigit()]
            after_words = [w for w in _tokenize(sent[m.end() : min(len(sent), m.end() + 30)]) if not w.isdigit()]
            lbl_words = (before_words[-2:] or after_words[:2] or ["metric"])
            label = " ".join(lbl_words).title()[:26]

            # Percentage bar hint
            pct = 72.0
            num_m = re.search(r"\d+(?:\.\d+)?", val)
            if "%" in val and num_m:
                pct = max(12.0, min(100.0, float(num_m.group(0))))
            elif "/" in val and num_m:
                parts = val.split("/")
                try:
                    pct = max(15.0, min(100.0, (float(parts[0]) / max(1.0, float(parts[1]))) * 100.0))
                except Exception:
                    pct = 75.0
            elif "x" in val.lower() and num_m:
                pct = max(25.0, min(100.0, float(num_m.group(0)) * 22.0))

            seen_vals.add(vkey)
            found.append({
                "label": label,
                "value": val,
                "after": val,
                "pct": round(pct, 1),
                "context": ctx[:120],
            })
            if len(found) >= max_items:
                return found
    return found


def extract_comparisons(text: str, max_items: int = 3) -> list[dict[str, str]]:
    """Extract genuine contrast pairs (before/after, pros/cons, vs) grounded in source text."""
    pairs: list[dict[str, str]] = []
    for sent in split_sentences(text):
        low = sent.lower()
        for mk in _COMPARE_MARKERS:
            if mk not in low:
                continue
            idx = low.find(mk)
            left = _clean(sent[:idx].strip(" ,;:-"))
            right = _clean(sent[idx + len(mk) :].strip(" ,;:-."))
            if len(left.split()) >= 2 and len(right.split()) >= 2:
                if mk.strip() in ("instead of", "unlike", "without", "compared to"):
                    before_t, after_t = right[:56], left[:56]
                else:
                    before_t, after_t = left[:56], right[:56]
                pairs.append({"before": before_t, "after": after_t})
                break
        if len(pairs) >= max_items:
            break
    return pairs


def extract_action_verbs(text: str, max_items: int = 8) -> list[str]:
    counts: Counter[str] = Counter()
    for tok in _tokenize(text):
        if tok in ACTION_VERBS:
            counts[tok] += 1
    return [w for w, _ in counts.most_common(max_items)]


def classify_content_profile(
    title: str,
    tagline: str,
    full_text: str,
    sections: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Multi-signal weighted lexicon classifier across website & topic archetypes."""
    title_blob = f"{title} {tagline}".lower()
    body_blob = (full_text or "").lower()
    scores: dict[str, float] = {}

    for cat, lexicon in CATEGORY_LEXICON.items():
        sc = 0.0
        for phrase, weight in lexicon.items():
            # Word-boundary safe match for short words
            if len(phrase) <= 3:
                pat = re.compile(rf"\b{re.escape(phrase)}\b")
                t_hits = len(pat.findall(title_blob))
                b_hits = min(4, len(pat.findall(body_blob)))
            else:
                t_hits = title_blob.count(phrase)
                b_hits = min(4, body_blob.count(phrase))
            sc += t_hits * weight * 2.4 + b_hits * weight * 0.85
        scores[cat] = round(sc, 3)

    if sections:
        sec_types = {str(s.get("type") or "") for s in sections}
        if "code" in sec_types:
            scores["dev_tool"] = scores.get("dev_tool", 0.0) + 3.2
        if "pricing" in sec_types:
            scores["saas"] = scores.get("saas", 0.0) + 1.1

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    top_cat, top_score = ranked[0] if ranked else ("saas", 0.0)
    if top_score < 1.2:
        top_cat = "saas"
    total = sum(v for _, v in ranked if v > 0) or 1.0
    confidence = round(min(0.98, max(0.25, top_score / total)), 2)
    secondary = [cat for cat, val in ranked[1:4] if val >= max(1.6, top_score * 0.35)]

    return {
        "primary_category": top_cat,
        "secondary_tags": secondary,
        "confidence": confidence,
        "audience_hint": AUDIENCE_BY_CATEGORY.get(top_cat, "modern teams & curious viewers"),
        "tone": TONE_BY_CATEGORY.get(top_cat, "clear, energetic & crisp"),
        "raw_scores": dict(ranked[:5]),
    }


def analyze_content_dossier(
    title: str,
    tagline: str,
    full_text: str,
    sections: list[dict[str, Any]] | None = None,
    stats_hint: list[dict[str, Any]] | None = None,
    quotes_hint: list[str] | None = None,
    code_hint: list[str] | None = None,
    image_catalog: list[dict[str, Any]] | None = None,
    features: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """
    Build a complete NLP Evidence Dossier from scraped website data or raw topic text.
    Zero LLM, zero external downloads, deterministic & fast (<20ms).
    """
    clean_title = _clean(title)
    clean_tag = _clean(tagline)
    clean_body = _clean(full_text)

    keywords, keyphrases = extract_keywords_and_phrases(f"{clean_title} {clean_tag}", clean_body, top_k=14)
    key_sentences = score_sentences_textrank(f"{clean_tag}. {clean_body}", keywords, top_k=7)
    stats = list(stats_hint or [])
    for st in extract_stats(f"{clean_tag}. {clean_body}", max_items=6):
        if all(st["value"].lower() != ex.get("value", "").lower() for ex in stats):
            stats.append(st)
    stats = stats[:6]

    comparisons = extract_comparisons(f"{clean_tag}. {clean_body}", max_items=3)
    action_verbs = extract_action_verbs(f"{clean_title} {clean_tag} {clean_body}", max_items=8)
    profile = classify_content_profile(clean_title, clean_tag, clean_body, sections=sections)

    section_summary: list[dict[str, Any]] = []
    for sec in (sections or [])[:10]:
        sec_txt = _clean(sec.get("text") or "")
        if not sec_txt and not sec.get("heading"):
            continue
        section_summary.append({
            "type": sec.get("type") or "general",
            "heading": _clean(sec.get("heading") or "")[:72],
            "bullets": [_clean(b)[:90] for b in (sec.get("bullets") or [])[:5]],
            "snippet": sec_txt[:220],
        })

    return {
        "title": clean_title,
        "tagline": clean_tag,
        "word_count": len(clean_body.split()),
        "profile": profile,
        "keywords": keywords,
        "keyphrases": keyphrases,
        "action_verbs": action_verbs,
        "key_sentences": key_sentences,
        "stats": stats,
        "comparisons": comparisons,
        "quotes": [_clean(q)[:160] for q in (quotes_hint or [])[:3]],
        "code_snippets": [str(c)[:260] for c in (code_hint or [])[:2]],
        "sections": section_summary,
        "features": list(features or [])[:6],
        "image_catalog": list(image_catalog or [])[:8],
    }
