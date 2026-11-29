from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from PIL import Image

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


def _download_image(img_url: str, uploads_dir: Path) -> str | None:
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
                if im.width < 220 or im.height < 120:
                    target.unlink(missing_ok=True)
                    return None
        except Exception:
            target.unlink(missing_ok=True)
            return None
        return file_id
    except Exception:
        return None


def scrape_product_url(url: str, uploads_dir: Path) -> dict[str, Any]:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Please enter a valid http:// or https:// URL.")

    resp = requests.get(url.strip(), headers=HEADERS, timeout=10)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    og_site = soup.find("meta", property="og:site_name")
    og_title = soup.find("meta", property="og:title")
    title_tag = soup.title.string if soup.title and soup.title.string else ""
    h1_tag = soup.find("h1")

    raw_name = (
        (og_site.get("content") if og_site else None)
        or (og_title.get("content") if og_title else None)
        or title_tag
        or (h1_tag.get_text(" ", strip=True) if h1_tag else "")
        or parsed.netloc
    )
    product_name = _clean_text(re.split(r"\s*[|\-—:]\s*", raw_name)[0])[:60] or parsed.netloc

    meta_desc = soup.find("meta", attrs={"name": "description"}) or soup.find(
        "meta", property="og:description"
    )
    h1_text = _clean_text(h1_tag.get_text(" ", strip=True)) if h1_tag else ""
    tagline = _truncate(
        (meta_desc.get("content") if meta_desc else "") or h1_text or f"Meet {product_name}.",
        150,
    )

    problem_hook = ""
    for tag in soup.find_all(["h1", "h2", "h3"]):
        txt = _clean_text(tag.get_text(" ", strip=True))
        words = txt.split()
        if 4 <= len(words) <= 14 and any(w in txt.lower() for w in HOOK_WORDS):
            problem_hook = _truncate(txt, 120)
            break
    if not problem_hook:
        problem_hook = _truncate(h1_text or f"Upgrade your workflow with {product_name}", 120)

    features: list[dict[str, str]] = []
    seen_titles: set[str] = set()

    for heading in soup.find_all(["h2", "h3", "h4"]):
        if heading.find_parent(["nav", "header", "footer"]):
            continue
        title = _clean_text(heading.get_text(" ", strip=True))
        wc = len(title.split())
        if not (2 <= wc <= 8):
            continue
        low = title.lower()
        if low in seen_titles or any(noise in low for noise in NOISE_HEADING_SUBS):
            continue
        desc = ""
        sib = heading.find_next_sibling(["p", "div"])
        if sib:
            candidate = _clean_text(sib.get_text(" ", strip=True))
            if 5 <= len(candidate.split()) <= 32:
                desc = _truncate(candidate, 140)
        seen_titles.add(low)
        features.append({"title": _truncate(title, 65), "description": desc, "badge": f"{len(features)+1:02d}"})
        if len(features) >= 4:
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
            if len(features) >= 4:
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

    theme_meta = soup.find("meta", attrs={"name": "theme-color"})
    accent_color = None
    if theme_meta and theme_meta.get("content"):
        candidate_hex = theme_meta["content"].strip()
        if HEX_RE.match(candidate_hex):
            accent_color = candidate_hex

    # Collect og:image + up to 3 page content images
    candidate_urls: list[str] = []
    og_img = soup.find("meta", property="og:image")
    if og_img and og_img.get("content"):
        candidate_urls.append(urljoin(url, og_img["content"].strip()))
    for img in soup.find_all("img"):
        if img.find_parent(["nav", "footer"]):
            continue
        src = img.get("src") or img.get("data-src") or ""
        if not src or src.startswith("data:") or src.lower().endswith(".svg"):
            continue
        abs_src = urljoin(url, src.strip())
        if abs_src not in candidate_urls:
            candidate_urls.append(abs_src)
        if len(candidate_urls) >= 5:
            break

    image_ids: list[str] = []
    for img_u in candidate_urls:
        img_id = _download_image(img_u, uploads_dir)
        if img_id:
            image_ids.append(img_id)
        if len(image_ids) >= 4:
            break

    clean_domain = parsed.netloc.removeprefix("www.")
    feat_blob = " ".join(f"{f['title']} {f['description']}" for f in features)
    site_category = classify_site_category(product_name, tagline, f"{problem_hook} {feat_blob}")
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
        "site_category": site_category,
        "suggested_form": suggested_form,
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

    site_category = classify_site_category(product_name, tagline, text)
    return {
        "product_name": product_name,
        "tagline": tagline,
        "problem_hook": problem_hook,
        "features": features,
        "cta_text": "Get started today",
        "cta_url": "",
        "site_category": site_category,
        "suggested_form": classify_video_form(product_name, tagline, len(features), 0, site_category=site_category),
    }
