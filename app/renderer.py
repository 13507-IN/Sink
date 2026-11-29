from __future__ import annotations

import math
import random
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
FONT_CANDIDATES_MONO = [
    "C:/Windows/Fonts/consolab.ttf",
    "C:/Windows/Fonts/consola.ttf",
    "C:/Windows/Fonts/courbd.ttf",
    "C:/Windows/Fonts/lucon.ttf",
]

_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}


def _load_font(size: int, weight: str = "reg") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    clamped = max(10, int(size))
    key = (weight, clamped)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    pool = (
        FONT_CANDIDATES_BLACK
        if weight == "black"
        else FONT_CANDIDATES_BOLD
        if weight == "bold"
        else FONT_CANDIDATES_MONO
        if weight == "mono"
        else FONT_CANDIDATES_REG
    )
    for path in pool:
        if Path(path).exists():
            try:
                f = ImageFont.truetype(path, size=clamped)
                _FONT_CACHE[key] = f
                return f
            except Exception:
                continue
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def _is_dark_theme(theme: dict) -> bool:
    if "is_dark" in theme:
        return bool(theme["is_dark"])
    return theme.get("id") == "dark_saas"


def _blend_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = _clamp01(t)
    return (
        int(c1[0] * (1.0 - t) + c2[0] * t),
        int(c1[1] * (1.0 - t) + c2[1] * t),
        int(c1[2] * (1.0 - t) + c2[2] * t),
    )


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
    glass: bool = False,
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
    if glass and (x2 - x1) > 12 and (y2 - y1) > 12:
        hi = _blend_rgb(border_color, (255, 255, 255), 0.35)
        draw.line((x1 + radius, y1 + 1, x2 - radius, y1 + 1), fill=hi, width=1)


def _draw_glass_card(
    frame: Image.Image,
    box: tuple[int, int, int, int],
    radius: int,
    fill_rgb: tuple[int, int, int],
    border_rgb: tuple[int, int, int],
    alpha: int = 210,
    border_w: int = 2,
) -> None:
    """Composite a frosted-style translucent card with crisp specular rim onto RGBA-compatible RGB frame."""
    x1, y1, x2, y2 = box
    overlay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    # Soft drop shadow
    od.rounded_rectangle((x1 + 3, y1 + 6, x2 + 3, y2 + 10), radius=radius, fill=(0, 0, 0, 95))
    od.rounded_rectangle(
        (x1, y1, x2, y2),
        radius=radius,
        fill=(*fill_rgb, alpha),
        outline=(*border_rgb, 235) if border_w > 0 else None,
        width=border_w,
    )
    if (x2 - x1) > 16:
        od.line((x1 + radius, y1 + 1, x2 - radius, y1 + 1), fill=(255, 255, 255, 75), width=1)
    comp = Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB")
    frame.paste(comp)


def _draw_glow_ring(
    frame: Image.Image,
    cx: int,
    cy: int,
    base_r: float,
    color_rgb: tuple[int, int, int],
    local_t: float,
    intensity: float = 0.42,
) -> None:
    """Draw a smooth pulsing multi-ring halo glow behind focal elements."""
    if base_r <= 8:
        return
    overlay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    pulse = 1.0 + 0.09 * math.sin(local_t * 3.8)
    for ring_idx, factor in enumerate((1.55, 1.25, 0.98, 0.72)):
        r = int(base_r * factor * pulse)
        a = int(max(4, min(140, intensity * 255 * (0.14 if ring_idx == 0 else 0.20 if ring_idx == 1 else 0.28))))
        od.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*color_rgb, a))
    # Outer crisp animated orbital ring
    orb_r = int(base_r * 1.18 * (1.0 + 0.05 * math.cos(local_t * 3.0)))
    od.ellipse((cx - orb_r, cy - orb_r, cx + orb_r, cy + orb_r), outline=(*color_rgb, int(95 * intensity)), width=2)
    comp = Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB")
    frame.paste(comp)


