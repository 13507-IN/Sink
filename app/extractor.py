from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from PIL import Image

from .nlp_analyzer import analyze_content_dossier, extract_stats
from .vision import classify_site_category, classify_video_form


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    )
}

HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
CTA_WORDS = ("get started", "try", "start", "launch", "download", "sign up", "book", "join")
HOOK_WORDS = ("stop", "tired", "without", "faster", "automate", "save", "minutes", "why", "built")
NOISE_HEADING_SUBS = (
    "cookie",
    "privacy",
    "terms",
    "faq",
    "pricing",
    "in action",
    "watch demo",
    "see how",
    "get started",
    "ready to",
    "newsletter",
    "subscribe",
    "contact us",
    "join now",
    "how it works",
)


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def _truncate(text: str, limit: int) -> str:
    text = _clean_text(text)
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0].strip()
    return (cut or text[: limit - 1]) + "..."


def _download_image(img_url: str, uploads_dir: Path) -> dict[str, Any] | None:
    try:
        resp = requests.get(img_url, headers=HEADERS, timeout=8, stream=True)
        resp.raise_for_status()
        ctype = resp.headers.get("content-type", "").lower()
        if "image/" not in ctype or "svg" in ctype:
            return None
        ext = ".png"
        if "jpeg" in ctype or "jpg" in ctype:
            ext = ".jpg"
        elif "webp" in ctype:
            ext = ".webp"
        file_id = f"scraped_{uuid.uuid4().hex[:10]}{ext}"
        target = uploads_dir / file_id
        total = 0
        with target.open("wb") as fh:
            for chunk in resp.iter_content(chunk_size=16384):
                total += len(chunk)
                if total > 8 * 1024 * 1024:
                    target.unlink(missing_ok=True)
                    return None
                fh.write(chunk)
        if total < 2500:
            target.unlink(missing_ok=True)
            return None
        try:
            with Image.open(target) as im:
                w, h = im.width, im.height
                if w < 220 or h < 120:
                    target.unlink(missing_ok=True)
                    return None
                return {
                    "file_id": file_id,
                    "width": w,
                    "height": h,
                    "aspect": round(w / float(max(1, h)), 2),
                }
        except Exception:
            target.unlink(missing_ok=True)
            return None
    except Exception:
        return None


def _classify_section_type(heading: str, text: str, cls_hint: str = "") -> str:
    blob = f"{cls_hint} {heading} {text[:240]}".lower()
    if any(k in blob for k in ("pricing", "plan", "/mo", "/yr", "starter", "pro ", "enterprise")):
        return "pricing"
    if any(k in blob for k in ("testimonial", "what our", "customers say", "reviews", "loved by", "trusted by")):
        return "testimonial"
    if any(k in blob for k in ("how it works", "step 1", "workflow", "getting started", "3 steps", "4 steps")):
        return "how_it_works"
    if any(k in blob for k in ("faq", "frequently asked", "questions")):
        return "faq"
    if any(k in blob for k in ("vs ", "compare", "comparison", "instead of", "before and after")):
        return "comparison"
    if any(k in blob for k in ("metric", "stats", "numbers", "uptime", "customers", "users")):
        return "stats"
    if any(k in blob for k in ("api", "sdk", "cli", "install", "npm ", "pip ", "curl ")):
        return "code"
    if any(k in blob for k in ("feature", "capabilities", "everything you", "why choose", "built for")):
        return "features"
    if any(k in blob for k in ("ready to", "get started", "try free", "start building")):
        return "cta"
    return "general"


