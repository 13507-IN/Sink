from __future__ import annotations

import math
import subprocess
import uuid
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import numpy as np
from PIL import Image


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*[max(0, min(255, int(c))) for c in rgb])


def _luminance(rgb: tuple[int, int, int]) -> float:
    r, g, b = rgb
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


def _saturation(rgb: tuple[int, int, int]) -> float:
    r, g, b = [c / 255.0 for c in rgb]
    mx, mn = max(r, g, b), min(r, g, b)
    return 0.0 if mx == 0 else (mx - mn) / mx


def extract_palette_from_images(image_paths: list[Path]) -> dict[str, Any] | None:
    """
    Deterministically extract a cohesive studio theme directly from website screenshots
    (background polarity, dominant surface, vibrant accent) with zero LLM.
    """
    valid = [p for p in image_paths if p.exists()]
    if not valid:
        return None

    samples: list[np.ndarray] = []
    for p in valid[:4]:
        try:
            with Image.open(p) as im:
                small = im.convert("RGB").resize((64, 64), Image.Resampling.BILINEAR)
                samples.append(np.asarray(small, dtype=np.uint8).reshape(-1, 3))
        except Exception:
            continue

    if not samples:
        return None

    pixels = np.concatenate(samples, axis=0)
    # Border/mean brightness tells us whether the site is light-first or dark-first
    avg_lum = float(np.mean(pixels[:, 0] * 0.299 + pixels[:, 1] * 0.587 + pixels[:, 2] * 0.114) / 255.0)
    is_dark = avg_lum < 0.45

    # Quantize to 24 buckets via PIL median cut to find vibrant accent
    stacked = Image.fromarray(pixels[: 64 * 64].reshape(64, 64, 3), mode="RGB")
    quant = stacked.quantize(colors=16, method=Image.Quantize.MEDIANCUT).convert("RGB")
    colors = quant.getcolors(maxcolors=256) or []

    scored_colors: list[tuple[float, tuple[int, int, int]]] = []
    for count, rgb in colors:
        sat = _saturation(rgb)
        lum = _luminance(rgb)
        # Prefer saturated mid-tone accents, avoid near-white/near-black
        if 0.18 < lum < 0.88 and sat > 0.25:
            score = sat * 2.5 + math.log1p(count) * 0.2
            scored_colors.append((score, rgb))

    scored_colors.sort(key=lambda x: x[0], reverse=True)
    best_accent = scored_colors[0][1] if scored_colors else ((99, 102, 241) if is_dark else (37, 99, 235))
    secondary_rgb = scored_colors[1][1] if len(scored_colors) > 1 else ((168, 85, 247) if is_dark else (14, 165, 233))

    accent_hex = _rgb_to_hex(best_accent)
    secondary_hex = _rgb_to_hex(secondary_rgb)
    accent_text = "#111111" if _luminance(best_accent) > 0.58 else "#FFFFFF"

    if is_dark:
        return {
            "id": "auto_brand",
            "name": "Website Auto-Palette (Dark)",
            "is_dark": True,
            "bg_top": "#0A0D14",
            "bg_bottom": "#131927",
            "dot_color": "#242D44",
            "surface": "#161C2C",
            "border": "#2F3B59",
            "border_width": 2,
            "shadow_offset": 0,
            "shadow_color": "#000000",
            "text": "#F8FAFC",
            "muted": "#94A3B8",
            "accent": accent_hex,
            "secondary": secondary_hex,
            "accent_text": accent_text,
            "success": "#34D399",
            "card_palette": [accent_hex, secondary_hex, "#0F766E", "#312E81"],
            "wipe_bg": accent_hex,
            "wipe_text": accent_text,
            "curtain_color": "#06080D",
        }

    return {
        "id": "auto_brand",
        "name": "Website Auto-Palette (Light)",
        "is_dark": False,
        "bg_top": "#F7F8FA",
        "bg_bottom": "#ECEFF4",
        "dot_color": "#D4DBE6",
        "surface": "#FFFFFF",
        "border": "#18181B",
        "border_width": 2,
        "shadow_offset": 4,
        "shadow_color": "#18181B",
        "text": "#111827",
        "muted": "#4B5563",
        "accent": accent_hex,
        "secondary": secondary_hex,
        "accent_text": accent_text,
        "success": "#86EFAC",
        "card_palette": [accent_hex, "#DBEAFE", "#DCFCE7", "#FDE68A"],
        "wipe_bg": accent_hex,
        "wipe_text": accent_text,
        "curtain_color": "#111827",
    }