def _draw_particles(
    frame: Image.Image,
    theme: dict,
    local_t: float,
    density: int = 16,
    seed: int = 42,
    on_wipe: bool = False,
) -> None:
    """Draw deterministic floating ambient particles (dots, micro-rings, diamonds)."""
    w, h = frame.size
    rng = random.Random(seed)
    palette = [_hex(c) for c in theme.get("card_palette", [theme["accent"]])]
    if on_wipe:
        palette = [_hex(theme["surface"]), _hex(theme["wipe_text"]), *palette]

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    base = min(w, h)
    for i in range(density):
        bx = rng.random()
        by = rng.random()
        vx = (rng.random() - 0.5) * 0.035
        vy = -(0.025 + rng.random() * 0.045)
        sz = max(2, int(base * (0.005 + rng.random() * 0.009)))
        kind = i % 3
        col = palette[i % len(palette)]
        alpha = int(55 + 75 * (0.5 + 0.5 * math.sin(local_t * 2.2 + i)))

        px = int(((bx + vx * local_t + 0.015 * math.sin(local_t * 1.6 + i)) % 1.0) * w)
        py = int(((by + vy * local_t) % 1.0) * h)

        if kind == 0:
            od.ellipse((px - sz, py - sz, px + sz, py + sz), fill=(*col, alpha))
        elif kind == 1:
            od.ellipse((px - sz - 1, py - sz - 1, px + sz + 1, py + sz + 1), outline=(*col, alpha), width=2)
        else:
            ang = local_t * 1.4 + i
            pts = [
                (px + math.cos(ang + k * math.pi / 2) * sz * 1.3, py + math.sin(ang + k * math.pi / 2) * sz * 1.3)
                for k in range(4)
            ]
            od.polygon(pts, fill=(*col, alpha))

    comp = Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB")
    frame.paste(comp)