def _extract_json_ld(soup: BeautifulSoup) -> dict[str, Any]:
    out: dict[str, Any] = {"descriptions": [], "faqs": [], "ratings": [], "prices": [], "names": []}
    for sc in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = sc.string or sc.get_text("", strip=True)
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except Exception:
            continue
        items = data if isinstance(data, list) else [data]
        for obj in items:
            if not isinstance(obj, dict):
                continue
            graph = obj.get("@graph")
            nodes = graph if isinstance(graph, list) else [obj]
            for node in nodes:
                if not isinstance(node, dict):
                    continue
                if node.get("name") and len(str(node["name"])) < 80:
                    out["names"].append(_clean_text(str(node["name"])))
                if node.get("description"):
                    out["descriptions"].append(_truncate(str(node["description"]), 240))
                ar = node.get("aggregateRating")
                if isinstance(ar, dict) and ar.get("ratingValue"):
                    cnt = ar.get("ratingCount") or ar.get("reviewCount") or ""
                    out["ratings"].append(f"{ar['ratingValue']}/5" + (f" ({cnt} reviews)" if cnt else ""))
                offers = node.get("offers")
                if isinstance(offers, dict) and offers.get("price") not in (None, ""):
                    cur = offers.get("priceCurrency", "$")
                    out["prices"].append(f"{cur}{offers['price']}")
                if node.get("@type") == "FAQPage" and isinstance(node.get("mainEntity"), list):
                    for q in node["mainEntity"][:5]:
                        if isinstance(q, dict) and q.get("name"):
                            ans = (q.get("acceptedAnswer") or {}).get("text", "") if isinstance(q.get("acceptedAnswer"), dict) else ""
                            out["faqs"].append(f"{_clean_text(str(q['name']))} {_clean_text(str(ans))[:140]}".strip())
    return out


def _infer_image_role(url_str: str, alt: str, w: int, h: int, is_og: bool) -> str:
    low = f"{url_str} {alt}".lower()
    if any(k in low for k in ("logo", "brandmark", "wordmark", "icon")) and max(w, h) <= 460:
        return "logo"
    if is_og or any(k in low for k in ("hero", "banner", "cover", "preview", "dashboard", "screenshot")):
        return "hero"
    if w >= 560 and (w / float(max(1, h))) >= 1.25:
        return "screenshot"
    if h > w * 1.45:
        return "tall_page"
    return "card"


