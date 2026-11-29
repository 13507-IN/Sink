from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Callable

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from .models import SceneSpec, Storyboard


FONT_CANDIDATES_BOLD = [
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/calibrib.ttf",
]
FONT_CANDIDATES_BLACK = [
    "C:/Windows/Fonts/seguibl.ttf",
    "C:/Windows/Fonts/ariblk.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
]
FONT_CANDIDATES_REG = [
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/calibri.ttf",
]


def _load_font(size: int, weight: str = "reg") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    pool = (
        FONT_CANDIDATES_BLACK
        if weight == "black"
        else FONT_CANDIDATES_BOLD
        if weight == "bold"
        else FONT_CANDIDATES_REG
    )
    for path in pool:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=max(10, int(size)))
            except Exception:
                continue
    return ImageFont.load_default()


def _hex(hex_color: str, fallback: tuple[int, int, int] = (17, 17, 17)) -> tuple[int, int, int]:
    s = (hex_color or "").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return fallback
    try:
        return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    except ValueError:
        return fallback


def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _ease_out_cubic(t: float) -> float:
    t = _clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def _ease_out_back(t: float) -> float:
    t = _clamp01(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * (t - 1.0) ** 3 + c1 * (t - 1.0) ** 2


def _ease_in_out(t: float) -> float:
    t = _clamp01(t)
    return 2 * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 2) / 2


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> list[str]:
    words = (text or "").split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        bb = draw.textbbox((0, 0), cand, font=font)
        if (bb[2] - bb[0]) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def _draw_box_with_shadow(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    radius: int,
    fill: tuple[int, int, int],
    border_color: tuple[int, int, int],
    border_w: int,
    shadow_offset: int,
    shadow_color: tuple[int, int, int],
) -> None:
    x1, y1, x2, y2 = box
    if shadow_offset > 0:
        draw.rounded_rectangle(
            (x1 + shadow_offset, y1 + shadow_offset, x2 + shadow_offset, y2 + shadow_offset),
            radius=radius,
            fill=shadow_color,
        )
    draw.rounded_rectangle(
        (x1, y1, x2, y2),
        radius=radius,
        fill=fill,
        outline=border_color if border_w > 0 else None,
        width=border_w,
    )


