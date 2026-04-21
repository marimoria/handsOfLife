"""
rendering.py
Pure rendering helpers: projection maths, colour functions, branch
drawing, and berry drawing.

Functions:
    project(x3, y3, z3, W, H, az, el, radius, origin_x, origin_y) -> (px, py, fz)
    branch_color(dr, g, dying) -> (r, g, b)
    word_color(dr, g, dying) -> (r, g, b)
    draw_flower(surf, cx, cy, kind, r, scale)
    draw_text_center(surf, font, text, col, mx, my, ang_deg, alpha)
"""

import math
import pygame


def _clamp255(v: float) -> int:
    return min(255, max(0, int(v * 255)))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def branch_color(
    dr: float,
    g: float,
    dying: bool,
) -> tuple[int, int, int]:
    """Compute branch RGB from depth ratio dr [0-1], growth g [0-1], and dying state."""
    if not dying:
        r = lerp(0.08, 0.12, g)
        gg = lerp(0.16, 0.71, g)
        b = lerp(0.90, 0.24, g)
    else:
        gr = (0.12, 0.71, 0.24)
        re = (0.79, 0.12, 0.12)
        bl = (0.04, 0.08, 0.63)
        if g > 0.4:
            t = (g - 0.4) / 0.6
            r = lerp(re[0], gr[0], t)
            gg = lerp(re[1], gr[1], t)
            b = lerp(re[2], gr[2], t)
        else:
            t = g / 0.4
            r = lerp(bl[0], re[0], t)
            gg = lerp(bl[1], re[1], t)
            b = lerp(bl[2], re[2], t)

    r += dr * 0.10
    gg += dr * 0.06
    return (_clamp255(r), _clamp255(gg), _clamp255(b))


def word_color(
    dr: float,
    g: float,
    dying: bool,
) -> tuple[int, int, int]:
    """Brighter variant of branch_color used for word labels."""
    r, gg, b = branch_color(dr, g, dying)
    return (min(255, r + 50), min(255, gg + 50), min(255, b + 40))


def project(
    x3: float,
    y3: float,
    z3: float,
    W: int,
    H: int,
    az: float,
    el: float,
    radius: float,
    origin_x: float,
    origin_y: float,
) -> tuple[int, int, float]:
    """
    Rotate (x3, y3, z3) by azimuth and elevation then orthographically
    project to screen space. Returns (screen_x, screen_y, depth_z).
    depth_z is used for Z-sorting only.
    """
    az_r = math.radians(az)
    el_r = math.radians(el)

    # Azimuth rotation around Y axis
    rx = x3 * math.cos(az_r) + z3 * math.sin(az_r)
    ry = y3
    rz = -x3 * math.sin(az_r) + z3 * math.cos(az_r)

    # Elevation rotation around X axis
    fy = ry * math.cos(el_r) - rz * math.sin(el_r)
    fz = ry * math.sin(el_r) + rz * math.cos(el_r)

    scale = min(W, H) * (2.2 / radius) * 0.68
    sx = int(origin_x + rx * scale)
    sy = int(origin_y - fy * scale)
    return sx, sy, fz


def draw_flower(
    surf: pygame.Surface,
    cx: float,
    cy: float,
    kind: str,
    r: int,
    scale: float,
) -> None:
    """Draw a 5-petal flower centred at (cx, cy)."""
    if scale <= 0:
        return
    from constants import C_MAG, C_LBLU, C_PURP, C_BLUE

    r = max(2, int(r * scale))
    petal_col = C_MAG if kind == "A" else C_LBLU
    centre_col = C_PURP if kind == "A" else C_BLUE

    for i in range(5):
        ang = i * (math.pi * 2 / 5)
        px = cx + math.cos(ang) * r * 0.9
        py = cy + math.sin(ang) * r * 0.9
        pygame.draw.circle(surf, petal_col, (int(px), int(py)), max(1, int(r * 0.6)))
    pygame.draw.circle(surf, centre_col, (int(cx), int(cy)), max(1, int(r * 0.5)))


def draw_text_center(
    surf: pygame.Surface,
    font: pygame.font.Font,
    text: str,
    col: tuple,
    mx: float,
    my: float,
    ang_deg: float,
    alpha: int,
) -> None:
    """Render text centred on (mx, my), rotated by ang_deg, with drop shadow."""
    fg = font.render(text, True, col)
    bg = font.render(text, True, (15, 12, 22))
    fg.set_alpha(alpha)
    bg.set_alpha(alpha)

    r_fg = pygame.transform.rotate(fg, ang_deg)
    r_bg = pygame.transform.rotate(bg, ang_deg)

    cx = mx - r_fg.get_width() // 2
    cy = my - r_fg.get_height() // 2

    for dx, dy in ((2, 2), (-2, -2), (2, -2), (-2, 2)):
        surf.blit(r_bg, (cx + dx, cy + dy))
    surf.blit(r_fg, (cx, cy))