def scrape_product_url(url: str, uploads_dir: Path) -> dict[str, Any]:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Please enter a valid http:// or https:// URL.")

    resp = requests.get(url.strip(), headers=HEADERS, timeout=12)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    # Strip non-content scripts/styles/noscript before reading full visible text
    json_ld = _extract_json_ld(soup)
    for bad in soup.find_all(["script", "style", "noscript", "svg", "iframe"]):
        bad.decompose()

    meta_map: dict[str, str] = {}
    for mt in soup.find_all("meta"):
        key = (mt.get("property") or mt.get("name") or "").strip().lower()
        val = _clean_text(mt.get("content") or "")
        if key and val and key not in meta_map:
            meta_map[key] = val

    title_tag = _clean_text(soup.title.string) if soup.title and soup.title.string else ""
    h1_tag = soup.find("h1")

    raw_name = (
        meta_map.get("og:site_name")
        or meta_map.get("application-name")
        or (json_ld["names"][0] if json_ld["names"] else "")
        or meta_map.get("og:title")
        or title_tag
        or (h1_tag.get_text(" ", strip=True) if h1_tag else "")
        or parsed.netloc
    )
    product_name = _clean_text(re.split(r"\s*[|\-—:]\s*", raw_name)[0])[:60] or parsed.netloc

    h1_text = _clean_text(h1_tag.get_text(" ", strip=True)) if h1_tag else ""
    desc_candidate = (
        meta_map.get("description")
        or meta_map.get("og:description")
        or meta_map.get("twitter:description")
        or (json_ld["descriptions"][0] if json_ld["descriptions"] else "")
        or h1_text
        or f"Meet {product_name}."
    )
    tagline = _truncate(desc_candidate, 170)

    # Full structured section collection (not just 4 short headings!)
    sections: list[dict[str, Any]] = []
    full_text_chunks: list[str] = []
    for key in ("og:title", "description", "keywords", "twitter:description"):
        if meta_map.get(key):
            full_text_chunks.append(meta_map[key])
    full_text_chunks.extend(json_ld["descriptions"][:3])
    full_text_chunks.extend(json_ld["faqs"][:4])
    if h1_text:
        full_text_chunks.append(h1_text)

    # Extract semantic containers or fallback to main/body blocks
    containers = soup.find_all(["section", "article"])
    if len(containers) < 2:
        main_el = soup.find("main") or soup.body
        containers = main_el.find_all("div", recursive=False) if main_el else []

    seen_sec_keys: set[str] = set()
    for blk in containers:
        if blk.find_parent(["nav", "footer"]):
            continue
        hd_el = blk.find(["h1", "h2", "h3"])
        heading = _clean_text(hd_el.get_text(" ", strip=True)) if hd_el else ""
        cls_hint = " ".join(blk.get("class") or []) + " " + str(blk.get("id") or "")
        paras = [
            _clean_text(p.get_text(" ", strip=True))
            for p in blk.find_all(["p", "blockquote"])
            if 4 <= len(_clean_text(p.get_text(" ", strip=True)).split()) <= 80
        ]
        bullets = [
            _clean_text(li.get_text(" ", strip=True))
            for li in blk.find_all("li")
            if 3 <= len(_clean_text(li.get_text(" ", strip=True)).split()) <= 30
        ]
        code_in_sec = [_clean_text(pr.get_text(" ", strip=True))[:120] for pr in blk.find_all("pre")][:1]
        sec_text = _clean_text(" ".join([heading] + paras[:5] + bullets[:6] + code_in_sec))
        if len(sec_text.split()) < 6:
            continue
        sig = sec_text[:80].lower()
        if sig in seen_sec_keys:
            continue
        seen_sec_keys.add(sig)
        sec_type = _classify_section_type(heading, sec_text, cls_hint)
        sections.append({
            "type": sec_type,
            "heading": _truncate(heading, 90),
            "text": sec_text[:900],
            "bullets": bullets[:6],
        })
        full_text_chunks.append(sec_text[:900])
        if len(sections) >= 14:
            break

    # Fallback: harvest all visible paragraphs if container markup is flat
    if len(" ".join(full_text_chunks).split()) < 60:
        for p in soup.find_all("p"):
            if p.find_parent(["nav", "footer"]):
                continue
            pt = _clean_text(p.get_text(" ", strip=True))
            if 5 <= len(pt.split()) <= 80:
                full_text_chunks.append(pt)
            if len(" ".join(full_text_chunks).split()) >= 900:
                break

    full_text = _clean_text(" ".join(full_text_chunks))[:6500]

    # Quotes / testimonials
    quotes: list[str] = []
    for bq in soup.find_all("blockquote"):
        qt = _clean_text(bq.get_text(" ", strip=True))
        if 6 <= len(qt.split()) <= 36:
            quotes.append(_truncate(qt, 160))
        if len(quotes) >= 3:
            break

    # Code snippets for DevTools
    code_snippets: list[str] = []
    for pre in soup.find_all("pre"):
        ct = pre.get_text("\n", strip=True)
        if 8 <= len(ct) <= 360:
            code_snippets.append(ct[:280])
        if len(code_snippets) >= 2:
            break

    # Hook detection
    problem_hook = ""
    for tag in soup.find_all(["h1", "h2", "h3"]):
        if tag.find_parent(["nav", "footer"]):
            continue
        txt = _clean_text(tag.get_text(" ", strip=True))
        words = txt.split()
        if 4 <= len(words) <= 14 and any(w in txt.lower() for w in HOOK_WORDS):
            problem_hook = _truncate(txt, 120)
            break
    if not problem_hook:
        problem_hook = _truncate(h1_text or f"Upgrade your workflow with {product_name}", 120)

    # Rich features (up to 6 distinct points with descriptions)
    features: list[dict[str, str]] = []
    seen_titles: set[str] = set()
    for heading in soup.find_all(["h2", "h3", "h4"]):
        if heading.find_parent(["nav", "header", "footer"]):
            continue
        title = _clean_text(heading.get_text(" ", strip=True))
        wc = len(title.split())
        if not (2 <= wc <= 9):
            continue
        low = title.lower()
        if low in seen_titles or any(noise in low for noise in NOISE_HEADING_SUBS):
            continue
        desc = ""
        sib = heading.find_next_sibling(["p", "div"])
        if sib:
            candidate = _clean_text(sib.get_text(" ", strip=True))
            if 5 <= len(candidate.split()) <= 38:
                desc = _truncate(candidate, 150)
        seen_titles.add(low)
        features.append({"title": _truncate(title, 65), "description": desc, "badge": f"{len(features)+1:02d}"})
        if len(features) >= 6:
            break

    if len(features) < 3:
        for li in soup.find_all("li"):
            if li.find_parent(["nav", "header", "footer"]):
                continue
            txt = _clean_text(li.get_text(" ", strip=True))
            wc = len(txt.split())
            if 3 <= wc <= 18 and txt.lower() not in seen_titles:
                seen_titles.add(txt.lower())
                features.append({"title": _truncate(txt, 65), "description": "", "badge": f"{len(features)+1:02d}"})
            if len(features) >= 6:
                break

    if not features:
        features = [
            {"title": "Built for speed", "description": f"Launch faster using {product_name}.", "badge": "01"},
            {"title": "Zero friction setup", "description": "Start in minutes with clean defaults.", "badge": "02"},
            {"title": "Ready to scale", "description": "Reliable workflow from day one.", "badge": "03"},
        ]

    cta_text = "Try it today"
    for el in soup.find_all(["a", "button"]):
        txt = _clean_text(el.get_text(" ", strip=True))
        if 2 <= len(txt.split()) <= 5 and any(w in txt.lower() for w in CTA_WORDS):
            cta_text = _truncate(txt, 40)
            break

    accent_color = None
    candidate_hex = meta_map.get("theme-color", "")
    if candidate_hex and HEX_RE.match(candidate_hex):
        accent_color = candidate_hex

    # Collect og:image + up to 6 rich content images WITH alt/role metadata
    candidate_items: list[tuple[str, str, bool, str]] = []
    seen_urls: set[str] = set()
    og_img_u = meta_map.get("og:image") or meta_map.get("twitter:image")
    if og_img_u:
        abs_og = urljoin(url, og_img_u)
        candidate_items.append((abs_og, f"{product_name} preview", True, "hero"))
        seen_urls.add(abs_og)

    for img in soup.find_all("img"):
        if img.find_parent(["nav", "footer"]):
            continue
        src = img.get("src") or img.get("data-src") or img.get("data-original") or ""
        if not src or src.startswith("data:") or ".svg" in src.lower():
            continue
        abs_src = urljoin(url, src.strip())
        if abs_src in seen_urls:
            continue
        alt = _clean_text(img.get("alt") or "")[:90]
        sec_parent = img.find_parent(["section", "article"])
        sec_cls = " ".join(sec_parent.get("class") or []) if sec_parent else ""
        sec_role = _classify_section_type("", "", sec_cls) if sec_parent else "general"
        candidate_items.append((abs_src, alt, False, sec_role))
        seen_urls.add(abs_src)
        if len(candidate_items) >= 9:
            break

    image_ids: list[str] = []
    image_catalog: list[dict[str, Any]] = []
    for img_u, alt, is_og, sec_role in candidate_items:
        meta_im = _download_image(img_u, uploads_dir)
        if meta_im:
            image_ids.append(meta_im["file_id"])
            image_catalog.append({
                "file_id": meta_im["file_id"],
                "alt": alt,
                "width": meta_im["width"],
                "height": meta_im["height"],
                "aspect": meta_im["aspect"],
                "role": _infer_image_role(img_u, alt, meta_im["width"], meta_im["height"], is_og),
                "source_section": sec_role,
                "source": "scraped",
            })
        if len(image_ids) >= 6:
            break

    # Stats hint combining JSON-LD ratings/prices + NLP regex stats across full text
    stats_hint: list[dict[str, Any]] = []
    for r_str in json_ld["ratings"][:1]:
        stats_hint.append({"label": "Rated", "value": r_str, "after": r_str, "pct": 94.0, "context": f"{product_name} rating"})
    for p_str in json_ld["prices"][:1]:
        stats_hint.append({"label": "Starts At", "value": p_str, "after": p_str, "pct": 65.0, "context": f"{product_name} pricing"})
    for st in extract_stats(full_text, max_items=5):
        if all(st["value"].lower() != ex["value"].lower() for ex in stats_hint):
            stats_hint.append(st)

    # Run full pure-Python NLP dossier analysis
    dossier = analyze_content_dossier(
        title=product_name,
        tagline=tagline,
        full_text=full_text,
        sections=sections,
        stats_hint=stats_hint,
        quotes_hint=quotes,
        code_hint=code_snippets,
        image_catalog=image_catalog,
        features=features,
    )

    clean_domain = parsed.netloc.removeprefix("www.")
    nlp_cat = dossier["profile"]["primary_category"]
    # Map extended categories cleanly to legacy vision category when needed while preserving rich archetype
    legacy_cat_map = {
        "ai_tool": "dev_tool",
        "fintech": "analytics",
        "edtech": "community",
        "portfolio": "design_craft",
    }
    site_category = legacy_cat_map.get(nlp_cat, nlp_cat) if nlp_cat not in ("dev_tool", "community", "design_craft", "analytics", "commerce", "saas") else nlp_cat
    suggested_form = classify_video_form(product_name, tagline, len(features), len(image_ids), site_category=site_category)

    return {
        "product_name": product_name,
        "tagline": tagline,
        "problem_hook": problem_hook,
        "features": features,
        "cta_text": cta_text,
        "cta_url": clean_domain,
        "accent_color": accent_color,
        "image_ids": image_ids,
        "image_catalog": image_catalog,
        "site_category": nlp_cat,
        "legacy_category": site_category,
        "suggested_form": suggested_form,
        "raw_text": full_text,
        "sections": sections,
        "stats": dossier["stats"],
        "quotes": quotes,
        "code_snippets": code_snippets,
        "keywords": [k["term"] for k in dossier["keywords"][:12]],
        "keyphrases": dossier["keyphrases"][:8],
        "meta_tags": meta_map,
        "dossier": dossier,
    }


