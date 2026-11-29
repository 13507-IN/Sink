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


def _is_craft_theme(theme: dict) -> bool:
    return bool(theme.get("is_craft") or theme.get("id") == "paper_craft")


def _craft_time(local_t: float, is_craft: bool) -> float:
    """Quantize object timeline to 10fps stop-motion steps in tactile paper craft mode."""
    if not is_craft:
        return local_t
    return math.floor(local_t * 10.0) / 10.0


def _solve_perspective_coeffs(
    dst_pts: list[tuple[float, float]],
    src_pts: list[tuple[float, float]],
) -> tuple[float, ...]:
    """Solve 8-parameter projective homography mapping dst_pts -> src_pts for PIL Image.Transform.PERSPECTIVE."""
    matrix: list[list[float]] = []
    rhs: list[float] = []
    for (x, y), (X, Y) in zip(dst_pts, src_pts):
        matrix.append([x, y, 1.0, 0.0, 0.0, 0.0, -X * x, -X * y])
        rhs.append(X)
        matrix.append([0.0, 0.0, 0.0, x, y, 1.0, -Y * x, -Y * y])
        rhs.append(Y)
    A = np.asarray(matrix, dtype=np.float64)
    B = np.asarray(rhs, dtype=np.float64)
    res = np.linalg.solve(A, B)
    return tuple(float(v) for v in res)


def _project_3d_card(
    frame: Image.Image,
    card_rgba: Image.Image,
    dst_cx: float,
    dst_cy: float,
    yaw_deg: float,
    pitch_deg: float,
    scale_z: float = 1.0,
) -> Callable[[float, float], tuple[int, int]]:
    """
    Project a crisp RGBA card/UI frame into true 3D perspective onto `frame`,
    rendering an angled cast shadow and returning `project_point(nx, ny) -> (sx, sy)`
    so callout pins track the tilted surface accurately.
    """
    W, H = frame.size
    cw, ch = card_rgba.size
    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    cos_y, sin_y = math.cos(yaw), math.sin(yaw)
    cos_p, sin_p = math.cos(pitch), math.sin(pitch)
    focal = max(cw, ch) * 2.25

    def _proj(nx: float, ny: float) -> tuple[float, float]:
        x0 = (nx - 0.5) * cw
        y0 = (ny - 0.5) * ch
        x1 = x0 * cos_y
        z1 = -x0 * sin_y
        y2 = y0 * cos_p - z1 * sin_p
        z2 = y0 * sin_p + z1 * cos_p
        persp = focal / max(focal * 0.35, focal + z2)
        return dst_cx + x1 * persp * scale_z, dst_cy + y2 * persp * scale_z

    dst_quad = [_proj(0.0, 0.0), _proj(1.0, 0.0), _proj(1.0, 1.0), _proj(0.0, 1.0)]
    src_quad = [(0.0, 0.0), (float(cw), 0.0), (float(cw), float(ch)), (0.0, float(ch))]

    # Soft angled cast shadow in Z-space
    sh_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh_layer)
    sd.polygon([(px + 14, py + 24) for px, py in dst_quad], fill=(0, 0, 0, 72))
    sd.polygon([(px + 8, py + 15) for px, py in dst_quad], fill=(0, 0, 0, 56))
    base_rgba = Image.alpha_composite(frame.convert("RGBA"), sh_layer)

    try:
        coeffs = _solve_perspective_coeffs(dst_quad, src_quad)
        warped = card_rgba.transform((W, H), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC)
        comp = Image.alpha_composite(base_rgba, warped).convert("RGB")
        frame.paste(comp)
    except Exception:
        pass

    return lambda nx, ny: (int(_proj(nx, ny)[0]), int(_proj(nx, ny)[1]))