def _extract_ui_regions(gray: np.ndarray, energy: np.ndarray, max_regions: int = 4) -> list[dict[str, float]]:
    """
    Deterministically detect rectangular UI cards/components & callout pins
    on a screenshot via NumPy contrast+edge clustering (zero LLM / zero OpenCV).
    """
    bg_lum = float(np.median(gray))
    sal = energy + 0.65 * np.abs(gray - bg_lum)
    gh, gw = 24, 24
    grid = sal.reshape(gh, 4, gw, 4).mean(axis=(1, 3))
    # Ignore thin outer browser margins
    grid[0, :] *= 0.2
    grid[-1, :] *= 0.2
    grid[:, 0] *= 0.2
    grid[:, -1] *= 0.2

    thresh = max(8.0, float(np.percentile(grid, 62)))
    mask = grid > thresh
    visited = np.zeros_like(mask, dtype=bool)
    raw_boxes: list[tuple[float, float, float, float, float]] = []

    for r0 in range(gh):
        for c0 in range(gw):
            if not mask[r0, c0] or visited[r0, c0]:
                continue
            q = [(r0, c0)]
            visited[r0, c0] = True
            cells: list[tuple[int, int]] = []
            while q:
                r, c = q.pop()
                cells.append((r, c))
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < gh and 0 <= nc < gw and mask[nr, nc] and not visited[nr, nc]:
                        visited[nr, nc] = True
                        q.append((nr, nc))
            if len(cells) < 3:
                continue
            rs = [rc[0] for rc in cells]
            cs = [rc[1] for rc in cells]
            y1 = max(0.05, (min(rs) - 0.6) / gh)
            y2 = min(0.95, (max(rs) + 1.6) / gh)
            x1 = max(0.05, (min(cs) - 0.6) / gw)
            x2 = min(0.95, (max(cs) + 1.6) / gw)
            area = (x2 - x1) * (y2 - y1)
            if 0.035 <= area <= 0.65:
                mean_s = float(np.mean([grid[r, c] for r, c in cells]))
                score = mean_s * math.sqrt(len(cells))
                raw_boxes.append((score, x1, y1, x2, y2))

    raw_boxes.sort(key=lambda b: b[0], reverse=True)
    chosen: list[dict[str, float]] = []
    for _, x1, y1, x2, y2 in raw_boxes:
        overlaps = False
        for ch in chosen:
            ix1, iy1 = max(x1, ch["x1"]), max(y1, ch["y1"])
            ix2, iy2 = min(x2, ch["x2"]), min(y2, ch["y2"])
            if ix2 > ix1 and iy2 > iy1:
                inter = (ix2 - ix1) * (iy2 - iy1)
                a1 = (x2 - x1) * (y2 - y1)
                if inter / max(1e-5, a1) > 0.42:
                    overlaps = True
                    break
        if not overlaps:
            chosen.append(
                {
                    "x1": round(x1, 3),
                    "y1": round(y1, 3),
                    "x2": round(x2, 3),
                    "y2": round(y2, 3),
                    "cx": round((x1 + x2) / 2.0, 3),
                    "cy": round((y1 + y2) / 2.0, 3),
                }
            )
        if len(chosen) >= max_regions:
            break

    # Fallback salient crops if page had fewer than 2 clear islands
    if len(chosen) < 2:
        fallbacks = [
            (0.08, 0.16, 0.48, 0.56),
            (0.52, 0.24, 0.92, 0.66),
            (0.18, 0.56, 0.72, 0.90),
        ]
        for x1, y1, x2, y2 in fallbacks:
            if len(chosen) >= 3:
                break
            if any(abs(c["cx"] - (x1 + x2) / 2) < 0.18 and abs(c["cy"] - (y1 + y2) / 2) < 0.18 for c in chosen):
                continue
            chosen.append({"x1": x1, "y1": y1, "x2": x2, "y2": y2, "cx": round((x1 + x2) / 2, 3), "cy": round((y1 + y2) / 2, 3)})

    return chosen


def analyze_screenshot(path: Path) -> dict[str, Any]:
    """
    Compute visual saliency hotspot (hx, hy), extracted UI component slices,
    and aspect metadata for a screenshot using NumPy (zero LLM).
    """
    with Image.open(path) as im:
        w, h = im.size
        is_tall = h > w * 1.15
        small = im.convert("RGB").resize((96, 96), Image.Resampling.BILINEAR)
        arr = np.asarray(small, dtype=np.float32)

    gray = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114
    gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
    energy = gx + gy

    # Mask outer 12% edges (browser chrome / empty margins)
    energy[:11, :] *= 0.2
    energy[-11:, :] *= 0.2
    energy[:, :11] *= 0.2
    energy[:, -11:] *= 0.2

    # Smooth 9x9 window via box sum to find dense interactive cluster
    k = 13
    pad = k // 2
    padded = np.pad(energy, pad, mode="constant")
    win = np.zeros_like(energy)
    for dy in range(k):
        for dx in range(k):
            win += padded[dy : dy + 96, dx : dx + 96]

    max_idx = int(np.argmax(win))
    py, px = divmod(max_idx, 96)
    hx = float(np.clip(px / 95.0, 0.22, 0.78))
    hy = float(np.clip(py / 95.0, 0.22, 0.78))
    regions = _extract_ui_regions(gray, energy, max_regions=4)
    return {
        "width": w,
        "height": h,
        "is_tall": is_tall,
        "hotspot_x": round(hx, 3),
        "hotspot_y": round(hy, 3),
        "regions": regions,
    }