def parse_raw_brief(text: str) -> dict[str, Any]:
    lines = [_clean_text(line) for line in text.splitlines() if _clean_text(line)]
    if not lines:
        raise ValueError("Please paste some product text or bullet points.")

    def strip_md(s: str) -> str:
        s = re.sub(r"^[#*\-•>\d.)\s]+", "", s).strip()
        s = re.sub(r"[*_`]+", "", s)
        return _clean_text(s)

    cleaned = [strip_md(line) for line in lines if strip_md(line)]
    product_name = _truncate(cleaned[0], 60)
    tagline = _truncate(cleaned[1], 150) if len(cleaned) > 1 else f"Introducing {product_name}"
    problem_hook = f"Meet {product_name}"

    features: list[dict[str, str]] = []
    for line in cleaned[2:]:
        if ":" in line and len(line.split(":", 1)[0].split()) <= 6:
            head, body = line.split(":", 1)
            features.append({"title": _truncate(head, 65), "description": _truncate(body, 140), "badge": f"{len(features)+1:02d}"})
        else:
            features.append({"title": _truncate(line, 65), "description": "", "badge": f"{len(features)+1:02d}"})
        if len(features) >= 4:
            break

    if not features:
        features = [{"title": tagline, "description": "", "badge": "01"}]

    dossier = analyze_content_dossier(
        title=product_name,
        tagline=tagline,
        full_text=text,
        features=features,
    )
    nlp_cat = dossier["profile"]["primary_category"]
    return {
        "product_name": product_name,
        "tagline": tagline,
        "problem_hook": problem_hook,
        "features": features,
        "cta_text": "Get started today",
        "cta_url": "",
        "site_category": nlp_cat,
        "raw_text": text[:6500],
        "stats": dossier["stats"],
        "keywords": [k["term"] for k in dossier["keywords"][:12]],
        "keyphrases": dossier["keyphrases"][:8],
        "dossier": dossier,
        "suggested_form": classify_video_form(product_name, tagline, len(features), 0, site_category=nlp_cat),
    }