def _draw_tape_strip(
    frame: Image.Image,
    cx: int,
    cy: int,
    angle_deg: float = -28.0,
    length: int = 58,
    thickness: int = 18,
) -> None:
    """Overlay a semi-translucent serrated craft masking tape strip."""
    tw, th = max(24, length), max(10, thickness)
    tape = Image.new("RGBA", (tw + 10, th + 10), (0, 0, 0, 0))
    td = ImageDraw.Draw(tape)
    ox, oy = 5, 5
    pts: list[tuple[float, float]] = [(ox, oy)]
    pts.append((ox + tw, oy))
    # Right serrated edge
    for step in range(1, 5):
        px = ox + tw - (2 if step % 2 == 1 else 0)
        py = oy + step * (th / 4.0)
        pts.append((px, py))
    pts.append((ox, oy + th))
    # Left serrated edge
    for step in range(3, 0, -1):
        px = ox + (2 if step % 2 == 1 else 0)
        py = oy + step * (th / 4.0)
        pts.append((px, py))
    td.polygon(pts, fill=(246, 232, 192, 212), outline=(196, 178, 134, 210))
    td.line((ox + 5, oy + th // 2, ox + tw - 5, oy + th // 2), fill=(255, 248, 224, 90), width=2)
    rot = tape.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
    frame.paste(rot, (cx - rot.width // 2, cy - rot.height // 2), rot)


def _draw_torn_box(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    fill: tuple[int, int, int],
    border: tuple[int, int, int],
    shadow_offset: int,
    seed: int = 1,
) -> None:
    """Draw a hand-cut / deckled-edge paper cutout box with solid ink shadow."""
    x1, y1, x2, y2 = box
    rng = random.Random(seed)
    pts: list[tuple[float, float]] = []
    segs = 10
    for i in range(segs + 1):
        t = i / segs
        pts.append((x1 + (x2 - x1) * t, y1 + (rng.uniform(-2.2, 2.2) if 0 < i < segs else 0)))
    for i in range(1, segs + 1):
        t = i / segs
        pts.append((x2 + (rng.uniform(-2.2, 2.2) if i < segs else 0), y1 + (y2 - y1) * t))
    for i in range(1, segs + 1):
        t = i / segs
        pts.append((x2 - (x2 - x1) * t, y2 + (rng.uniform(-2.2, 2.2) if i < segs else 0)))
    for i in range(1, segs):
        t = i / segs
        pts.append((x1 + (rng.uniform(-2.2, 2.2)), y2 - (y2 - y1) * t))

    if shadow_offset > 0:
        draw.polygon([(px + shadow_offset, py + shadow_offset) for px, py in pts], fill=border)
    draw.polygon(pts, fill=fill, outline=border)


def _build_craft_backdrop(w: int, h: int, theme: dict) -> Image.Image:
    """Build recycled kraft/cardboard fiber grain + subtle ribbed paper backdrop once per render."""
    top = np.array(_hex(theme["bg_top"], (236, 224, 198)), dtype=np.float32)
    bot = np.array(_hex(theme["bg_bottom"], (218, 200, 168)), dtype=np.float32)
    t = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
    arr = np.broadcast_to(top * (1.0 - t) + bot * t, (h, w, 3)).copy()

    rng = np.random.default_rng(123)
    # Cardboard subtle corrugation flutes + recycled fiber speckle
    yy = np.arange(h, dtype=np.float32)[:, None]
    ribs = np.sin(yy * (2.0 * math.pi / 18.0))[:, :, None] * 4.5
    grain = rng.normal(0.0, 5.5, (h, w, 1)).astype(np.float32)
    # Faint warm edge vignette
    ny = (np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None] ** 2)
    nx = (np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :] ** 2)
    vig = ((nx + ny) * 9.0)[:, :, None]

    arr = np.clip(arr + ribs + grain - vig, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img)
    dot = _hex(theme["dot_color"], (170, 152, 120))
    for _ in range(max(45, (w * h) // 14000)):
        fx = int(rng.integers(0, w))
        fy = int(rng.integers(0, h))
        fl = int(rng.integers(3, 9))
        draw.line((fx, fy, fx + fl, fy + int(rng.integers(-2, 3))), fill=dot, width=1)
    return img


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


def _draw_check_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: float, color: tuple[int, int, int], width: int = 3) -> None:
    s = size * 0.45
    pts = [(cx - s * 0.9, cy + s * 0.05), (cx - s * 0.15, cy + s * 0.78), (cx + s * 1.0, cy - s * 0.68)]
    draw.line(pts, fill=color, width=max(2, int(width)), joint="curve")


def _draw_cross_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: float, color: tuple[int, int, int], width: int = 3) -> None:
    s = size * 0.36
    draw.line((cx - s, cy - s, cx + s, cy + s), fill=color, width=max(2, int(width)))
    draw.line((cx - s, cy + s, cx + s, cy - s), fill=color, width=max(2, int(width)))


def _draw_star_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: float, fill: tuple[int, int, int]) -> None:
    pts: list[tuple[float, float]] = []
    for i in range(10):
        ang = -math.pi / 2.0 + i * (math.pi / 5.0)
        r = radius if i % 2 == 0 else radius * 0.44
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    draw.polygon(pts, fill=fill)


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
    if _is_craft_theme(theme):
        return _build_craft_backdrop(w, h, theme)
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


def _scene_bg(paper_bg: Image.Image, theme: dict, local_t: float) -> Image.Image:
    if _is_dark_theme(theme):
        w, h = paper_bg.size
        return _build_gradient_mesh_bg(w, h, theme, local_t)
    return paper_bg.copy()


def _render_brand_wipe(
    wipe_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    logo_img: Image.Image | None,
    fonts: dict,
) -> Image.Image:
    frame = wipe_bg.copy()
    w, h = frame.size
    base = min(w, h)
    ink = _hex(theme["wipe_text"])
    surface = _hex(theme["surface"])
    border = _hex(theme["border"])
    sh = theme["shadow_offset"]
    card_cols = [_hex(c) for c in theme["card_palette"]]

    # Pulsing halo glow behind center hero + ambient particles
    _draw_glow_ring(frame, w // 2, int(h * 0.36), base * 0.24, surface, local_t, intensity=0.38)
    _draw_particles(frame, theme, local_t, density=14, seed=11, on_wipe=True)

    draw = ImageDraw.Draw(frame)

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
    frame = _scene_bg(paper_bg, theme, local_t)
    _draw_particles(frame, theme, local_t, density=12, seed=23)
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
    top_y = int(h * 0.27)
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
    total_chars = sum(len(ln) for ln in lines)
    cur_y = top_y + int(h * 0.085)

    # Character-by-character spring reveal for punchy headlines, word reveal fallback for longer copy
    if 0 < total_chars <= 56:
        char_idx = 0
        line_h = int(base * 0.082)
        for ln in lines:
            for ci, ch in enumerate(ln):
                ch_delay = 0.12 + (char_idx / max(1, total_chars)) * 0.65
                ch_p = _ease_out_back((local_t - ch_delay) / 0.20)
                if ch_p > 0.04 and ch != " ":
                    cx_pos = pad_x + int(draw.textlength(ln[:ci], font=hf))
                    y_bounce = int((1.0 - min(1.08, ch_p)) * base * 0.032)
                    draw.text((cx_pos, cur_y + y_bounce), ch, font=hf, fill=ink)
                char_idx += 1
            cur_y += line_h
    else:
        words_total = sum(len(ln.split()) for ln in lines)
        visible_words = int(_clamp01((local_t - 0.15) / 0.90) * (words_total + 1))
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
    frame = _scene_bg(paper_bg, theme, local_t)
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    base = min(w, h)

    ink = _hex(theme["text"])
    border = _hex(theme["border"])
    bw = theme["border_width"]
    sh = theme["shadow_offset"]
    palette = [_hex(c) for c in theme["card_palette"]]
    is_dark = _is_dark_theme(theme)
    is_craft = _is_craft_theme(theme)
    t_anim = _craft_time(local_t, is_craft)

    items = sc.items[:4] if sc.items else [{"title": "build", "desc": ""}, {"title": "launch", "desc": ""}, {"title": "grow", "desc": ""}]
    n = len(items)
    is_landscape = w > h

    if is_landscape:
        gap = int(w * 0.025)
        margin_x = int(w * 0.08)
        card_w = (w - 2 * margin_x - gap * (n - 1)) // n
        card_h = int(h * 0.31)
        base_y = int(h * 0.27)
        for i, it in enumerate(items):
            p = _ease_out_back((t_anim - (0.18 + i * 0.32)) / 0.34)
            if p <= 0.02:
                continue
            s = min(1.04, p)
            cw, ch = int(card_w * s), int(card_h * s)
            cx = margin_x + i * (card_w + gap) + (card_w - cw) // 2
            cy = base_y + (card_h - ch) // 2
            if is_craft:
                _draw_torn_box(draw, (cx, cy, cx + cw, cy + ch), palette[i % len(palette)], border, max(4, sh), seed=10 + i)
                _draw_tape_strip(frame, cx + cw // 2, cy - 2, angle_deg=-4.0 + i * 3.0, length=max(36, cw // 4), thickness=14)
                draw = ImageDraw.Draw(frame)
            else:
                _draw_box_with_shadow(draw, (cx, cy, cx + cw, cy + ch), 12, palette[i % len(palette)], border, bw, sh, border, glass=is_dark)
            title = it.get("title", "")
            tf = fonts["card_title"]
            tb = draw.textbbox((0, 0), title, font=tf)
            title_col = _hex(theme["accent_text"]) if (i == 0 and palette[0] == _hex(theme["accent"])) else ink
            draw.text((cx + (cw - (tb[2] - tb[0])) // 2, cy + ch // 2 - (tb[3] - tb[1]) // 2 - (10 if it.get("desc") else 0)), title, font=tf, fill=title_col)
            if it.get("desc"):
                df = fonts["small"]
                d_lines = _wrap_text(draw, it["desc"], df, cw - 20)[:2]
                dy = cy + ch // 2 + 12
                for dl in d_lines:
                    db = draw.textbbox((0, 0), dl, font=df)
                    draw.text((cx + (cw - (db[2] - db[0])) // 2, dy), dl, font=df, fill=title_col)
                    dy += (db[3] - db[1]) + 4
        stamp_y = base_y + card_h + int(h * 0.14)
    else:
        margin_x = int(w * 0.10)
        card_w = w - 2 * margin_x
        card_h = int(h * 0.13)
        gap = int(h * 0.025)
        start_y = int(h * 0.22)
        for i, it in enumerate(items):
            p = _ease_out_back((t_anim - (0.18 + i * 0.32)) / 0.34)
            if p <= 0.02:
                continue
            s = min(1.04, p)
            cw, ch = int(card_w * s), int(card_h * s)
            cx = margin_x + (card_w - cw) // 2
            cy = start_y + i * (card_h + gap) + (card_h - ch) // 2
            if is_craft:
                _draw_torn_box(draw, (cx, cy, cx + cw, cy + ch), palette[i % len(palette)], border, max(4, sh), seed=30 + i)
            else:
                _draw_box_with_shadow(draw, (cx, cy, cx + cw, cy + ch), 12, palette[i % len(palette)], border, bw, sh, border, glass=is_dark)
            title = it.get("title", "")
            tf = fonts["card_title"]
            tb = draw.textbbox((0, 0), title, font=tf)
            draw.text((cx + int(w * 0.05), cy + (ch - (tb[3] - tb[1])) // 2), title, font=tf, fill=ink)
        stamp_y = start_y + n * (card_h + gap) + int(h * 0.07)

    if sc.stamp:
        st_p = _ease_out_back((t_anim - (0.35 + n * 0.32)) / 0.35)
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
    frame = _scene_bg(paper_bg, theme, local_t)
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
    is_dark = _is_dark_theme(theme)

    if sc.sim_mode == "screenshot_walkthrough" and sc.image_id and sc.image_id in image_cache:
        src = image_cache[sc.image_id]
        click_t = sc.duration * 0.36
        move_p = _ease_in_out((local_t - 0.3) / max(0.3, click_t - 0.3))
        zoom_p = _ease_in_out((local_t - click_t) / 0.65)
        # Continuous subtle camera drift after zooming into hotspot
        post_drift = _clamp01((local_t - click_t - 0.65) / max(0.5, sc.duration - click_t - 0.65))
        drift_x = 0.04 * math.sin(post_drift * math.pi)
        zoom = 1.0 + 0.42 * zoom_p + 0.05 * post_drift

        fitted = ImageOps.fit(src, (vw, vh), method=Image.Resampling.BILINEAR)
        if zoom > 1.005:
            zw, zh = int(vw * zoom), int(vh * zoom)
            zoomed = fitted.resize((zw, zh), Image.Resampling.BILINEAR)
            hx = min(0.85, max(0.15, sc.hotspot_x + drift_x))
            left = max(0, min(zw - vw, int(hx * zw) - vw // 2))
            top = max(0, min(zh - vh, int(sc.hotspot_y * zh) - vh // 2))
            cropped = zoomed.crop((left, top, left + vw, top + vh))
        else:
            cropped = fitted

        frame.paste(cropped, (vx, vy))
        if _is_craft_theme(theme):
            _draw_tape_strip(frame, vx + 14, vy + 4, angle_deg=-26.0, length=46, thickness=14)
            _draw_tape_strip(frame, vx + vw - 14, vy + 4, angle_deg=26.0, length=46, thickness=14)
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
            _draw_box_with_shadow(draw, (mx, my, mx + mw, my + mh), 8, _hex(theme["bg_top"]), border, 2, 3, border, glass=is_dark)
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
            _draw_box_with_shadow(draw, (vx + 10, ry, vx + vw - 10, ry + row_h), 8, _hex(theme["bg_top"]), border, 2, 2, border, glass=is_dark)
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
        btn_lbl = sc.success_text if clicked else sc.button_label
        bb = draw.textbbox((0, 0), btn_lbl, font=fonts["small_bold"])
        tw_b = bb[2] - bb[0]
        off_chk = 16 if clicked else 0
        tx = btn_x + press + (btn_w - tw_b) // 2 + (8 if clicked else 0) - bb[0]
        ty = btn_y + press + (btn_h - (bb[3] - bb[1])) // 2 - bb[1]
        if clicked:
            _draw_check_icon(draw, int(btn_x + press + (btn_w - tw_b) // 2 - 4), int(btn_y + press + btn_h // 2), 14, ink, width=3)
        draw.text((tx, ty), btn_lbl, font=fonts["small_bold"], fill=ink if clicked else _hex(theme["accent_text"]))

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
    """Multi-point Ken Burns 2.0 full-page scroll (zoom breath + horizontal pan + vertical scroll)."""
    frame = _scene_bg(paper_bg, theme, local_t)
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    vx, vy, vw, vh = _draw_browser_shell(frame, sc, local_t, theme, fonts)
    accent = _hex(theme["accent"])
    border = _hex(theme["border"])

    src = image_cache.get(sc.image_id) if sc.image_id else None
    if src is not None:
        scroll_p = _ease_in_out((local_t - 0.35) / max(0.5, sc.duration - 0.7))
        # Subtle multi-point Ken Burns zoom + pan during scroll
        zoom = 1.0 + 0.11 * math.sin(scroll_p * math.pi)
        zw = max(vw, int(vw * zoom))
        scaled_h = max(vh, int(src.height * (zw / max(1, src.width))))
        tall = src.resize((zw, scaled_h), Image.Resampling.BILINEAR)
        max_scroll = max(0, scaled_h - vh)
        max_pan_x = max(0, zw - vw)
        pan_x = int(max_pan_x * (0.5 + 0.45 * math.sin(scroll_p * 2.0 * math.pi)))
        y_off = int(max_scroll * scroll_p)
        crop = tall.crop((pan_x, y_off, pan_x + vw, y_off + vh))
        frame.paste(crop, (vx, vy))

        if max_scroll > 10:
            d = ImageDraw.Draw(frame)
            bar_h = max(24, int(vh * (vh / scaled_h)))
            bar_y = vy + int((vh - bar_h) * scroll_p)
            d.rounded_rectangle((vx + vw - 8, bar_y, vx + vw - 3, bar_y + bar_h), radius=3, fill=accent)

        cur_x = int(vx + vw * (0.76 - 0.08 * math.sin(scroll_p * math.pi)))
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
    frame = _scene_bg(paper_bg, theme, local_t)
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
    is_dark = _is_dark_theme(theme)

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
        t_bento = _craft_time(local_t, _is_craft_theme(theme))
        p = _ease_out_back((t_bento - idx * 0.22) / 0.38)
        if p <= 0.04:
            continue
        scale = min(1.02, p)
        cw, ch = max(40, int(sw * scale)), max(40, int(sh_px * scale))
        cx, cy = sx + (sw - cw) // 2, sy + (sh_px - ch) // 2
        if _is_craft_theme(theme):
            _draw_torn_box(draw, (cx, cy, cx + cw, cy + ch), surface, border, max(4, sh), seed=40 + idx)
        else:
            _draw_box_with_shadow(draw, (cx, cy, cx + cw, cy + ch), 12, surface, border, bw, sh, border, glass=is_dark)
        if idx < len(imgs):
            fit = ImageOps.fit(imgs[idx], (max(1, cw - 8), max(1, ch - 8)), method=Image.Resampling.BILINEAR)
            frame.paste(fit, (cx + 4, cy + 4))
        elif idx < len(sc.items):
            draw.rounded_rectangle((cx + 6, cy + 6, cx + cw - 6, cy + ch - 6), radius=8, fill=palette[idx % len(palette)])
            draw.text((cx + 20, cy + ch // 2 - 12), sc.items[idx].get("title", ""), font=fonts["card_title"], fill=ink)
        if _is_craft_theme(theme):
            _draw_tape_strip(frame, cx + 22, cy + 4, angle_deg=-26.0, length=44, thickness=14)
            draw = ImageDraw.Draw(frame)

    return frame


def _render_feature_ticker(
    paper_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    fonts: dict,
) -> Image.Image:
    """Dual opposite-scrolling feature pill marquee paired with bold centerpiece headline."""
    frame = _scene_bg(paper_bg, theme, local_t)
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    base = min(w, h)
    ink = _hex(theme["text"])
    border = _hex(theme["border"])
    bw = theme["border_width"]
    sh = theme["shadow_offset"]
    palette = [_hex(c) for c in theme["card_palette"]]
    accent = _hex(theme["accent"])
    accent_text = _hex(theme["accent_text"])
    is_dark = _is_dark_theme(theme)

    if sc.badge:
        _paste_tilted_sticker(
            frame,
            sc.badge,
            cx=w // 2,
            cy=int(h * 0.19),
            font_size=max(13, int(base * 0.026)),
            fill_rgb=accent,
            text_rgb=accent_text,
            border_rgb=border,
            shadow_offset=max(2, sh),
            angle_deg=-1.8,
            scale=min(1.0, _ease_out_back(local_t / 0.30)),
        )

    hf = fonts["headline"]
    head = sc.headline or "Built for speed, scale & craft"
    lines = _wrap_text(draw, head, hf, int(w * 0.82))[:2]
    cy = int(h * 0.27)
    for ln in lines:
        lb = draw.textbbox((0, 0), ln, font=hf)
        lw, lh = lb[2] - lb[0], lb[3] - lb[1]
        draw.text(((w - lw) // 2, cy), ln, font=hf, fill=ink)
        cy += lh + int(h * 0.02)

    raw_pills = [it.get("title") or it.get("label") or "" for it in sc.items if it.get("title") or it.get("label")]
    if len(raw_pills) < 4:
        raw_pills.extend(["Zero Setup", "Real-Time Sync", "Fast Export", "Auto Palette", "No Templates"])
    pills = raw_pills[:6]

    pf = fonts["sub_bold"]
    pill_h = max(38, int(base * 0.075))
    pad_l = max(34, int(base * 0.060))
    pad_r = max(20, int(base * 0.036))
    gap = max(14, int(base * 0.026))
    widths = []
    for txt in pills:
        bb = draw.textbbox((0, 0), txt, font=pf)
        widths.append((txt, (bb[2] - bb[0]) + pad_l + pad_r, bb[3] - bb[1], bb[0], bb[1]))
    cycle_w = sum(pw + gap for _, pw, _, _, _ in widths)

    for row_idx, (ry, direction) in enumerate([(int(h * 0.56), -1.0), (int(h * 0.72), 1.0)]):
        speed = w * 0.19
        shift = (local_t * speed * direction) % max(1, cycle_w)
        x = -cycle_w + shift if direction > 0 else -shift
        while x < w + cycle_w:
            cur_x = x
            for p_idx, (txt, pw, th, b0, b1) in enumerate(widths):
                if cur_x + pw > -20 and cur_x < w + 20:
                    col = palette[(p_idx + row_idx) % len(palette)]
                    _draw_box_with_shadow(draw, (int(cur_x), ry, int(cur_x + pw), ry + pill_h), pill_h // 2, col, border, bw, max(2, sh - 1), border, glass=is_dark)
                    t_col = accent_text if col == accent else ink
                    draw.ellipse((int(cur_x + 15), ry + pill_h // 2 - 4, int(cur_x + 23), ry + pill_h // 2 + 4), fill=t_col)
                    draw.text((int(cur_x + pad_l - b0), ry + (pill_h - th) // 2 - b1), txt, font=pf, fill=t_col)
                cur_x += pw + gap
            x += cycle_w

    return frame


def _render_split_compare(
    paper_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    image_cache: dict[str, Image.Image],
    fonts: dict,
) -> Image.Image:
    """Before vs After animated split-screen with sweeping vertical divider and handle."""
    frame = _scene_bg(paper_bg, theme, local_t)
    w, h = frame.size
    base = min(w, h)
    ink = _hex(theme["text"])
    muted = _hex(theme["muted"])
    border = _hex(theme["border"])
    accent = _hex(theme["accent"])
    accent_text = _hex(theme["accent_text"])
    surface = _hex(theme["surface"])
    success = _hex(theme["success"])

    # Sweep curve: reveals full After (left=20%) then settles around 42% split
    sweep = _ease_in_out((local_t - 0.35) / max(0.6, sc.duration * 0.55))
    split_x = int(w * (0.78 - 0.36 * sweep))

    # Build Left ("BEFORE") & Right ("AFTER") full layers, then stitch at split_x
    left_layer = frame.copy()
    ld = ImageDraw.Draw(left_layer)
    bx, by, bw_p, bh_p = int(w * 0.06), int(h * 0.19), int(w * 0.88), int(h * 0.72)
    old_bg = (34, 24, 30) if _is_dark_theme(theme) else (243, 232, 232)
    ld.rounded_rectangle((bx, by, bx + bw_p, by + bh_p), radius=14, fill=old_bg, outline=(180, 90, 95), width=2)
    ld.text((bx + 26, by + 24), "BEFORE · MANUAL WORKFLOW", font=fonts["small_bold"], fill=(239, 68, 68))
    pain_items = sc.items[:3] if sc.items else [
        {"title": "Slow manual edits"},
        {"title": "Static slide templates"},
        {"title": "Hours wasted formatting"},
    ]
    for i, it in enumerate(pain_items):
        ry = by + 72 + i * max(52, int(bh_p * 0.22))
        lbl = it.get("before") or it.get("title") or f"Bottleneck {i+1}"
        ld.rounded_rectangle((bx + 26, ry, bx + int(bw_p * 0.65), ry + 42), radius=8, fill=surface, outline=border, width=1)
        _draw_cross_icon(ld, bx + 46, ry + 21, 14, (239, 68, 68), width=3)
        ld.text((bx + 66, ry + 11), lbl, font=fonts["sub"], fill=muted)

    right_layer = frame.copy()
    rd = ImageDraw.Draw(right_layer)
    after_bg = _blend_rgb(surface, accent, 0.14)
    rd.rounded_rectangle((bx, by, bx + bw_p, by + bh_p), radius=14, fill=after_bg, outline=accent, width=3)
    rd.text((bx + bw_p - 250, by + 24), f"WITH {product_name.upper()}", font=fonts["small_bold"], fill=accent)
    src = image_cache.get(sc.image_id) if sc.image_id else None
    if src is not None:
        iw, ih = bw_p - 40, bh_p - 76
        fit = ImageOps.fit(src, (max(40, iw), max(40, ih)), method=Image.Resampling.BILINEAR)
        right_layer.paste(fit, (bx + 20, by + 56))
    else:
        for i, it in enumerate(pain_items):
            ry = by + 72 + i * max(52, int(bh_p * 0.22))
            lbl = it.get("after") or it.get("title") or f"Automated step {i+1}"
            rd.rounded_rectangle((bx + int(bw_p * 0.35), ry, bx + bw_p - 26, ry + 42), radius=8, fill=surface, outline=success, width=2)
            _draw_check_icon(rd, bx + int(bw_p * 0.35) + 22, ry + 21, 14, success, width=3)
            rd.text((bx + int(bw_p * 0.35) + 42, ry + 11), lbl, font=fonts["sub_bold"], fill=ink)

    out = left_layer.copy()
    out.paste(right_layer.crop((split_x, 0, w, h)), (split_x, 0))
    _draw_watermark(out, product_name, logo_img, theme, fonts["wm"])

    od = ImageDraw.Draw(out)
    if sc.headline:
        od.text((int(w * 0.08), int(h * 0.10)), sc.headline[:52], font=fonts["sub_bold"], fill=ink)

    # Vertical glowing divider bar + diamond slider knob
    od.line((split_x, int(h * 0.17), split_x, int(h * 0.93)), fill=accent, width=4)
    kr = max(14, int(base * 0.032))
    ky = int(h * 0.55)
    od.polygon([(split_x, ky - kr), (split_x + kr, ky), (split_x, ky + kr), (split_x - kr, ky)], fill=accent, outline=border)
    od.ellipse((split_x - 4, ky - 4, split_x + 4, ky + 4), fill=accent_text)
    return out


def _render_logo_parade(
    paper_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    fonts: dict,
) -> Image.Image:
    """Animated social proof / ecosystem badge grid with vector geometric marks & rating bar."""
    frame = _scene_bg(paper_bg, theme, local_t)
    _draw_glow_ring(frame, frame.width // 2, int(frame.height * 0.52), min(frame.size) * 0.30, _hex(theme["accent"]), local_t, intensity=0.22)
    _draw_particles(frame, theme, local_t, density=10, seed=77)
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    base = min(w, h)
    ink = _hex(theme["text"])
    muted = _hex(theme["muted"])
    border = _hex(theme["border"])
    surface = _hex(theme["surface"])
    accent = _hex(theme["accent"])
    bw = theme["border_width"]
    sh = theme["shadow_offset"]
    palette = [_hex(c) for c in theme["card_palette"]]
    is_dark = _is_dark_theme(theme)

    head = sc.headline or "Built for modern product teams"
    hf = fonts["sub_bold"]
    hb = draw.textbbox((0, 0), head, font=hf)
    draw.text(((w - (hb[2] - hb[0])) // 2, int(h * 0.11)), head, font=hf, fill=ink)

    brands = sc.items[:6] if sc.items else [
        {"title": "Vercel"},
        {"title": "Linear"},
        {"title": "Stripe"},
        {"title": "Raycast"},
        {"title": "Figma"},
        {"title": "Notion"},
    ]
    while len(brands) < 6:
        brands.append({"title": ["Cloud", "Pulse", "Stack", "Forge", "Orbit", "Scale"][len(brands) % 6]})

    cols = 3 if w > h else 2
    rows = 2 if w > h else 3
    gx, gy = int(w * 0.10), int(h * 0.23)
    gw, gh = int(w * 0.80), int(h * 0.50)
    gap = max(12, int(base * 0.025))
    cw = (gw - gap * (cols - 1)) // cols
    ch = (gh - gap * (rows - 1)) // rows

    for idx, br in enumerate(brands[:6]):
        r_i, c_i = divmod(idx, cols)
        p = _ease_out_back((local_t - 0.12 - idx * 0.11) / 0.32)
        if p <= 0.05:
            continue
        sc_p = min(1.03, p)
        bw_c, bh_c = max(40, int(cw * sc_p)), max(36, int(ch * sc_p))
        cx = gx + c_i * (cw + gap) + (cw - bw_c) // 2
        cy = gy + r_i * (ch + gap) + (ch - bh_c) // 2
        _draw_box_with_shadow(draw, (cx, cy, cx + bw_c, cy + bh_c), 12, surface, border, bw, sh, border, glass=is_dark)

        # Procedural clean emblem icon
        icx = cx + max(24, int(bw_c * 0.22))
        icy = cy + bh_c // 2
        ir = max(11, int(min(bw_c, bh_c) * 0.22))
        ecol = palette[idx % len(palette)]
        shape_kind = idx % 3
        if shape_kind == 0:
            draw.ellipse((icx - ir, icy - ir, icx + ir, icy + ir), fill=ecol, outline=border, width=2)
            draw.ellipse((icx - ir // 2, icy - ir // 2, icx + ir // 2, icy + ir // 2), fill=surface)
        elif shape_kind == 1:
            draw.polygon([(icx, icy - ir), (icx + ir, icy), (icx, icy + ir), (icx - ir, icy)], fill=ecol, outline=border)
        else:
            draw.rounded_rectangle((icx - ir, icy - ir, icx + ir, icy + ir), radius=5, fill=ecol, outline=border, width=2)

        lbl = (br.get("title") or br.get("label") or "Partner")[:16]
        draw.text((icx + ir + 12, icy - 11), lbl, font=fonts["sub_bold"], fill=ink)

    # Bottom social proof star rating strip (with crisp vector stars)
    star_p = _ease_out_back((local_t - 0.55) / 0.32)
    if star_p > 0.05:
        badge_txt = (sc.subtext or f"4.9/5 rated by {product_name} teams").replace("★", "").strip()
        for si in range(5):
            sx = w // 2 + (si - 2) * max(20, int(base * 0.044))
            _draw_star_icon(draw, sx, int(h * 0.785), radius=max(7, int(base * 0.016)) * min(1.0, star_p), fill=(250, 204, 21))
        _paste_tilted_sticker(
            frame,
            badge_txt,
            cx=w // 2,
            cy=int(h * 0.86),
            font_size=max(13, int(base * 0.026)),
            fill_rgb=accent,
            text_rgb=_hex(theme["accent_text"]),
            border_rgb=border,
            shadow_offset=max(3, sh),
            angle_deg=-1.0,
            scale=min(1.02, star_p),
        )
    return frame


def _render_code_snippet(
    paper_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    fonts: dict,
) -> Image.Image:
    """Syntax-highlighted IDE/terminal snippet with line-by-line reveal & Copy button click."""
    frame = _scene_bg(paper_bg, theme, local_t)
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    draw = ImageDraw.Draw(frame)
    w, h = frame.size
    base = min(w, h)
    ink = _hex(theme["text"])
    border = _hex(theme["border"])
    accent = _hex(theme["accent"])
    accent_text = _hex(theme["accent_text"])
    success = _hex(theme["success"])
    sh = theme["shadow_offset"]

    if sc.headline:
        draw.text((int(w * 0.08), int(h * 0.10)), sc.headline[:54], font=fonts["sub_bold"], fill=ink)

    ix, iy = int(w * 0.08), int(h * 0.19)
    iw, ih = int(w * 0.84), int(h * 0.72)
    # Dark IDE canvas always ensures crisp syntax readability
    _draw_box_with_shadow(draw, (ix, iy, ix + iw, iy + ih), 12, (15, 20, 32), (51, 65, 85), 2, max(4, sh), (10, 12, 18), glass=True)

    bar_h = max(30, int(ih * 0.11))
    draw.rounded_rectangle((ix, iy, ix + iw, iy + bar_h), radius=12, fill=(24, 31, 48), outline=(51, 65, 85), width=2)
    for di, dcol in enumerate([(239, 68, 68), (250, 204, 21), (34, 197, 94)]):
        draw.ellipse((ix + 16 + di * 16, iy + bar_h // 2 - 4, ix + 24 + di * 16, iy + bar_h // 2 + 4), fill=dcol)
    tab_lbl = sc.browser_url or f"{product_name.lower().replace(' ', '-')}.ts"
    draw.text((ix + 76, iy + bar_h // 2 - 9), tab_lbl, font=fonts["small_bold"], fill=(203, 213, 225))

    # Copy button in IDE header
    copy_t = sc.duration * 0.68
    copied = local_t >= copy_t + 0.12
    cb_w, cb_h = max(84, int(iw * 0.14)), max(22, bar_h - 10)
    cb_x, cb_y = ix + iw - cb_w - 14, iy + (bar_h - cb_h) // 2
    draw.rounded_rectangle((cb_x, cb_y, cb_x + cb_w, cb_y + cb_h), radius=6, fill=success if copied else accent)
    c_lbl = "Copied" if copied else "Copy"
    cbb = draw.textbbox((0, 0), c_lbl, font=fonts["small_bold"])
    txt_off_x = -8 if copied else 0
    draw.text((cb_x + (cb_w - (cbb[2] - cbb[0])) // 2 + txt_off_x - cbb[0], cb_y + (cb_h - (cbb[3] - cbb[1])) // 2 - cbb[1]), c_lbl, font=fonts["small_bold"], fill=(17, 24, 39) if copied else accent_text)
    if copied:
        _draw_check_icon(draw, int(cb_x + (cb_w + (cbb[2] - cbb[0])) // 2 + 2), int(cb_y + cb_h // 2), 13, (17, 24, 39), width=3)

    slug = product_name.lower().replace(" ", "-")
    default_code = [
        f'import {{ createClient }} from "{slug}";',
        "",
        f"const app = createClient({{ project: \"{slug}\" }});",
        f"// Instant setup in 1 call",
        "const res = await app.run({ fast: true });",
        'console.log("Ready:", res.status);',
    ]
    code_lines = [it.get("title") or it.get("label") or "" for it in sc.items[:7]] if sc.items else default_code
    mf = fonts.get("mono") or fonts["small"]
    line_step = max(24, int((ih - bar_h - 32) / max(6, len(code_lines))))
    y_code = iy + bar_h + 22
    reveal_lines = _clamp01((local_t - 0.20) / max(0.6, sc.duration * 0.45)) * len(code_lines)

    for li, line_txt in enumerate(code_lines):
        if li > reveal_lines:
            break
        draw.text((ix + 20, y_code), f"{li + 1:2d}", font=mf, fill=(100, 116, 139))
        # Lightweight deterministic token colorization
        toks = line_txt.split(" ")
        tx = ix + 58
        partial_limit = len(line_txt)
        if li == int(reveal_lines) and reveal_lines < len(code_lines):
            partial_limit = max(1, int((reveal_lines - li) * len(line_txt)))
        shown_line = line_txt[:partial_limit]
        if shown_line.lstrip().startswith("//") or shown_line.lstrip().startswith("#"):
            draw.text((tx, y_code), shown_line, font=mf, fill=(148, 163, 184))
        else:
            drawn = 0
            for tok in shown_line.split(" "):
                if not tok:
                    tx += int(base * 0.015)
                    continue
                if tok in ("import", "from", "const", "await", "return", "export", "function", "npx", "pip", "install"):
                    tcol = (192, 132, 252)
                elif '"' in tok or "'" in tok:
                    tcol = (110, 231, 183)
                elif any(ch.isdigit() for ch in tok):
                    tcol = (253, 186, 116)
                else:
                    tcol = (241, 245, 249)
                draw.text((tx, y_code), tok, font=mf, fill=tcol)
                tx += int(draw.textlength(tok + " ", font=mf))
                drawn += len(tok) + 1
        y_code += line_step

    move_p = _ease_in_out((local_t - sc.duration * 0.45) / max(0.25, copy_t - sc.duration * 0.45))
    cur_x = int(ix + iw * 0.42 + (cb_x + cb_w * 0.5 - (ix + iw * 0.42)) * move_p)
    cur_y = int(iy + ih * 0.62 + (cb_y + cb_h * 0.5 - (iy + ih * 0.62)) * move_p)
    _draw_cursor(frame, cur_x, cur_y, clicking=abs(local_t - copy_t) < 0.12, accent=accent)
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
    frame = _scene_bg(paper_bg, theme, local_t)
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    vx, vy, vw, vh = _draw_browser_shell(frame, sc, local_t, theme, fonts)

    if clip_frames:
        idx = min(len(clip_frames) - 1, max(0, int((local_t / max(0.2, sc.duration)) * len(clip_frames))))
        src = clip_frames[idx]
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
    frame = _scene_bg(paper_bg, theme, local_t)
    _draw_particles(frame, theme, local_t, density=10, seed=91)
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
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

    click_t = sc.duration * 0.64
    submitted = local_t >= click_t + 0.16
    if submitted:
        _draw_glow_ring(frame, w // 2, int(h * 0.59), base * 0.24, success, local_t, intensity=0.45)

    draw = ImageDraw.Draw(frame)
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
            _draw_check_icon(draw, icx, icy, r * 1.15, success, width=max(3, r // 4))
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


def _render_showcase_3d(
    paper_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    image_cache: dict[str, Image.Image],
    fonts: dict,
) -> Image.Image:
    """
    True 3D Perspective Orbit Showcase with animated Vector Callout Leader-Line Pins
    anchored strictly to 3D-transformed UI surface regions.
    """
    frame = _scene_bg(paper_bg, theme, local_t)
    w, h = frame.size
    base = min(w, h)
    ink = _hex(theme["text"])
    muted = _hex(theme["muted"])
    border = _hex(theme["border"])
    surface = _hex(theme["surface"])
    accent = _hex(theme["accent"])
    accent_text = _hex(theme["accent_text"])
    sh = theme["shadow_offset"]
    is_craft = _is_craft_theme(theme)
    t_anim = _craft_time(local_t, is_craft)

    if _is_dark_theme(theme):
        _draw_glow_ring(frame, w // 2, int(h * 0.56), base * 0.30, accent, t_anim, intensity=0.28)
    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])

    draw = ImageDraw.Draw(frame)
    if sc.headline:
        draw.text((int(w * 0.08), int(h * 0.10)), sc.headline[:52], font=fonts["sub_bold"], fill=ink)
    if sc.badge:
        bf = fonts["small_bold"]
        bb = draw.textbbox((0, 0), sc.badge, font=bf)
        pw, ph = (bb[2] - bb[0]) + 22, (bb[3] - bb[1]) + 10
        px = w - int(w * 0.08) - pw
        _draw_box_with_shadow(draw, (px, int(h * 0.095), px + pw, int(h * 0.095) + ph), ph // 2, accent, border, 2, max(2, sh - 2), border)
        draw.text((px + (pw - (bb[2] - bb[0])) // 2 - bb[0], int(h * 0.095) + (ph - (bb[3] - bb[1])) // 2 - bb[1]), sc.badge, font=bf, fill=accent_text)

    # Build offscreen high-res RGBA UI card (cw x ch) with sleek bezel header
    cw = max(280, int(w * 0.66))
    ch = max(180, int(h * 0.60))
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((0, 0, cw - 1, ch - 1), radius=16, fill=(*surface, 255), outline=(*border, 255), width=3)
    bar_h = max(26, int(ch * 0.095))
    cd.rounded_rectangle((0, 0, cw - 1, bar_h), radius=16, fill=(*_hex(theme["bg_bottom"]), 255), outline=(*border, 255), width=2)
    for di, dc in enumerate([(239, 68, 68), (250, 204, 21), (34, 197, 94)]):
        cd.ellipse((14 + di * 15, bar_h // 2 - 4, 22 + di * 15, bar_h // 2 + 4), fill=(*dc, 255))
    url_txt = sc.browser_url or f"{product_name.lower()}.app"
    ub = cd.textbbox((0, 0), url_txt, font=fonts["small"])
    cd.text(((cw - (ub[2] - ub[0])) // 2, (bar_h - (ub[3] - ub[1])) // 2 - 1), url_txt, font=fonts["small"], fill=(*muted, 255))

    src = image_cache.get(sc.image_id) if sc.image_id else None
    inner_w, inner_h = cw - 16, ch - bar_h - 14
    if src is not None:
        fit = ImageOps.fit(src, (max(40, inner_w), max(40, inner_h)), method=Image.Resampling.BILINEAR).convert("RGBA")
        card.paste(fit, (8, bar_h + 6))
    else:
        palette = [_hex(c) for c in theme["card_palette"]]
        cd.rounded_rectangle((12, bar_h + 12, cw - 12, ch - 12), radius=10, fill=(*_hex(theme["bg_top"]), 255))
        for ki in range(3):
            kx = 24 + ki * ((inner_w - 40) // 3)
            kw_b = max(40, (inner_w - 64) // 3)
            cd.rounded_rectangle((kx, bar_h + 28, kx + kw_b, ch - 30), radius=10, fill=(*palette[ki % len(palette)], 255), outline=(*border, 255), width=2)

    # Smooth 3D orbit angles across scene lifetime
    orbit_p = _ease_in_out(_clamp01(t_anim / max(0.8, sc.duration)))
    yaw_deg = -20.0 + 30.0 * orbit_p
    pitch_deg = 9.0 * math.sin(orbit_p * math.pi)
    enter_scale = 0.84 + 0.16 * min(1.0, _ease_out_back(t_anim / 0.45))

    proj_fn = _project_3d_card(frame, card, w * 0.50, h * 0.56, yaw_deg=yaw_deg, pitch_deg=pitch_deg, scale_z=enter_scale)

    # Tactile craft tape pinned to top-left 3D corner
    if is_craft:
        tlx, tly = proj_fn(0.06, 0.03)
        _draw_tape_strip(frame, tlx, tly, angle_deg=-26.0, length=48, thickness=15)

    # Animated Callout Leader-Line Pins locked onto detected 3D UI regions
    regions = sc.regions or [
        {"cx": 0.28, "cy": 0.36},
        {"cx": 0.72, "cy": 0.52},
        {"cx": 0.48, "cy": 0.74},
    ]
    labels = [it.get("title") or it.get("label") or f"Feature 0{i+1}" for i, it in enumerate(sc.items or [])]
    if not labels:
        labels = ["Live Analytics", "Instant Trigger", "Clean Workflow"]

    draw = ImageDraw.Draw(frame)
    for pi, reg in enumerate(regions[:3]):
        pin_p = _ease_out_cubic((t_anim - (0.35 + pi * 0.45)) / 0.42)
        if pin_p <= 0.05:
            continue
        rx = min(0.86, max(0.14, float(reg.get("cx", 0.5))))
        ry = min(0.86, max(0.18, float(reg.get("cy", 0.5))))
        sx, sy = proj_fn(rx, ry)

        # Target pulse dot on the 3D surface
        draw.ellipse((sx - 7, sy - 7, sx + 7, sy + 7), fill=accent, outline=border, width=2)
        ring_r = int(12 + 5 * math.sin(local_t * 5.0 + pi))
        draw.ellipse((sx - ring_r, sy - ring_r, sx + ring_r, sy + ring_r), outline=accent, width=2)

        # Elbowed leader line pointing cleanly outward toward nearest left/right safe margin
        go_left = sx < w * 0.5
        elbow_x = max(int(w * 0.14), min(int(w * 0.86), sx + (-65 if go_left else 65)))
        elbow_y = max(int(h * 0.22), min(int(h * 0.88), sy + (-38 if pi % 2 == 0 else 38)))
        end_x = max(int(w * 0.08), min(int(w * 0.92), elbow_x + (-50 if go_left else 50)))

        cur_ex = int(sx + (elbow_x - sx) * min(1.0, pin_p * 1.4))
        cur_ey = int(sy + (elbow_y - sy) * min(1.0, pin_p * 1.4))
        draw.line((sx, sy, cur_ex, cur_ey), fill=accent, width=3)
        if pin_p > 0.65:
            sub_p = (pin_p - 0.65) / 0.35
            cur_end_x = int(elbow_x + (end_x - elbow_x) * sub_p)
            draw.line((elbow_x, elbow_y, cur_end_x, elbow_y), fill=accent, width=3)
            if sub_p > 0.5:
                lbl_txt = labels[pi % len(labels)][:24]
                _paste_tilted_sticker(
                    frame,
                    lbl_txt,
                    cx=cur_end_x + (-30 if go_left else 30),
                    cy=elbow_y - 2,
                    font_size=max(12, int(base * 0.023)),
                    fill_rgb=_hex(theme["surface"]),
                    text_rgb=ink,
                    border_rgb=accent,
                    shadow_offset=max(2, sh),
                    angle_deg=-1.5 if go_left else 1.5,
                    scale=min(1.0, (sub_p - 0.5) * 2.0),
                )
                draw = ImageDraw.Draw(frame)

    return frame


def _render_ui_explode(
    paper_bg: Image.Image,
    sc: SceneSpec,
    local_t: float,
    theme: dict,
    product_name: str,
    logo_img: Image.Image | None,
    image_cache: dict[str, Image.Image],
    fonts: dict,
) -> Image.Image:
    """
    Component UI Slicer: dims full screenshot into background Z-plane and lifts
    detected rectangular UI regions cleanly toward the viewer with elevation shadows.
    """
    frame = _scene_bg(paper_bg, theme, local_t)
    w, h = frame.size
    base = min(w, h)
    ink = _hex(theme["text"])
    border = _hex(theme["border"])
    surface = _hex(theme["surface"])
    accent = _hex(theme["accent"])
    accent_text = _hex(theme["accent_text"])
    sh = theme["shadow_offset"]
    bw = theme["border_width"]
    palette = [_hex(c) for c in theme["card_palette"]]
    is_craft = _is_craft_theme(theme)
    is_dark = _is_dark_theme(theme)
    t_anim = _craft_time(local_t, is_craft)

    _draw_watermark(frame, product_name, logo_img, theme, fonts["wm"])
    draw = ImageDraw.Draw(frame)
    if sc.headline:
        draw.text((int(w * 0.08), int(h * 0.10)), sc.headline[:52], font=fonts["sub_bold"], fill=ink)

    bx, by, bw_p, bh_p = int(w * 0.10), int(h * 0.21), int(w * 0.80), int(h * 0.69)
    src = image_cache.get(sc.image_id) if sc.image_id else None

    # Background base screenshot dimmed by dark/kraft veil to create unmistakable Z-depth
    _draw_box_with_shadow(draw, (bx, by, bx + bw_p, by + bh_p), 12, surface, border, bw, max(4, sh), border, glass=is_dark)
    if src is not None:
        base_fit = ImageOps.fit(src, (max(40, bw_p - 8), max(40, bh_p - 8)), method=Image.Resampling.BILINEAR)
        # Blend dimmed veil toward backdrop tone
        veil = Image.new("RGB", base_fit.size, _hex(theme["bg_top"]))
        dimmed = Image.blend(base_fit, veil, 0.58)
        frame.paste(dimmed, (bx + 4, by + 4))

    regions = sc.regions or [
        {"x1": 0.08, "y1": 0.16, "x2": 0.48, "y2": 0.56},
        {"x1": 0.52, "y1": 0.24, "x2": 0.92, "y2": 0.66},
        {"x1": 0.22, "y1": 0.54, "x2": 0.72, "y2": 0.90},
    ]
    labels = [it.get("title") or it.get("label") or f"Module 0{i+1}" for i, it in enumerate(sc.items or [])]
    if not labels:
        labels = ["Smart Card", "Key Control", "Live Output"]

    # Pass 1: Compute lifted Z-positions radially separated from center, draw slices cleanly
    sticker_queue: list[tuple[str, int, int, int, int, float]] = []
    for idx, reg in enumerate(regions[:3]):
        pop_p = _ease_out_back((t_anim - (0.20 + idx * 0.38)) / 0.42)
        if pop_p <= 0.05:
            continue
        rx1, ry1 = float(reg.get("x1", 0.1)), float(reg.get("y1", 0.15))
        rx2, ry2 = float(reg.get("x2", 0.5)), float(reg.get("y2", 0.55))
        rx1, ry1 = max(0.03, min(0.75, rx1)), max(0.05, min(0.75, ry1))
        rx2, ry2 = max(rx1 + 0.16, min(0.97, rx2)), max(ry1 + 0.16, min(0.95, ry2))

        base_px = bx + int(rx1 * bw_p)
        base_py = by + int(ry1 * bh_p)
        base_pw = max(90, int((rx2 - rx1) * bw_p))
        base_ph = max(64, int((ry2 - ry1) * bh_p))

        # Lift scale + gentle outward radial separation so adjacent modules don't crowd
        prog = min(1.04, pop_p)
        lift = 1.0 + 0.15 * prog
        lw = int(base_pw * lift)
        lh = int(base_ph * lift)
        rcx = (rx1 + rx2) / 2.0 - 0.5
        rcy = (ry1 + ry2) / 2.0 - 0.5
        push_x = int(rcx * w * 0.06 * prog)
        push_y = int(rcy * h * 0.05 * prog) - int(10 * prog)
        lx = max(18, min(w - lw - 18, base_px - (lw - base_pw) // 2 + push_x))
        ly = max(int(h * 0.18), min(h - lh - 22, base_py - (lh - base_ph) // 2 + push_y))

        # Deep floating shadow on RGBA overlay
        sh_ov = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh_ov)
        sd.rounded_rectangle((lx + 10, ly + 16, lx + lw + 10, ly + lh + 16), radius=12, fill=(0, 0, 0, 125))
        frame_comp = Image.alpha_composite(frame.convert("RGBA"), sh_ov).convert("RGB")
        frame.paste(frame_comp)

        if src is not None:
            sw_src, sh_src = src.size
            crop_box = (int(rx1 * sw_src), int(ry1 * sh_src), max(int(rx1 * sw_src) + 12, int(rx2 * sw_src)), max(int(ry1 * sh_src) + 12, int(ry2 * sh_src)))
            slice_img = src.crop(crop_box).resize((lw, lh), Image.Resampling.BICUBIC)
            frame.paste(slice_img, (lx, ly))
            fd = ImageDraw.Draw(frame)
            fd.rounded_rectangle((lx, ly, lx + lw, ly + lh), radius=8, outline=accent, width=3)
        else:
            fd = ImageDraw.Draw(frame)
            col = palette[idx % len(palette)]
            if is_craft:
                _draw_torn_box(fd, (lx, ly, lx + lw, ly + lh), col, border, 6, seed=80 + idx)
            else:
                _draw_box_with_shadow(fd, (lx, ly, lx + lw, ly + lh), 10, col, accent, 3, 6, border, glass=is_dark)
            fd.text((lx + 16, ly + lh // 2 - 12), labels[idx % len(labels)], font=fonts["card_title"], fill=ink)

        if is_craft:
            _draw_tape_strip(frame, lx + lw - 16, ly + 2, angle_deg=24.0, length=42, thickness=13)

        st_sc = min(1.0, _ease_out_back((t_anim - (0.38 + idx * 0.38)) / 0.28))
        sticker_queue.append((labels[idx % len(labels)][:24], min(w - 90, max(90, lx + lw // 2)), max(int(h * 0.18), ly - 6), idx, st_sc))

    # Pass 2: Draw all callout tags cleanly on top Z-layer so none get occluded
    for lbl, sx, sy, idx, st_sc in sticker_queue:
        _paste_tilted_sticker(
            frame,
            lbl,
            cx=sx,
            cy=sy,
            font_size=max(12, int(base * 0.023)),
            fill_rgb=accent,
            text_rgb=accent_text,
            border_rgb=border,
            shadow_offset=max(2, sh),
            angle_deg=-1.8 if idx % 2 == 0 else 1.8,
            scale=st_sc,
        )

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
    if sc.kind == "feature_ticker":
        return _render_feature_ticker(paper_bg, sc, local_t, theme, product_name, logo_img, fonts)
    if sc.kind == "split_compare":
        return _render_split_compare(paper_bg, sc, local_t, theme, product_name, logo_img, image_cache, fonts)
    if sc.kind == "logo_parade":
        return _render_logo_parade(paper_bg, sc, local_t, theme, product_name, logo_img, fonts)
    if sc.kind == "code_snippet":
        return _render_code_snippet(paper_bg, sc, local_t, theme, product_name, logo_img, fonts)
    if sc.kind == "showcase_3d":
        return _render_showcase_3d(paper_bg, sc, local_t, theme, product_name, logo_img, image_cache, fonts)
    if sc.kind == "ui_explode":
        return _render_ui_explode(paper_bg, sc, local_t, theme, product_name, logo_img, image_cache, fonts)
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

    if kind == "zoom_through":
        # Outgoing scales up into viewer, incoming pulls cleanly up into focus
        scale_cur = 1.0 + 0.24 * a
        cw, ch = int(w * scale_cur), int(h * scale_cur)
        cur_z = cur_img.resize((cw, ch), Image.Resampling.BILINEAR).crop(((cw - w) // 2, (ch - h) // 2, (cw - w) // 2 + w, (ch - h) // 2 + h))

        scale_nxt = 0.86 + 0.14 * a
        nw, nh = max(16, int(w * scale_nxt)), max(16, int(h * scale_nxt))
        nxt_small = nxt_img.resize((nw, nh), Image.Resampling.BILINEAR)
        nxt_canvas = cur_z.copy()
        nxt_canvas.paste(nxt_small, ((w - nw) // 2, (h - nh) // 2))
        return Image.blend(cur_z, nxt_canvas, a)

    if kind == "morph_circle":
        max_r = math.hypot(w * 0.55, h * 0.55)
        r = max_r * a
        mask = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(mask)
        if r >= 2:
            md.ellipse((w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r), fill=255)
        comp = Image.composite(nxt_img, cur_img, mask)
        if 4 <= r < max_r * 0.98:
            cd = ImageDraw.Draw(comp)
            cd.ellipse((w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r), outline=_hex(theme["accent"]), width=max(3, min(w, h) // 110))
        return comp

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
        "mono": _load_font(max(13, int(base * 0.024)), weight="mono"),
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