def classify_site_category(product_name: str, tagline: str, extra_text: str = "") -> str:
    """Deterministic zero-LLM site domain classification."""
    blob = f"{product_name} {tagline} {extra_text}".lower()
    if any(w in blob for w in ("api", "sdk", "cli", "developer", "open source", "open-source", "github", "sql", "terminal", "code", "deploy")):
        return "dev_tool"
    if any(w in blob for w in ("campus", "student", "college", "university", "community", "club", "social", "network", "alumni", "peers", "friends")):
        return "community"
    if any(w in blob for w in ("design", "studio", "craft", "creative", "video", "sketch", "canvas", "figma", "illustration", "photo")):
        return "design_craft"
    if any(w in blob for w in ("analytics", "metric", "funnel", "dashboard", "telemetry", "monitor", "tracking", "data")):
        return "analytics"
    if any(w in blob for w in ("shop", "store", "cart", "checkout", "fashion", "menu", "product page", "brand")):
        return "commerce"
    return "saas"


def classify_video_form(
    product_name: str,
    tagline: str,
    features_count: int,
    num_screenshots: int,
    site_category: str = "",
) -> str:
    """
    Heuristically pick a genuinely diverse video form tailored to site domain & assets
    (instead of forcing every multi-image site into bento_showcase).
    """
    import hashlib

    blob = f"{product_name} {tagline}".lower()
    cat = site_category or classify_site_category(product_name, tagline)
    sig = int(hashlib.md5(f"{product_name}:{tagline}".encode("utf-8")).hexdigest()[:8], 16)

    if cat == "dev_tool":
        return "dev_spotlight"
    if any(w in blob for w in ("before", "replace", "alternative", "stop ", "instead of", "versus", "vs ")):
        return "comparison_ad"
    if any(w in blob for w in ("waitlist", "early access", "coming soon", "beta", "game")):
        return "kinetic_launch"

    if num_screenshots >= 1:
        if cat == "community":
            pool = ["orbit_3d", "craft_collage", "screen_tour"]
            return pool[sig % len(pool)]
        if cat == "design_craft":
            pool = ["craft_collage", "bento_showcase", "orbit_3d"]
            return pool[sig % len(pool)]
        if cat == "analytics":
            pool = ["orbit_3d", "screen_tour", "comparison_ad"]
            return pool[sig % len(pool)]
        pool = ["orbit_3d", "screen_tour", "bento_showcase", "comparison_ad", "craft_collage"]
        if num_screenshots < 3:
            pool = ["orbit_3d", "screen_tour", "problem_solution", "comparison_ad", "craft_collage"]
        return pool[sig % len(pool)]

    if features_count >= 2:
        return ["problem_solution", "craft_collage", "comparison_ad"][sig % 3]
    return "kinetic_launch"


def probe_video_info(video_path: Path) -> dict[str, Any]:
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    res = subprocess.run([ff, "-i", str(video_path)], capture_output=True, text=True, timeout=15)
    stderr = res.stderr or ""
    duration = 0.0
    width, height = 1280, 720
    for line in stderr.splitlines():
        if "Duration:" in line:
            part = line.split("Duration:", 1)[1].split(",", 1)[0].strip()
            hms = part.split(":")
            if len(hms) == 3:
                duration = float(hms[0]) * 3600 + float(hms[1]) * 60 + float(hms[2])
        if "Video:" in line:
            for tok in line.replace(",", " ").split():
                if "x" in tok and tok.replace("x", "").isdigit():
                    w_s, h_s = tok.split("x", 1)
                    if int(w_s) >= 160 and int(h_s) >= 120:
                        width, height = int(w_s), int(h_s)
                        break
    return {"duration": round(duration, 2), "width": width, "height": height}