def _build_gradient_mesh_bg(w: int, h: int, theme: dict, local_t: float) -> Image.Image:
    """Fast animated soft gradient mesh using low-res NumPy color field + bicubic upscale."""
    gw, gh = 48, 27
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    nx = xx / max(1, gw - 1)
    ny = yy / max(1, gh - 1)

    c_top = np.array(_hex(theme["bg_top"]), dtype=np.float32)
    c_bot = np.array(_hex(theme["bg_bottom"]), dtype=np.float32)
    c_acc = np.array(_hex(theme["accent"]), dtype=np.float32)
    pal = theme.get("card_palette", [theme["accent"]])
    c_sec = np.array(_hex(theme.get("secondary") or pal[min(1, len(pal) - 1)]), dtype=np.float32)

    base_field = c_top[None, None, :] * (1.0 - ny[:, :, None]) + c_bot[None, None, :] * ny[:, :, None]

    # Moving harmonic color blobs
    bx1 = 0.25 + 0.14 * math.sin(local_t * 0.85)
    by1 = 0.28 + 0.12 * math.cos(local_t * 0.70)
    w1 = np.exp(-((nx - bx1) ** 2 + (ny - by1) ** 2) * 5.2)[:, :, None] * 0.24

    bx2 = 0.78 + 0.12 * math.cos(local_t * 0.65)
    by2 = 0.72 + 0.14 * math.sin(local_t * 0.90)
    w2 = np.exp(-((nx - bx2) ** 2 + (ny - by2) ** 2) * 4.5)[:, :, None] * 0.22

    mesh = np.clip(base_field * (1.0 - w1 - w2) + c_acc[None, None, :] * w1 + c_sec[None, None, :] * w2, 0, 255).astype(np.uint8)
    img = Image.fromarray(mesh, mode="RGB").resize((w, h), Image.Resampling.BICUBIC)
    # Subtle grid accents
    draw = ImageDraw.Draw(img)
    dot = _hex(theme["dot_color"])
    step = max(28, min(w, h) // 18)
    for x in range(step // 2, w, step):
        for y in range(step // 2, h, step):
            draw.ellipse((x - 1, y - 1, x + 1, y + 1), fill=dot)
    return img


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
    ss = 2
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
        cd.rounded_rectangle((ox + sh, oy + sh, ox + bw + sh, oy + bh + sh), radius=int(8 * ss), fill=(*border_rgb, 255))
    cd.rounded_rectangle(
        (ox, oy, ox + bw, oy + bh),
        radius=int(8 * ss),
        fill=(*fill_rgb, 255),
        outline=(*border_rgb, 255),
        width=max(2, 2 * ss),
    )
    cd.text((ox + (bw - tw) // 2 - bb[0], oy + (bh - th) // 2 - bb[1]), text, font=f, fill=(*text_rgb, 255))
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
        draw.ellipse((x - 16, y - 16, x + 16, y + 16), outline=(*accent, 230), width=3)
        draw.ellipse((x - 24, y - 24, x + 24, y + 24), outline=(*accent, 110), width=2)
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


def _draw_browser_shell(
    frame: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    fonts: dict,
) -> tuple[int, int, int, int]:
    """Draw top headline + badge + device mockup (browser, laptop, or phone) and return viewport (vx, vy, vw, vh)."""
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    ink = _hex(theme["text"])
    muted = _hex(theme["muted"])
    surface = _hex(theme["surface"])
    border = _hex(theme["border"])
    bw = theme["border_width"]
    sh = theme["shadow_offset"]
    alt_col = _hex(theme["card_palette"][0])
    device = getattr(sc, "device_frame", "browser") or "browser"

    head_y = int(h * 0.095)
    if sc.headline:
        draw.text((int(w * 0.08), head_y), sc.headline, font=fonts["sub_bold"], fill=ink)
    if sc.badge:
        bf = fonts["small_bold"]
        bb = draw.textbbox((0, 0), sc.badge, font=bf)
        tw_b, th_b = bb[2] - bb[0], bb[3] - bb[1]
        pw = tw_b + 22
        ph = th_b + 12
        px = w - int(w * 0.08) - pw
        _draw_box_with_shadow(draw, (px, head_y - 2, px + pw, head_y - 2 + ph), ph // 2, alt_col, border, 2, max(2, sh - 2), border)
        draw.text((px + (pw - tw_b) // 2 - bb[0], head_y - 2 + (ph - th_b) // 2 - bb[1]), sc.badge, font=bf, fill=_hex(theme["accent_text"]))

    float_y = int((1.0 - _ease_out_cubic(local_t / 0.40)) * h * 0.045)

    if device == "laptop":
        lid_x = int(w * 0.11)
        lid_w = w - 2 * lid_x
        lid_h = int(h * 0.67)
        lid_y = int(h * 0.185) + float_y + int(math.sin(local_t * 2.1) * 2.5)
        bezel = max(10, int(min(w, h) * 0.02))
        # Outer dark aluminum lid
        _draw_box_with_shadow(draw, (lid_x, lid_y, lid_x + lid_w, lid_y + lid_h), 14, (24, 28, 38), (75, 85, 105), 2, max(6, sh), (10, 12, 18))
        # Camera dot & notch
        cam_w = max(36, int(lid_w * 0.09))
        draw.rounded_rectangle((w // 2 - cam_w // 2, lid_y + 2, w // 2 + cam_w // 2, lid_y + bezel), radius=4, fill=(14, 16, 22))
        draw.ellipse((w // 2 - 2, lid_y + 4, w // 2 + 2, lid_y + 8), fill=(56, 189, 248))
        # Metallic base deck lip
        deck_pad = max(18, int(w * 0.045))
        deck_y = lid_y + lid_h + 2
        deck_h = max(12, int(h * 0.026))
        draw.rounded_rectangle((lid_x - deck_pad, deck_y, lid_x + lid_w + deck_pad, deck_y + deck_h), radius=6, fill=(148, 163, 184), outline=(71, 85, 105), width=2)
        draw.rounded_rectangle((w // 2 - 32, deck_y, w // 2 + 32, deck_y + 5), radius=3, fill=(71, 85, 105))
        return lid_x + bezel, lid_y + bezel + 2, lid_w - 2 * bezel, lid_h - 2 * bezel - 2

    if device == "phone":
        ph_h = int(h * 0.75)
        ph_w = min(int(w * 0.78), max(220, int(ph_h * 0.50)))
        ph_x = (w - ph_w) // 2
        ph_y = int(h * 0.18) + float_y
        bezel = max(8, int(ph_w * 0.042))
        _draw_box_with_shadow(draw, (ph_x, ph_y, ph_x + ph_w, ph_y + ph_h), 26, (20, 22, 30), (80, 90, 110), 3, max(6, sh), (10, 12, 16))
        # Dynamic island pill
        isl_w = max(48, int(ph_w * 0.28))
        isl_h = max(12, int(ph_h * 0.032))
        draw.rounded_rectangle((w // 2 - isl_w // 2, ph_y + bezel + 4, w // 2 + isl_w // 2, ph_y + bezel + 4 + isl_h), radius=isl_h // 2, fill=(8, 10, 14))
        vx = ph_x + bezel
        vy = ph_y + bezel + isl_h + 8
        vw = ph_w - 2 * bezel
        vh = ph_h - 2 * bezel - isl_h - 12
        draw.rounded_rectangle((vx, vy, vx + vw, vy + vh), radius=14, fill=surface)
        return vx, vy, vw, vh

    # Default macOS browser shell
    bx = int(w * 0.08)
    by = int(h * 0.19) + float_y
    bw_px = w - 2 * bx
    bh_px = int(h * 0.74)
    _draw_box_with_shadow(draw, (bx, by, bx + bw_px, by + bh_px), 10, surface, border, bw, sh, border, glass=_is_dark_theme(theme))

    bar_h = max(28, int(bh_px * 0.09))
    draw.rounded_rectangle((bx, by, bx + bw_px, by + bar_h), radius=10, fill=_hex(theme["bg_bottom"]), outline=border, width=bw)
    dot_r = max(4, bar_h // 6)
    for di, dcol in enumerate([(239, 68, 68), (250, 204, 21), (34, 197, 94)]):
        dcx = bx + 16 + di * (dot_r * 2 + 8)
        dcy = by + bar_h // 2
        draw.ellipse((dcx - dot_r, dcy - dot_r, dcx + dot_r, dcy + dot_r), fill=dcol)

    uf = fonts["small"]
    ub = draw.textbbox((0, 0), sc.browser_url, font=uf)
    draw.text((bx + (bw_px - (ub[2] - ub[0])) // 2, by + (bar_h - (ub[3] - ub[1])) // 2 - 1), sc.browser_url, font=uf, fill=muted)

    return bx + 10, by + bar_h + 10, bw_px - 20, bh_px - bar_h - 20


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

    sparkle_spots = [
        (0.14, 0.30, card_cols[2 % len(card_cols)]),
        (0.84, 0.24, card_cols[1 % len(card_cols)]),
        (0.18, 0.72, card_cols[0]),
        (0.85, 0.68, surface),
    ]
    for idx, (sx, sy, col) in enumerate(sparkle_spots):
        sp = _ease_out_back((local_t - idx * 0.08) / 0.35)
        pulse = 1.0 + 0.14 * math.sin(local_t * 4.5 + idx)
        _draw_sparkle(draw, int(w * sx), int(h * sy), size=max(6.0, base * 0.038 * sp * pulse), fill=col, outline=border, rot_rad=local_t * 0.8 + idx)

    title_p = _ease_out_back(local_t / 0.42)
    y_shift = int((1.0 - _clamp01(title_p)) * h * 0.05)
    tf = fonts["hero"]
    tb = draw.textbbox((0, 0), sc.headline, font=tf)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    title_y = int(h * 0.29) + y_shift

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
            draw.text((px + (pw - (pb[2] - pb[0])) // 2 - pb[0], cur_y + (ph - (pb[3] - pb[1])) // 2 - pb[1]), pill_txt, font=pf, fill=_hex(theme["text"]))
    else:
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
    tag_col = _hex(theme["card_palette"][1 % len(theme["card_palette"])])

    tag_p = _ease_out_back(local_t / 0.30)
    pad_x = int(w * 0.10)
    top_y = int(h * 0.28)
    if sc.badge and tag_p > 0.05:
        _paste_tilted_sticker(
            frame,
            sc.badge,
            cx=pad_x + int(base * 0.08),
            cy=top_y,
            font_size=max(13, int(base * 0.025)),
            fill_rgb=tag_col,
            text_rgb=ink,
            border_rgb=border,
            shadow_offset=max(2, sh - 1),
            angle_deg=-2.5,
            scale=min(1.0, tag_p),
        )

    hf = fonts["headline"]
    lines = _wrap_text(draw, sc.headline, hf, w - 2 * pad_x)[:3]
    words_total = sum(len(ln.split()) for ln in lines)
    visible_words = int(_clamp01((local_t - 0.15) / 0.90) * (words_total + 1))

    cur_y = top_y + int(h * 0.08)
    count = 0
    for ln in lines:
        shown = []
        for wd in ln.split():
            if count < visible_words:
                shown.append(wd)
            count += 1
        if shown:
            txt = " ".join(shown)
            lb = draw.textbbox((0, 0), txt, font=hf)
            draw.text((pad_x, cur_y), txt, font=hf, fill=ink)
            cur_y += (lb[3] - lb[1]) + int(h * 0.022)

    if sc.highlight:
        st_p = _ease_out_back((local_t - 0.72) / 0.35)
        if st_p > 0.05:
            _paste_tilted_sticker(
                frame,
                sc.highlight,
                cx=w // 2,
                cy=min(int(h * 0.78), cur_y + int(h * 0.07)),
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
        draw.text(((w - (sb[2] - sb[0])) // 2, int(h * 0.86)), sc.subtext, font=sf, fill=muted)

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

    items = sc.items[:4] if sc.items else [{"title": "build", "desc": ""}, {"title": "launch", "desc": ""}, {"title": "grow", "desc": ""}]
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
    vx, vy, vw, vh = _draw_browser_shell(frame, sc, local_t, theme, fonts)
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    base = min(w, h)
    ink = _hex(theme["text"])
    muted = _hex(theme["muted"])
    border = _hex(theme["border"])
    accent = _hex(theme["accent"])
    success = _hex(theme["success"])

    if sc.sim_mode == "screenshot_walkthrough" and sc.image_id and sc.image_id in image_cache:
        src = image_cache[sc.image_id]
        click_t = sc.duration * 0.36
        move_p = _ease_in_out((local_t - 0.3) / max(0.3, click_t - 0.3))
        zoom_p = _ease_in_out((local_t - click_t) / 0.65)
        zoom = 1.0 + 0.42 * zoom_p

        fitted = ImageOps.fit(src, (vw, vh), method=Image.Resampling.BILINEAR)
        if zoom > 1.005:
            zw, zh = int(vw * zoom), int(vh * zoom)
            zoomed = fitted.resize((zw, zh), Image.Resampling.BILINEAR)
            left = max(0, min(zw - vw, int(sc.hotspot_x * zw) - vw // 2))
            top = max(0, min(zh - vh, int(sc.hotspot_y * zh) - vh // 2))
            cropped = zoomed.crop((left, top, left + vw, top + vh))
        else:
            cropped = fitted

        frame.paste(cropped, (vx, vy))
        cur_x = int(vx + vw * (0.85 + (sc.hotspot_x - 0.85) * move_p))
        cur_y = int(vy + vh * (0.85 + (sc.hotspot_y - 0.85) * move_p))
        _draw_cursor(frame, cur_x, cur_y, clicking=abs(local_t - click_t) < 0.14, accent=accent)

        if local_t > click_t + 0.22 and sc.success_text:
            _paste_tilted_sticker(
                frame,
                sc.success_text,
                cx=vx + vw // 2,
                cy=vy + vh - 26,
                font_size=max(13, int(base * 0.025)),
                fill_rgb=success,
                text_rgb=ink,
                border_rgb=border,
                shadow_offset=3,
                angle_deg=-1.0,
                scale=min(1.0, _ease_out_back((local_t - click_t - 0.22) / 0.28)),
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
        my = vy + int(vh * 0.15)
        prog = _ease_out_cubic((local_t - 0.25) / 1.3)
        for i, m in enumerate(metrics):
            mx = vx + i * (mw + gap)
            _draw_box_with_shadow(draw, (mx, my, mx + mw, my + mh), 8, _hex(theme["bg_top"]), border, 2, 3, border)
            lbl = m.get("label") or m.get("title") or f"Metric {i+1}"
            draw.text((mx + 12, my + 14), lbl, font=fonts["small_bold"], fill=muted)
            val = str(m.get("after") or m.get("desc") or f"{int(95 * prog)}%")
            draw.text((mx + 12, my + mh // 2 - 12), val if prog > 0.82 else f"{int(prog * 100)}%", font=fonts["card_title"], fill=ink)
            bar_w = int((mw - 24) * prog)
            draw.rounded_rectangle((mx + 12, my + mh - 24, mx + mw - 12, my + mh - 12), radius=5, fill=_hex(theme["bg_bottom"]))
            if bar_w > 6:
                draw.rounded_rectangle((mx + 12, my + mh - 24, mx + 12 + bar_w, my + mh - 12), radius=5, fill=success if i == 0 else accent)
    else:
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
            status_txt = r.get("after", "READY") if ready else r.get("before", "PENDING")
            s_fill = success if ready else _hex(theme["bg_bottom"])
            sb = draw.textbbox((0, 0), status_txt, font=fonts["small_bold"])
            tw_s, th_s = sb[2] - sb[0], sb[3] - sb[1]
            sw, sh_b = tw_s + 18, th_s + 10
            sx, sy = vx + vw - 22 - sw, ry + (row_h - sh_b) // 2
            draw.rounded_rectangle((sx, sy, sx + sw, sy + sh_b), radius=5, fill=s_fill, outline=border, width=2)
            draw.text((sx + (sw - tw_s) // 2 - sb[0], sy + (sh_b - th_s) // 2 - sb[1]), status_txt, font=fonts["small_bold"], fill=ink)

        btn_t = sc.duration * 0.62
        clicked = local_t >= btn_t
        btn_w, btn_h = min(vw - 40, int(vw * 0.44)), 44
        btn_x, btn_y = vx + (vw - btn_w) // 2, vy + vh - btn_h - 14
        press = 3 if abs(local_t - btn_t) < 0.12 else 0
        _draw_box_with_shadow(
            draw,
            (btn_x + press, btn_y + press, btn_x + btn_w + press, btn_y + btn_h + press),
            8,
            success if clicked else accent,
            border,
            2,
            0 if press else 4,
            border,
        )
        btn_lbl = f"✓ {sc.success_text}" if clicked else sc.button_label
        bb = draw.textbbox((0, 0), btn_lbl, font=fonts["small_bold"])
        draw.text((btn_x + press + (btn_w - (bb[2] - bb[0])) // 2 - bb[0], btn_y + press + (btn_h - (bb[3] - bb[1])) // 2 - bb[1]), btn_lbl, font=fonts["small_bold"], fill=ink if clicked else _hex(theme["accent_text"]))

        move_p = _ease_in_out((local_t - 0.8) / max(0.3, btn_t - 0.8))
        cur_x = int(vx + vw * 0.20 + (btn_x + btn_w * 0.55 - (vx + vw * 0.20)) * move_p)
        cur_y = int(vy + vh * 0.25 + (btn_y + btn_h * 0.55 - (vy + vh * 0.25)) * move_p)
        _draw_cursor(frame, cur_x, cur_y, clicking=abs(local_t - btn_t) < 0.12, accent=accent)

    return frame


def _render_screenshot_scroll(
    paper_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    image_cache: dict[str, Image.Image],
    fonts: dict,
) -> Image.Image:
    """Smooth full-page vertical scroll inside the browser frame."""
    frame = paper_bg.copy()
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    vx, vy, vw, vh = _draw_browser_shell(frame, sc, local_t, theme, fonts)
    accent = _hex(theme["accent"])
    border = _hex(theme["border"])
    ink = _hex(theme["text"])

    src = image_cache.get(sc.image_id) if sc.image_id else None
    if src is not None:
        # Scale width to vw preserving natural aspect ratio
        scaled_h = max(vh, int(src.height * (vw / max(1, src.width))))
        tall = src.resize((vw, scaled_h), Image.Resampling.BILINEAR)
        max_scroll = max(0, scaled_h - vh)
        scroll_p = _ease_in_out((local_t - 0.35) / max(0.5, sc.duration - 0.7))
        y_off = int(max_scroll * scroll_p)
        crop = tall.crop((0, y_off, vw, y_off + vh))
        frame.paste(crop, (vx, vy))

        # Subtle scrollbar thumb on right edge of viewport
        if max_scroll > 10:
            d = ImageDraw.Draw(frame)
            bar_h = max(24, int(vh * (vh / scaled_h)))
            bar_y = vy + int((vh - bar_h) * scroll_p)
            d.rounded_rectangle((vx + vw - 8, bar_y, vx + vw - 3, bar_y + bar_h), radius=3, fill=accent)

        cur_x = int(vx + vw * 0.78)
        cur_y = int(vy + vh * (0.28 + 0.45 * scroll_p))
        _draw_cursor(frame, cur_x, cur_y, clicking=False, accent=accent)

    if sc.subtext and local_t > 0.35:
        _paste_tilted_sticker(
            frame,
            sc.subtext[:38],
            cx=vx + vw // 2,
            cy=vy + vh - 26,
            font_size=max(12, int(min(frame.size) * 0.024)),
            fill_rgb=accent,
            text_rgb=_hex(theme["accent_text"]),
            border_rgb=border,
            shadow_offset=3,
            angle_deg=-1.0,
            scale=min(1.0, _ease_out_back((local_t - 0.35) / 0.3)),
        )
    return frame


def _render_bento_grid(
    paper_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    image_cache: dict[str, Image.Image],
    fonts: dict,
) -> Image.Image:
    """Animated multi-screenshot bento showcase grid."""
    frame = paper_bg.copy()
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    base = min(w, h)
    ink = _hex(theme["text"])
    border = _hex(theme["border"])
    bw = theme["border_width"]
    sh = theme["shadow_offset"]
    surface = _hex(theme["surface"])
    palette = [_hex(c) for c in theme["card_palette"]]

    if sc.headline:
        draw.text((int(w * 0.08), int(h * 0.11)), sc.headline[:52], font=fonts["sub_bold"], fill=ink)

    imgs = [image_cache[i] for i in (sc.image_ids or []) if i in image_cache]
    if not imgs and sc.image_id and sc.image_id in image_cache:
        imgs = [image_cache[sc.image_id]]

    gx, gy = int(w * 0.08), int(h * 0.21)
    gw, gh = int(w * 0.84), int(h * 0.70)
    gap = max(10, int(base * 0.024))

    slots: list[tuple[int, int, int, int]] = []
    if len(imgs) >= 3 and w > h:
        left_w = int(gw * 0.56)
        right_w = gw - left_w - gap
        half_h = (gh - gap) // 2
        slots = [
            (gx, gy, left_w, gh),
            (gx + left_w + gap, gy, right_w, half_h),
            (gx + left_w + gap, gy + half_h + gap, right_w, half_h),
        ]
    elif len(imgs) >= 2:
        if w > h:
            cw = (gw - gap) // 2
            slots = [(gx, gy, cw, gh), (gx + cw + gap, gy, cw, gh)]
        else:
            ch = (gh - gap) // 2
            slots = [(gx, gy, gw, ch), (gx, gy + ch + gap, gw, ch)]
    else:
        slots = [(gx, gy, gw, gh)]

    for idx, (sx, sy, sw, sh_px) in enumerate(slots):
        p = _ease_out_back((local_t - idx * 0.22) / 0.38)
        if p <= 0.04:
            continue
        scale = min(1.02, p)
        cw, ch = max(40, int(sw * scale)), max(40, int(sh_px * scale))
        cx, cy = sx + (sw - cw) // 2, sy + (sh_px - ch) // 2
        _draw_box_with_shadow(draw, (cx, cy, cx + cw, cy + ch), 12, surface, border, bw, sh, border)
        if idx < len(imgs):
            fit = ImageOps.fit(imgs[idx], (max(1, cw - 8), max(1, ch - 8)), method=Image.Resampling.BILINEAR)
            frame.paste(fit, (cx + 4, cy + 4))
        elif idx < len(sc.items):
            draw.rounded_rectangle((cx + 6, cy + 6, cx + cw - 6, cy + ch - 6), radius=8, fill=palette[idx % len(palette)])
            draw.text((cx + 20, cy + ch // 2 - 12), sc.items[idx].get("title", ""), font=fonts["card_title"], fill=ink)

    return frame


def _decode_video_clip_frames(
    video_path: Path,
    start_sec: float,
    end_sec: float,
    target_w: int,
    target_h: int,
    fps: int,
) -> list[Image.Image]:
    """Decode only the active highlight range [start_sec..end_sec] from the recording."""
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    dur = max(0.5, end_sec - start_sec)
    cmd = [
        ff,
        "-ss",
        str(start_sec),
        "-t",
        str(dur),
        "-i",
        str(video_path),
        "-vf",
        f"fps={fps},scale={target_w}:{target_h}:force_original_aspect_ratio=increase,crop={target_w}:{target_h}",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "pipe:1",
    ]
    proc = subprocess.run(cmd, capture_output=True, timeout=60)
    raw = proc.stdout
    frame_bytes = target_w * target_h * 3
    count = len(raw) // frame_bytes
    frames: list[Image.Image] = []
    for i in range(count):
        chunk = raw[i * frame_bytes : (i + 1) * frame_bytes]
        frames.append(Image.frombytes("RGB", (target_w, target_h), chunk))
    return frames


def _render_video_clip(
    paper_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    clip_frames: list[Image.Image],
    fonts: dict,
) -> Image.Image:
    """Wrap an extracted screen-recording clip in a studio frame with smooth Screen-Studio auto-zoom."""
    frame = paper_bg.copy()
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    vx, vy, vw, vh = _draw_browser_shell(frame, sc, local_t, theme, fonts)

    if clip_frames:
        idx = min(len(clip_frames) - 1, max(0, int((local_t / max(0.2, sc.duration)) * len(clip_frames))))
        src = clip_frames[idx]
        # Smoothly zoom in during middle of highlight onto detected motion centroid
        zoom_in = _ease_in_out((local_t - 0.35) / 0.65)
        zoom_out = _ease_in_out((local_t - (sc.duration - 0.6)) / 0.55)
        zoom = 1.0 + 0.36 * max(0.0, zoom_in - zoom_out)
        if zoom > 1.005:
            zw, zh = int(vw * zoom), int(vh * zoom)
            zoomed = src.resize((zw, zh), Image.Resampling.BILINEAR)
            left = max(0, min(zw - vw, int(sc.hotspot_x * zw) - vw // 2))
            top = max(0, min(zh - vh, int(sc.hotspot_y * zh) - vh // 2))
            cropped = zoomed.crop((left, top, left + vw, top + vh))
        else:
            cropped = src.resize((vw, vh), Image.Resampling.BILINEAR)
        frame.paste(cropped, (vx, vy))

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
        _draw_box_with_shadow(draw, (bx + press, by + press, bx + bw_btn + press, by + in_h + press), 8, accent, border, 2, 0 if press else 4, border)
        bb = draw.textbbox((0, 0), sc.button_label, font=fonts["small_bold"])
        draw.text((bx + press + (bw_btn - (bb[2] - bb[0])) // 2 - bb[0], by + press + (in_h - (bb[3] - bb[1])) // 2 - bb[1]), sc.button_label, font=fonts["small_bold"], fill=accent_text)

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
    clip_cache: dict[str, list[Image.Image]],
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
    if sc.kind == "screenshot_scroll":
        return _render_screenshot_scroll(paper_bg, sc, local_t, theme, product_name, logo_img, image_cache, fonts)
    if sc.kind == "bento_grid":
        return _render_bento_grid(paper_bg, sc, local_t, theme, product_name, logo_img, image_cache, fonts)
    if sc.kind == "video_clip":
        return _render_video_clip(paper_bg, sc, local_t, theme, product_name, logo_img, clip_cache.get(sc.id, []), fonts)
    return _render_typing_cta(paper_bg, sc, local_t, theme, product_name, logo_img, fonts)


def _apply_transition(cur_img: Image.Image, nxt_img: Image.Image, kind: str, alpha: float, theme: dict) -> Image.Image:
    w, h = cur_img.size
    a = _ease_in_out(alpha)
    if kind == "color_wipe":
        wipe_col = _hex(theme["wipe_bg"])
        if a < 0.5:
            out = cur_img.copy()
            ImageDraw.Draw(out).rectangle((0, 0, int(w * a * 2.0), h), fill=wipe_col)
            return out
        out = nxt_img.copy()
        ImageDraw.Draw(out).rectangle((int(w * (a - 0.5) * 2.0), 0, w, h), fill=wipe_col)
        return out

    if kind == "wavy_curtain":
        curtain = _hex(theme.get("curtain_color", "#111111"))
        base = cur_img.copy() if a < 0.5 else nxt_img.copy()
        draw = ImageDraw.Draw(base)
        y_center = int(h * (1.15 - a * 1.3))
        amp = max(14, int(h * 0.04))
        pts = [(0, y_center)]
        for x in range(0, w + 16, 16):
            pts.append((x, int(y_center + math.sin(x / max(40.0, w / 9.0) + a * 4.0) * amp)))
        pts.extend([(w, h), (0, h)] if a < 0.5 else [(w, 0), (0, 0)])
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
    clip_cache: dict[str, list[Image.Image]] = {}
    vw_est = max(120, int(w * 0.84) - 20)
    vh_est = max(120, int(h * 0.74) - max(28, int(h * 0.74 * 0.09)) - 20)

    for sc in storyboard.scenes:
        all_ids = list(sc.image_ids or [])
        if sc.image_id:
            all_ids.append(sc.image_id)
        for img_id in all_ids:
            if img_id and img_id not in image_cache:
                ip = uploads_dir / img_id
                if ip.exists():
                    try:
                        image_cache[img_id] = Image.open(ip).convert("RGB")
                    except Exception:
                        pass
        if sc.kind == "video_clip" and sc.video_id:
            vp = uploads_dir / sc.video_id
            if vp.exists():
                clip_cache[sc.id] = _decode_video_clip_frames(vp, sc.clip_start, sc.clip_end, vw_est, vh_est, fps)

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    out_mp4_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_exe,
        "-y",
        "-loglevel",
        "error",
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
                paper_bg, wipe_bg, sc, local_t, theme, storyboard.product_name, logo_img, image_cache, clip_cache, fonts
            )

            if cur_idx < len(scenes) - 1 and sc.transition != "none":
                time_left = (sc.start_time + sc.duration) - t
                if 0.0 <= time_left < trans_dur:
                    alpha = 1.0 - (time_left / trans_dur)
                    nxt = scenes[cur_idx + 1]
                    nxt_img = _render_scene(
                        paper_bg, wipe_bg, nxt, 0.0, theme, storyboard.product_name, logo_img, image_cache, clip_cache, fonts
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