def _paste_tilted_sticker(
    frame: Image.Image,
    text: str,
    cx: int,
    cy: int,
    font_size: int,
    fill_rgb: tuple[int, int, int],
    text_rgb: tuple[int, int, int],
    border_rgb: tuple[int, int, int],
    shadow_offset: int,
    angle_deg: float = -2.2,
    scale: float = 1.0,
) -> None:
    if scale <= 0.05 or not text.strip():
        return
    ss = 2  # 2x supersampling for crisp rotated edges
    f = _load_font(int(font_size * ss * scale), weight="bold")
    tmp = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    bb = td.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x = int(font_size * 0.55 * ss * scale)
    pad_y = int(font_size * 0.28 * ss * scale)
    bw, bh = tw + pad_x * 2, th + pad_y * 2
    sh = max(2, shadow_offset) * ss
    cw, ch = bw + sh + 16, bh + sh + 16
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    ox, oy = 6, 6
    if shadow_offset > 0:
        cd.rounded_rectangle(
            (ox + sh, oy + sh, ox + bw + sh, oy + bh + sh),
            radius=int(8 * ss),
            fill=(*border_rgb, 255),
        )
    cd.rounded_rectangle(
        (ox, oy, ox + bw, oy + bh),
        radius=int(8 * ss),
        fill=(*fill_rgb, 255),
        outline=(*border_rgb, 255),
        width=max(2, 2 * ss),
    )
    cd.text(
        (ox + (bw - tw) // 2 - bb[0], oy + (bh - th) // 2 - bb[1]),
        text,
        font=f,
        fill=(*text_rgb, 255),
    )
    rot = card.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
    final = rot.resize((max(1, rot.width // ss), max(1, rot.height // ss)), Image.Resampling.LANCZOS)
    frame.paste(final, (cx - final.width // 2, cy - final.height // 2), final)


def _draw_sparkle(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    size: float,
    fill: tuple[int, int, int],
    outline: tuple[int, int, int],
    rot_rad: float = 0.0,
) -> None:
    if size < 4:
        return
    pts: list[tuple[float, float]] = []
    for i in range(8):
        ang = rot_rad + i * (math.pi / 4.0)
        r = size if i % 2 == 0 else size * 0.32
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    draw.polygon(pts, fill=fill, outline=outline)


def _draw_cursor(frame: Image.Image, x: int, y: int, clicking: bool = False, accent: tuple[int, int, int] = (255, 230, 0)) -> None:
    draw = ImageDraw.Draw(frame, "RGBA")
    if clicking:
        draw.ellipse((x - 16, y - 16, x + 16, y + 16), outline=(*accent, 220), width=3)
    s = 1.0 if not clicking else 0.88
    poly = [
        (x, y),
        (x, int(y + 22 * s)),
        (int(x + 6 * s), int(y + 17 * s)),
        (int(x + 10 * s), int(y + 25 * s)),
        (int(x + 14 * s), int(y + 23 * s)),
        (int(x + 10 * s), int(y + 15 * s)),
        (int(x + 17 * s), int(y + 15 * s)),
    ]
    draw.polygon([(px + 2, py + 2) for px, py in poly], fill=(0, 0, 0, 120))
    draw.polygon(poly, fill=(255, 255, 255, 255), outline=(17, 17, 17, 255))


def _build_paper_backdrop(w: int, h: int, theme: dict) -> Image.Image:
    top = np.array(_hex(theme["bg_top"]), dtype=np.float32)
    bot = np.array(_hex(theme["bg_bottom"]), dtype=np.float32)
    t = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    arr = (top * (1.0 - t) + bot * t).astype(np.uint8)
    arr = np.broadcast_to(arr, (h, w, 3)).copy()
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img)
    dot = _hex(theme["dot_color"])
    step = max(22, min(w, h) // 22)
    for x in range(step // 2, w, step):
        for y in range(step // 2, h, step):
            draw.ellipse((x - 1, y - 1, x + 1, y + 1), fill=dot)
    return img


def _build_wipe_backdrop(w: int, h: int, theme: dict) -> Image.Image:
    return Image.new("RGB", (w, h), _hex(theme["wipe_bg"]))


def _draw_watermark(
    frame: Image.Image,
    product_name: str,
    logo_img: Image.Image | None,
    theme: dict,
    font: ImageFont.ImageFont,
) -> None:
    w, h = frame.size
    base = min(w, h)
    pad = max(14, int(base * 0.032))
    draw = ImageDraw.Draw(frame)
    x = pad
    y = pad
    if logo_img is not None:
        sz = max(20, int(base * 0.044))
        icon = logo_img.resize((sz, sz), Image.Resampling.LANCZOS)
        frame.paste(icon, (x, y), icon if icon.mode == "RGBA" else None)
        x += sz + 8
    else:
        sz = max(16, int(base * 0.032))
        draw.rounded_rectangle(
            (x, y + 2, x + sz, y + 2 + sz),
            radius=4,
            fill=_hex(theme["accent"]),
            outline=_hex(theme["border"]),
            width=2,
        )
        x += sz + 8
    draw.text((x, y + 1), product_name.lower(), font=font, fill=_hex(theme["text"]))


def _render_brand_wipe(
    wipe_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    logo_img: Image.Image | None,
    fonts: dict,
) -> Image.Image:
    frame = wipe_bg.copy()
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    base = min(w, h)

    ink = _hex(theme["wipe_text"])
    surface = _hex(theme["surface"])
    border = _hex(theme["border"])
    sh = theme["shadow_offset"]
    card_cols = [_hex(c) for c in theme["card_palette"]]

    # 4 corner animated sparkles
    sparkle_spots = [
        (0.14, 0.30, card_cols[2]),
        (0.84, 0.24, card_cols[1]),
        (0.18, 0.72, card_cols[0]),
        (0.85, 0.68, surface),
    ]
    for idx, (sx, sy, col) in enumerate(sparkle_spots):
        sp = _ease_out_back((local_t - idx * 0.08) / 0.35)
        pulse = 1.0 + 0.14 * math.sin(local_t * 4.5 + idx)
        _draw_sparkle(
            draw,
            int(w * sx),
            int(h * sy),
            size=max(6.0, base * 0.038 * sp * pulse),
            fill=col,
            outline=border,
            rot_rad=local_t * 0.8 + idx,
        )

    # Oversized hero title + optional logo
    title_p = _ease_out_back(local_t / 0.42)
    y_shift = int((1.0 - _clamp01(title_p)) * h * 0.05)
    tf = fonts["hero"]
    tb = draw.textbbox((0, 0), sc.headline, font=tf)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    title_y = int(h * 0.29) + y_shift

    # Subtle offset shadow behind display title for neo-brutal pop
    if sh > 0:
        draw.text(((w - tw) // 2 + sh, title_y + sh), sc.headline, font=tf, fill=surface)
    draw.text(((w - tw) // 2, title_y), sc.headline, font=tf, fill=ink)

    if logo_img is not None:
        sz = max(36, int(base * 0.10))
        icon = logo_img.resize((sz, sz), Image.Resampling.LANCZOS)
        ix = min(w - sz - 16, (w + tw) // 2 + 10)
        iy = max(12, title_y - int(sz * 0.25))
        frame.paste(icon, (ix, iy), icon if icon.mode == "RGBA" else None)

    cur_y = title_y + th + int(h * 0.105)

    if sc.is_outro:
        # Subtext + big bordered URL pill
        sf = fonts["sub"]
        if sc.subtext:
            sb = draw.textbbox((0, 0), sc.subtext, font=sf)
            draw.text(((w - (sb[2] - sb[0])) // 2, cur_y), sc.subtext, font=sf, fill=ink)
            cur_y += (sb[3] - sb[1]) + int(h * 0.04)

        pill_txt = sc.highlight or sc.browser_url or "try today"
        pf = fonts["sub_bold"]
        pb = draw.textbbox((0, 0), pill_txt, font=pf)
        pw = min(int(w * 0.84), (pb[2] - pb[0]) + int(w * 0.10))
        ph = (pb[3] - pb[1]) + int(h * 0.045)
        pill_p = _ease_out_back((local_t - 0.35) / 0.35)
        if pill_p > 0.05:
            px = (w - pw) // 2
            _draw_box_with_shadow(draw, (px, cur_y, px + pw, cur_y + ph), 12, surface, border, 3, max(4, sh), border)
            draw.text(
                (px + (pw - (pb[2] - pb[0])) // 2, cur_y + (ph - (pb[3] - pb[1])) // 2 - 2),
                pill_txt,
                font=pf,
                fill=_hex(theme["text"]),
            )
    else:
        # Intro inline subtext + tilted pill highlight
        sf = fonts["sub_bold"]
        sub_p = _ease_out_cubic((local_t - 0.22) / 0.30)
        if sub_p > 0.05:
            prefix = sc.subtext or "introducing"
            pb = draw.textbbox((0, 0), prefix, font=sf)
            pw = pb[2] - pb[0]
            if sc.highlight:
                total_w = pw + int(w * 0.04) + len(sc.highlight) * int(base * 0.026) + 28
                sx = max(24, (w - total_w) // 2)
                draw.text((sx, cur_y), prefix, font=sf, fill=ink)
                st_p = _ease_out_back((local_t - 0.45) / 0.30)
                _paste_tilted_sticker(
                    frame,
                    sc.highlight,
                    cx=sx + pw + int(len(sc.highlight) * base * 0.013) + 26,
                    cy=cur_y + (pb[3] - pb[1]) // 2 + 2,
                    font_size=max(16, int(base * 0.036)),
                    fill_rgb=surface,
                    text_rgb=_hex(theme["text"]),
                    border_rgb=border,
                    shadow_offset=max(3, sh),
                    angle_deg=-1.8,
                    scale=min(1.05, st_p),
                )
            else:
                draw.text(((w - pw) // 2, cur_y), prefix, font=sf, fill=ink)

    return frame


def _render_kinetic_statement(
    paper_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    fonts: dict,
) -> Image.Image:
    frame = paper_bg.copy()
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    base = min(w, h)

    ink = _hex(theme["text"])
    muted = _hex(theme["muted"])
    border = _hex(theme["border"])
    accent = _hex(theme["accent"])
    accent_text = _hex(theme["accent_text"])
    sh = theme["shadow_offset"]
    tag_col = _hex(theme["card_palette"][1])

    # Small badge tag (e.g. TL;DR)
    tag_p = _ease_out_back(local_t / 0.30)
    pad_x = int(w * 0.10)
    top_y = int(h * 0.30)
    if sc.badge and tag_p > 0.05:
        _paste_tilted_sticker(
            frame,
            sc.badge,
            cx=pad_x + int(base * 0.06),
            cy=top_y,
            font_size=max(13, int(base * 0.025)),
            fill_rgb=tag_col,
            text_rgb=ink,
            border_rgb=border,
            shadow_offset=max(2, sh - 1),
            angle_deg=-2.5,
            scale=min(1.0, tag_p),
        )

    # Staggered word reveal for headline
    hf = fonts["headline"]
    lines = _wrap_text(draw, sc.headline, hf, w - 2 * pad_x)[:3]
    words_total = sum(len(ln.split()) for ln in lines)
    visible_words = int(_clamp01((local_t - 0.15) / 0.95) * (words_total + 1))

    cur_y = top_y + int(h * 0.07)
    count = 0
    for ln in lines:
        ln_words = ln.split()
        shown = []
        for wd in ln_words:
            if count < visible_words:
                shown.append(wd)
            count += 1
        if shown:
            txt = " ".join(shown)
            lb = draw.textbbox((0, 0), txt, font=hf)
            draw.text((pad_x, cur_y), txt, font=hf, fill=ink)
            cur_y += (lb[3] - lb[1]) + int(h * 0.02)

    # Tilted sticker highlight snapping below
    if sc.highlight:
        st_p = _ease_out_back((local_t - 0.78) / 0.35)
        if st_p > 0.05:
            _paste_tilted_sticker(
                frame,
                sc.highlight,
                cx=w // 2,
                cy=min(int(h * 0.78), cur_y + int(h * 0.06)),
                font_size=max(18, int(base * 0.044)),
                fill_rgb=accent,
                text_rgb=accent_text,
                border_rgb=border,
                shadow_offset=max(4, sh),
                angle_deg=-2.2,
                scale=min(1.05, st_p),
            )

    if sc.subtext and local_t > 0.55:
        sf = fonts["sub"]
        sb = draw.textbbox((0, 0), sc.subtext, font=sf)
        draw.text(((w - (sb[2] - sb[0])) // 2, int(h * 0.85)), sc.subtext, font=sf, fill=muted)

    return frame


def _render_card_pop(
    paper_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    fonts: dict,
) -> Image.Image:
    frame = paper_bg.copy()
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    base = min(w, h)

    ink = _hex(theme["text"])
    border = _hex(theme["border"])
    bw = theme["border_width"]
    sh = theme["shadow_offset"]
    palette = [_hex(c) for c in theme["card_palette"]]

    items = sc.items[:4] if sc.items else [
        {"title": "build", "desc": ""},
        {"title": "launch", "desc": ""},
        {"title": "grow", "desc": ""},
    ]
    n = len(items)
    is_landscape = w > h

    if is_landscape:
        gap = int(w * 0.025)
        margin_x = int(w * 0.08)
        card_w = (w - 2 * margin_x - gap * (n - 1)) // n
        card_h = int(h * 0.30)
        base_y = int(h * 0.28)
        for i, it in enumerate(items):
            p = _ease_out_back((local_t - (0.18 + i * 0.32)) / 0.34)
            if p <= 0.02:
                continue
            s = min(1.04, p)
            cw, ch = int(card_w * s), int(card_h * s)
            cx = margin_x + i * (card_w + gap) + (card_w - cw) // 2
            cy = base_y + (card_h - ch) // 2
            _draw_box_with_shadow(draw, (cx, cy, cx + cw, cy + ch), 12, palette[i % len(palette)], border, bw, sh, border)

            title = it.get("title", "")
            tf = fonts["card_title"]
            tb = draw.textbbox((0, 0), title, font=tf)
            draw.text((cx + (cw - (tb[2] - tb[0])) // 2, cy + ch // 2 - (tb[3] - tb[1]) // 2 - (10 if it.get("desc") else 0)), title, font=tf, fill=ink)
            if it.get("desc"):
                df = fonts["small"]
                d_lines = _wrap_text(draw, it["desc"], df, cw - 20)[:2]
                dy = cy + ch // 2 + 12
                for dl in d_lines:
                    db = draw.textbbox((0, 0), dl, font=df)
                    draw.text((cx + (cw - (db[2] - db[0])) // 2, dy), dl, font=df, fill=ink)
                    dy += (db[3] - db[1]) + 4
        stamp_y = base_y + card_h + int(h * 0.14)
    else:
        # Vertical stack for 9:16 or 1:1
        margin_x = int(w * 0.10)
        card_w = w - 2 * margin_x
        card_h = int(h * 0.13)
        gap = int(h * 0.025)
        start_y = int(h * 0.22)
        for i, it in enumerate(items):
            p = _ease_out_back((local_t - (0.18 + i * 0.32)) / 0.34)
            if p <= 0.02:
                continue
            s = min(1.04, p)
            cw, ch = int(card_w * s), int(card_h * s)
            cx = margin_x + (card_w - cw) // 2
            cy = start_y + i * (card_h + gap) + (card_h - ch) // 2
            _draw_box_with_shadow(draw, (cx, cy, cx + cw, cy + ch), 12, palette[i % len(palette)], border, bw, sh, border)
            title = it.get("title", "")
            tf = fonts["card_title"]
            tb = draw.textbbox((0, 0), title, font=tf)
            draw.text((cx + int(w * 0.05), cy + (ch - (tb[3] - tb[1])) // 2), title, font=tf, fill=ink)
        stamp_y = start_y + n * (card_h + gap) + int(h * 0.07)

    if sc.stamp:
        st_p = _ease_out_back((local_t - (0.35 + n * 0.32)) / 0.35)
        if st_p > 0.05:
            _paste_tilted_sticker(
                frame,
                sc.stamp,
                cx=w // 2,
                cy=min(int(h * 0.86), stamp_y),
                font_size=max(18, int(base * 0.044)),
                fill_rgb=_hex(theme["accent"]),
                text_rgb=_hex(theme["accent_text"]),
                border_rgb=border,
                shadow_offset=max(4, sh),
                angle_deg=-2.0,
                scale=min(1.05, st_p),
            )

    return frame


def _render_browser_sim(
    paper_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    image_cache: dict[str, Image.Image],
    fonts: dict,
) -> Image.Image:
    frame = paper_bg.copy()
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    base = min(w, h)

    ink = _hex(theme["text"])
    muted = _hex(theme["muted"])
    surface = _hex(theme["surface"])
    border = _hex(theme["border"])
    bw = theme["border_width"]
    sh = theme["shadow_offset"]
    accent = _hex(theme["accent"])
    success = _hex(theme["success"])
    alt_blue = _hex(theme["card_palette"][1])

    # Top header line + pill
    head_y = int(h * 0.10)
    hf = fonts["sub_bold"]
    if sc.headline:
        draw.text((int(w * 0.08), head_y), sc.headline, font=hf, fill=ink)
    if sc.badge:
        bf = fonts["small_bold"]
        bb = draw.textbbox((0, 0), sc.badge, font=bf)
        pw = (bb[2] - bb[0]) + 22
        ph = (bb[3] - bb[1]) + 12
        px = w - int(w * 0.08) - pw
        _draw_box_with_shadow(draw, (px, head_y - 2, px + pw, head_y - 2 + ph), ph // 2, alt_blue, border, 2, 2, border)
        draw.text((px + 11, head_y + 4), sc.badge, font=bf, fill=ink)

    # Browser Window Frame
    bx = int(w * 0.08)
    by = int(h * 0.19)
    bw_px = w - 2 * bx
    bh_px = int(h * 0.74)
    win_p = _ease_out_cubic(local_t / 0.40)
    by += int((1.0 - win_p) * h * 0.04)

    _draw_box_with_shadow(draw, (bx, by, bx + bw_px, by + bh_px), 10, surface, border, bw, sh, border)

    # Browser Chrome Bar
    bar_h = max(28, int(bh_px * 0.095))
    draw.rounded_rectangle((bx, by, bx + bw_px, by + bar_h), radius=10, fill=_hex(theme["bg_bottom"]), outline=border, width=bw)
    dot_r = max(4, bar_h // 6)
    for di, dcol in enumerate([(239, 68, 68), (250, 204, 21), (34, 197, 94)]):
        dcx = bx + 16 + di * (dot_r * 2 + 8)
        dcy = by + bar_h // 2
        draw.ellipse((dcx - dot_r, dcy - dot_r, dcx + dot_r, dcy + dot_r), fill=dcol)
    uf = fonts["small"]
    ub = draw.textbbox((0, 0), sc.browser_url, font=uf)
    draw.text((bx + (bw_px - (ub[2] - ub[0])) // 2, by + (bar_h - (ub[3] - ub[1])) // 2 - 1), sc.browser_url, font=uf, fill=muted)

    vx, vy = bx + 12, by + bar_h + 12
    vw, vh = bw_px - 24, bh_px - bar_h - 24

    if sc.sim_mode == "screenshot_walkthrough" and sc.image_id and sc.image_id in image_cache:
        src = image_cache[sc.image_id]
        # Cursor moves from bottom-right toward hotspot, clicks at 36% of scene, then camera zooms in
        click_t = sc.duration * 0.36
        move_p = _ease_in_out((local_t - 0.3) / max(0.3, click_t - 0.3))
        zoom_p = _ease_in_out((local_t - click_t) / 0.65)
        zoom = 1.0 + 0.42 * zoom_p

        fitted = ImageOps.fit(src, (vw, vh), method=Image.Resampling.BILINEAR)
        if zoom > 1.005:
            zw, zh = int(vw * zoom), int(vh * zoom)
            zoomed = fitted.resize((zw, zh), Image.Resampling.BILINEAR)
            target_cx = int(sc.hotspot_x * zw)
            target_cy = int(sc.hotspot_y * zh)
            left = max(0, min(zw - vw, target_cx - vw // 2))
            top = max(0, min(zh - vh, target_cy - vh // 2))
            cropped = zoomed.crop((left, top, left + vw, top + vh))
        else:
            cropped = fitted

        frame.paste(cropped, (vx, vy))
        # Animated cursor
        cur_x = int(vx + vw * (0.85 + (sc.hotspot_x - 0.85) * move_p))
        cur_y = int(vy + vh * (0.85 + (sc.hotspot_y - 0.85) * move_p))
        clicking = abs(local_t - click_t) < 0.14
        _draw_cursor(frame, cur_x, cur_y, clicking=clicking, accent=accent)

        if local_t > click_t + 0.25:
            _paste_tilted_sticker(
                frame,
                f"✓ {sc.success_text}",
                cx=vx + vw // 2,
                cy=vy + vh - 26,
                font_size=max(13, int(base * 0.026)),
                fill_rgb=success,
                text_rgb=ink,
                border_rgb=border,
                shadow_offset=3,
                angle_deg=-1.0,
                scale=min(1.0, _ease_out_back((local_t - click_t - 0.25) / 0.28)),
            )

    elif sc.sim_mode == "metric_counter":
        metrics = sc.items[:3] if sc.items else [
            {"label": "Speed Boost", "after": "3.4x"},
            {"label": "Time Saved", "after": "82%"},
            {"label": "Setup Time", "after": "45s"},
        ]
        m_count = len(metrics)
        gap = 12
        mw = (vw - gap * (m_count - 1)) // m_count
        mh = int(vh * 0.45)
        my = vy + int(vh * 0.12)
        prog = _ease_out_cubic((local_t - 0.25) / 1.4)
        for i, m in enumerate(metrics):
            mx = vx + i * (mw + gap)
            _draw_box_with_shadow(draw, (mx, my, mx + mw, my + mh), 8, _hex(theme["bg_top"]), border, 2, 3, border)
            lbl = m.get("label") or m.get("title") or f"Metric {i+1}"
            draw.text((mx + 12, my + 14), lbl, font=fonts["small_bold"], fill=muted)
            val = str(m.get("after") or m.get("desc") or f"{int(95 * prog)}%")
            draw.text((mx + 12, my + mh // 2 - 8), val if prog > 0.8 else f"{int(prog * 100)}%", font=fonts["card_title"], fill=ink)
            # Progress bar
            bar_w = int((mw - 24) * prog)
            draw.rounded_rectangle((mx + 12, my + mh - 24, mx + mw - 12, my + mh - 12), radius=5, fill=_hex(theme["bg_bottom"]))
            if bar_w > 6:
                draw.rounded_rectangle((mx + 12, my + mh - 24, mx + 12 + bar_w, my + mh - 12), radius=5, fill=success if i == 0 else accent)

    else:
        # status_flip: Interactive checklist rows flipping PENDING -> READY + cursor click + verified pill
        rows = sc.items[:4] if sc.items else [
            {"label": "connect source", "before": "PENDING", "after": "READY"},
            {"label": "compile scenes", "before": "PENDING", "after": "READY"},
            {"label": "sync audio", "before": "PENDING", "after": "READY"},
        ]
        n_rows = len(rows)
        row_h = min(48, int((vh * 0.56) / max(1, n_rows)))
        row_gap = 10
        ry0 = vy + 12
        for i, r in enumerate(rows):
            ry = ry0 + i * (row_h + row_gap)
            ready = local_t >= (0.55 + i * 0.28)
            _draw_box_with_shadow(draw, (vx + 10, ry, vx + vw - 10, ry + row_h), 8, _hex(theme["bg_top"]), border, 2, 2, border)
            label = r.get("label") or r.get("title") or f"step {i+1}"
            draw.text((vx + 24, ry + row_h // 2 - 9), label, font=fonts["small_bold"], fill=ink)
            status_txt = (r.get("after", "READY") if ready else r.get("before", "PENDING"))
            s_fill = success if ready else _hex(theme["bg_bottom"])
            sb = draw.textbbox((0, 0), status_txt, font=fonts["small_bold"])
            tw_s, th_s = sb[2] - sb[0], sb[3] - sb[1]
            sw = tw_s + 18
            sh_b = th_s + 10
            sx = vx + vw - 22 - sw
            sy = ry + (row_h - sh_b) // 2
            draw.rounded_rectangle((sx, sy, sx + sw, sy + sh_b), radius=5, fill=s_fill, outline=border, width=2)
            draw.text((sx + (sw - tw_s) // 2 - sb[0], sy + (sh_b - th_s) // 2 - sb[1]), status_txt, font=fonts["small_bold"], fill=ink)

        # Action button + live status flip at bottom of browser
        btn_t = sc.duration * 0.62
        clicked = local_t >= btn_t
        btn_w = min(vw - 40, int(vw * 0.44))
        btn_h = 44
        btn_x = vx + (vw - btn_w) // 2
        btn_y = vy + vh - btn_h - 14
        press_shift = 3 if abs(local_t - btn_t) < 0.12 else 0
        _draw_box_with_shadow(
            draw,
            (btn_x + press_shift, btn_y + press_shift, btn_x + btn_w + press_shift, btn_y + btn_h + press_shift),
            8,
            success if clicked else accent,
            border,
            2,
            0 if press_shift else 4,
            border,
        )
        btn_lbl = f"✓ {sc.success_text}" if clicked else sc.button_label
        bb = draw.textbbox((0, 0), btn_lbl, font=fonts["small_bold"])
        draw.text(
            (btn_x + press_shift + (btn_w - (bb[2] - bb[0])) // 2, btn_y + press_shift + (btn_h - (bb[3] - bb[1])) // 2 - 1),
            btn_lbl,
            font=fonts["small_bold"],
            fill=ink if clicked else _hex(theme["accent_text"]),
        )

        # Animated cursor gliding to button
        move_p = _ease_in_out((local_t - 0.8) / max(0.3, btn_t - 0.8))
        cur_x = int(vx + vw * 0.20 + (btn_x + btn_w * 0.55 - (vx + vw * 0.20)) * move_p)
        cur_y = int(vy + vh * 0.25 + (btn_y + btn_h * 0.55 - (vy + vh * 0.25)) * move_p)
        _draw_cursor(frame, cur_x, cur_y, clicking=abs(local_t - btn_t) < 0.12, accent=accent)

    return frame


def _render_typing_cta(
    paper_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    fonts: dict,
) -> Image.Image:
    frame = paper_bg.copy()
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    base = min(w, h)

    ink = _hex(theme["text"])
    muted = _hex(theme["muted"])
    surface = _hex(theme["surface"])
    border = _hex(theme["border"])
    bw = theme["border_width"]
    sh = theme["shadow_offset"]
    accent = _hex(theme["accent"])
    accent_text = _hex(theme["accent_text"])
    success = _hex(theme["success"])

    # Headline + tilted highlight sticker side-by-side
    hf = fonts["headline"]
    head = sc.headline or "early access"
    hb = draw.textbbox((0, 0), head, font=hf)
    hw = hb[2] - hb[0]
    head_y = int(h * 0.25)

    if sc.highlight:
        hx = max(24, w // 2 - hw // 2 - int(w * 0.11))
        draw.text((hx, head_y), head, font=hf, fill=ink)
        st_p = _ease_out_back((local_t - 0.15) / 0.30)
        _paste_tilted_sticker(
            frame,
            sc.highlight,
            cx=hx + hw + int(len(sc.highlight) * base * 0.015) + 22,
            cy=head_y + (hb[3] - hb[1]) // 2 + 2,
            font_size=max(18, int(base * 0.044)),
            fill_rgb=accent,
            text_rgb=accent_text,
            border_rgb=border,
            shadow_offset=max(4, sh),
            angle_deg=-2.0,
            scale=min(1.05, st_p),
        )
    else:
        draw.text(((w - hw) // 2, head_y), head, font=hf, fill=ink)

    click_t = sc.duration * 0.64
    submitted = local_t >= click_t + 0.16

    if submitted:
        # Morph into green confirmation card ("✓ You're in.")
        pop_p = _ease_out_back((local_t - click_t - 0.16) / 0.34)
        cw = int(min(w * 0.52, max(280, w * 0.42)) * min(1.04, pop_p))
        ch = int(h * 0.24 * min(1.04, pop_p))
        cx = (w - cw) // 2
        cy = int(h * 0.47) + (int(h * 0.24) - ch) // 2
        if cw > 40 and ch > 40:
            _draw_box_with_shadow(draw, (cx, cy, cx + cw, cy + ch), 12, success, border, bw, sh, border)
            r = max(14, int(ch * 0.16))
            icx, icy = w // 2, cy + int(ch * 0.34)
            draw.ellipse((icx - r, icy - r, icx + r, icy + r), fill=ink)
            draw.text((icx - r // 2, icy - r // 2 - 1), "✓", font=fonts["sub_bold"], fill=success)
            sf = fonts["card_title"]
            sb = draw.textbbox((0, 0), sc.success_text, font=sf)
            draw.text(((w - (sb[2] - sb[0])) // 2, cy + int(ch * 0.62)), sc.success_text, font=sf, fill=ink)
    else:
        # Typing input field + CTA button
        box_w = min(int(w * 0.78), 640)
        in_h = max(46, int(h * 0.10))
        btn_w = max(160, int(box_w * 0.34))
        in_w = box_w - btn_w - 14 if w > h else box_w
        ix = (w - box_w) // 2 if w > h else (w - in_w) // 2
        iy = int(h * 0.48)

        draw.text((ix, iy - 22), "EMAIL ADDRESS", font=fonts["small_bold"], fill=muted)
        _draw_box_with_shadow(draw, (ix, iy, ix + in_w, iy + in_h), 8, surface, border, 2, 3, border)

        type_start = 0.42
        type_end = sc.duration * 0.46
        type_p = _clamp01((local_t - type_start) / max(0.3, type_end - type_start))
        n_chars = int(round(type_p * len(sc.typing_text)))
        shown = sc.typing_text[:n_chars]
        caret = "|" if (int(local_t * 3) % 2 == 0) else ""
        if shown:
            draw.text((ix + 14, iy + in_h // 2 - 10), shown + caret, font=fonts["sub"], fill=ink)
        else:
            draw.text((ix + 14, iy + in_h // 2 - 10), sc.typing_placeholder, font=fonts["sub"], fill=muted)

        bx = ix + in_w + 14 if w > h else ix
        by = iy if w > h else iy + in_h + 14
        bw_btn = btn_w if w > h else in_w
        press = 3 if abs(local_t - click_t) < 0.12 else 0
        _draw_box_with_shadow(
            draw,
            (bx + press, by + press, bx + bw_btn + press, by + in_h + press),
            8,
            accent,
            border,
            2,
            0 if press else 4,
            border,
        )
        bb = draw.textbbox((0, 0), sc.button_label, font=fonts["small_bold"])
        draw.text(
            (bx + press + (bw_btn - (bb[2] - bb[0])) // 2, by + press + (in_h - (bb[3] - bb[1])) // 2 - 1),
            sc.button_label,
            font=fonts["small_bold"],
            fill=accent_text,
        )

        # Animated cursor gliding to button
        move_p = _ease_in_out((local_t - type_end) / max(0.25, click_t - type_end))
        cur_x = int(ix + in_w * 0.35 + ((bx + bw_btn * 0.5) - (ix + in_w * 0.35)) * move_p)
        cur_y = int(iy - 30 + ((by + in_h * 0.55) - (iy - 30)) * move_p)
        _draw_cursor(frame, cur_x, cur_y, clicking=abs(local_t - click_t) < 0.12, accent=accent)

    return frame


def _render_scene(
    paper_bg: Image.Image,
    wipe_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    image_cache: dict[str, Image.Image],
    fonts: dict,
) -> Image.Image:
    if sc.kind == "brand_wipe":
        return _render_brand_wipe(wipe_bg, sc, local_t, theme, logo_img, fonts)
    if sc.kind == "kinetic_statement":
        return _render_kinetic_statement(paper_bg, sc, local_t, theme, product_name, logo_img, fonts)
    if sc.kind == "card_pop":
        return _render_card_pop(paper_bg, sc, local_t, theme, product_name, logo_img, fonts)
    if sc.kind == "browser_sim":
        return _render_browser_sim(paper_bg, sc, local_t, theme, product_name, logo_img, image_cache, fonts)
    return _render_typing_cta(paper_bg, sc, local_t, theme, product_name, logo_img, fonts)


def _apply_transition(
    cur_img: Image.Image,
    nxt_img: Image.Image,
    kind: str,
    alpha: float,
    theme: dict,
) -> Image.Image:
    w, h = cur_img.size
    a = _ease_in_out(alpha)
    if kind == "color_wipe":
        # Vivid solid wipe sweeping left-to-right then revealing next scene
        wipe_col = _hex(theme["wipe_bg"])
        out = cur_img.copy()
        draw = ImageDraw.Draw(out)
        if a < 0.5:
            p = a * 2.0
            draw.rectangle((0, 0, int(w * p), h), fill=wipe_col)
        else:
            p = (a - 0.5) * 2.0
            out = nxt_img.copy()
            draw = ImageDraw.Draw(out)
            draw.rectangle((int(w * p), 0, w, h), fill=wipe_col)
        return out

    if kind == "wavy_curtain":
        # Scalloped dark wave curtain sweeping upward (0:15 Akipoly style!)
        curtain = _hex(theme.get("curtain_color", "#111111"))
        base = cur_img.copy() if a < 0.5 else nxt_img.copy()
        draw = ImageDraw.Draw(base)
        y_center = int(h * (1.15 - a * 1.3))
        amp = max(14, int(h * 0.04))
        pts = [(0, y_center)]
        for x in range(0, w + 16, 16):
            wave = math.sin(x / max(40.0, w / 9.0) + a * 4.0) * amp
            pts.append((x, int(y_center + wave)))
        if a < 0.5:
            pts.extend([(w, h), (0, h)])
        else:
            pts.extend([(w, 0), (0, 0)])
        draw.polygon(pts, fill=curtain)
        return base

    if kind == "slide_left":
        shift = int(w * a)
        combined = Image.new("RGB", (w, h))
        combined.paste(cur_img, (-shift, 0))
        combined.paste(nxt_img, (w - shift, 0))
        return combined

    return Image.blend(cur_img, nxt_img, a)


def render_storyboard_mp4(
    storyboard: Storyboard,
    uploads_dir: Path,
    audio_mix_path: Path,
    out_mp4_path: Path,
    progress_cb: Callable[[int, str], None] | None = None,
) -> Path:
    w, h, fps = storyboard.width, storyboard.height, storyboard.fps
    base = min(w, h)
    theme = storyboard.theme

    fonts = {
        "hero": _load_font(max(36, int(base * 0.145)), weight="black"),
        "headline": _load_font(max(24, int(base * 0.068)), weight="bold"),
        "card_title": _load_font(max(20, int(base * 0.050)), weight="bold"),
        "sub": _load_font(max(15, int(base * 0.034)), weight="reg"),
        "sub_bold": _load_font(max(15, int(base * 0.035)), weight="bold"),
        "small": _load_font(max(12, int(base * 0.023)), weight="reg"),
        "small_bold": _load_font(max(12, int(base * 0.023)), weight="bold"),
        "wm": _load_font(max(14, int(base * 0.028)), weight="bold"),
    }

    paper_bg = _build_paper_backdrop(w, h, theme)
    wipe_bg = _build_wipe_backdrop(w, h, theme)

    logo_img = None
    if storyboard.logo_id:
        lp = uploads_dir / storyboard.logo_id
        if lp.exists():
            try:
                logo_img = Image.open(lp).convert("RGBA")
            except Exception:
                logo_img = None

    image_cache: dict[str, Image.Image] = {}
    for sc in storyboard.scenes:
        if sc.image_id and sc.image_id not in image_cache:
            ip = uploads_dir / sc.image_id
            if ip.exists():
                try:
                    image_cache[sc.image_id] = Image.open(ip).convert("RGB")
                except Exception:
                    pass

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    out_mp4_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_exe,
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        f"{w}x{h}",
        "-pix_fmt",
        "rgb24",
        "-r",
        str(fps),
        "-i",
        "pipe:0",
        "-i",
        str(audio_mix_path),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        "-shortest",
        str(out_mp4_path),
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    total_frames = max(1, int(math.ceil(storyboard.total_duration * fps)))
    trans_dur = 0.34
    scenes = storyboard.scenes

    try:
        for frame_idx in range(total_frames):
            t = frame_idx / float(fps)
            cur_idx = len(scenes) - 1
            for idx, sc in enumerate(scenes):
                if t < sc.start_time + sc.duration:
                    cur_idx = idx
                    break

            sc = scenes[cur_idx]
            local_t = max(0.0, t - sc.start_time)
            img = _render_scene(
                paper_bg, wipe_bg, sc, local_t, theme, storyboard.product_name, logo_img, image_cache, fonts
            )

            if cur_idx < len(scenes) - 1 and sc.transition != "none":
                time_left = (sc.start_time + sc.duration) - t
                if 0.0 <= time_left < trans_dur:
                    alpha = 1.0 - (time_left / trans_dur)
                    nxt = scenes[cur_idx + 1]
                    nxt_img = _render_scene(
                        paper_bg, wipe_bg, nxt, 0.0, theme, storyboard.product_name, logo_img, image_cache, fonts
                    )
                    img = _apply_transition(img, nxt_img, sc.transition, alpha, theme)

            proc.stdin.write(img.tobytes())

            if progress_cb and (frame_idx % max(1, fps // 2) == 0 or frame_idx == total_frames - 1):
                pct = 20 + int((frame_idx + 1) / total_frames * 75)
                progress_cb(min(95, pct), f"Rendering frame {frame_idx + 1}/{total_frames}")

        proc.stdin.close()
        stderr_bytes = proc.stderr.read() if proc.stderr else b""
        rc = proc.wait(timeout=120)
        if rc != 0:
            raise RuntimeError(f"FFmpeg encoding failed ({rc}): {stderr_bytes.decode(errors='ignore')[-500:]}")
    except Exception:
        proc.kill()
        raise

    if progress_cb:
        progress_cb(100, "Complete")
    return out_mp4_path