def analyze_screen_recording(
    video_path: Path,
    uploads_dir: Path,
    max_clips: int = 5,
) -> dict[str, Any]:
    """
    Zero-LLM screen recording highlight extractor:
    - Decodes video at 320x180 @ 4 fps via ffmpeg
    - Computes frame-to-frame visual change + motion centroid (focus_x, focus_y)
    - Skips idle segments and selects the top K active windows
    - Extracts a preview thumbnail for each highlight clip
    """
    info = probe_video_info(video_path)
    duration = max(1.0, info["duration"])
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    aw, ah = 320, 180
    sample_fps = 4

    cmd = [
        ff,
        "-i",
        str(video_path),
        "-vf",
        f"fps={sample_fps},scale={aw}:{ah}",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "pipe:1",
    ]
    proc = subprocess.run(cmd, capture_output=True, timeout=60)
    raw = proc.stdout
    frame_size = aw * ah * 3
    n_frames = len(raw) // frame_size
    if n_frames < 4:
        raise ValueError("Screen recording is too short or unreadable.")

    frames = np.frombuffer(raw[: n_frames * frame_size], dtype=np.uint8).reshape(n_frames, ah, aw, 3).astype(np.float32)

    # Frame difference energy & spatial motion centroid per sample step
    energies = np.zeros(n_frames, dtype=np.float32)
    centroids_x = np.full(n_frames, 0.5, dtype=np.float32)
    centroids_y = np.full(n_frames, 0.5, dtype=np.float32)

    yy, xx = np.mgrid[0:ah, 0:aw]
    for i in range(1, n_frames):
        diff = np.mean(np.abs(frames[i] - frames[i - 1]), axis=2)
        # Suppress minor compression noise
        diff[diff < 6.0] = 0.0
        total = float(np.sum(diff))
        energies[i] = total / (aw * ah)
        if total > 80.0:
            centroids_x[i] = float(np.clip(np.sum(diff * xx) / total / aw, 0.2, 0.8))
            centroids_y[i] = float(np.clip(np.sum(diff * yy) / total / ah, 0.2, 0.8))

    # Build sliding 3.0s candidate windows, keeping only genuinely active moments
    win_frames = max(6, int(3.0 * sample_fps))
    step_frames = max(2, int(0.75 * sample_fps))
    candidates: list[tuple[float, int, int]] = []
    for s in range(0, max(1, n_frames - win_frames + 1), step_frames):
        e = min(n_frames, s + win_frames)
        seg = energies[s:e]
        active_idx = np.where(seg > 0.15)[0]
        if len(active_idx) == 0:
            continue
        # Trim leading/trailing idle frames inside the window
        trim_s = s + max(0, int(active_idx[0]) - 1)
        trim_e = s + min(len(seg), int(active_idx[-1]) + 2)
        if trim_e - trim_s < 4:
            trim_s, trim_e = s, e
        score = float(np.mean(energies[trim_s:trim_e]) + 0.5 * np.max(energies[trim_s:trim_e]))
        candidates.append((score, trim_s, trim_e))

    # Fallback evenly spaced windows if recording was mostly static
    candidates.sort(key=lambda item: item[0], reverse=True)
    chosen: list[tuple[float, int, int]] = []
    for score, s, e in candidates:
        overlaps = any(not (e <= cs + 2 or s >= ce - 2) for _, cs, ce in chosen)
        if not overlaps:
            chosen.append((score, s, e))
        if len(chosen) >= max_clips:
            break

    if not chosen:
        chosen = [(1.0, 0, min(n_frames, win_frames))]

    # Sort chronologically so the story flows forward in time
    chosen.sort(key=lambda item: item[1])

    labels = ["Overview", "Key Action", "Workflow", "Live Result", "Wrap-Up"]
    clips: list[dict[str, Any]] = []
    for idx, (score, s, e) in enumerate(chosen):
        start_sec = round(max(0.0, s / sample_fps), 2)
        end_sec = round(min(duration, max(start_sec + 2.2, e / sample_fps)), 2)
        seg_e = energies[s:e]
        peak_rel = int(np.argmax(seg_e)) if len(seg_e) else 0
        peak_idx = min(n_frames - 1, s + peak_rel)
        fx = float(centroids_x[peak_idx])
        fy = float(centroids_y[peak_idx])

        thumb_id = f"clip_{uuid.uuid4().hex[:8]}.png"
        thumb_path = uploads_dir / thumb_id
        mid_t = round((start_sec + end_sec) / 2.0, 2)
        subprocess.run(
            [ff, "-y", "-ss", str(mid_t), "-i", str(video_path), "-vframes", "1", "-vf", "scale=480:-1", str(thumb_path)],
            capture_output=True,
            timeout=15,
        )

        clips.append(
            {
                "id": f"rec_{idx + 1}",
                "start_sec": start_sec,
                "end_sec": end_sec,
                "duration": round(min(4.2, max(2.4, end_sec - start_sec)), 2),
                "focus_x": round(fx, 3),
                "focus_y": round(fy, 3),
                "activity_score": round(score, 2),
                "label": labels[idx % len(labels)],
                "thumb_id": thumb_id if thumb_path.exists() else None,
            }
        )

    return {"duration": duration, "width": info["width"], "height": info["height"], "clips": clips}
