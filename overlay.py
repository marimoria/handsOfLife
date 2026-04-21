"""
overlay.py
All overlay drawing functions for the HUD.

Functions:
    get_phase(g, dying)
    draw_chamfered_rect(surf, color, rect, border_width, chamfer)
    draw_title_box(surf, font_lg, font_sm, g, phase, pcol)
    draw_lexicon_panel(surf, font_sm, font_xs, g, dying, ticks, segs)
    draw_signal_matrix(surf, font_xs, g, dying, ticks)
    draw_segmented_bar(surf, font_sm, x, y, width, height, label, percentage, active_color)
    draw_rainbow_stream(surf, font_sm, x, y, g, ticks)
    draw_cyber_crosshair(surf, cx, cy, radius, ticks, color)
    draw_data_popup(surf, font, cx, cy, ticks, g, dying, seed)
    draw_bio_scan(surf, font_sm, x, y, dying, ticks, pcol)
    draw_controls(surf, font_sm)
"""

import math
import random
import pygame

from constants import (
    C_BLUE,
    C_MAG,
    C_LBLU,
    C_WHITE,
    C_NEON_G,
    C_NEON_R,
    C_BG,
    RAINBOW,
    ASCII_LIFE,
    ASCII_DEATH,
    LIFE_WORDS,
    DEATH_WORDS,
    WORD_LORE,
    WIDTH,
    HEIGHT,
)


def get_phase(g: float, dying: bool) -> tuple[str, tuple]:
    """Map growth value + dying flag to a display phase name and accent colour."""
    if not dying:
        if g < 0.08:
            return "SEED", C_LBLU
        if g < 0.35:
            return "SPROUT", C_BLUE
        if g < 0.68:
            return "GROWTH", C_NEON_G
        return "PEAK LIFE", C_WHITE
    else:
        if g > 0.72:
            return "AGING", (180, 138, 16)
        if g > 0.42:
            return "WITHER", (185, 28, 28)
        return "DECAY", C_NEON_R


def draw_chamfered_rect(
    surf: pygame.Surface,
    color: tuple,
    rect: tuple,
    border_width: int = 0,
    chamfer: int = 15,
) -> None:
    """Hexagonal-chamfer rectangle."""
    x, y, w, h = rect
    pts = [
        (x + chamfer, y),
        (x + w, y),
        (x + w, y + h - chamfer),
        (x + w - chamfer, y + h),
        (x, y + h),
        (x, y + chamfer),
    ]
    pygame.draw.polygon(surf, color, pts, border_width)


def _tech_corners(
    surf: pygame.Surface, rx: int, ry: int, bw: int, bh: int, col: tuple
) -> None:
    """Draw four L-shaped corner brackets on a rectangle."""
    size = 10
    lines = [
        ((rx, ry), (rx + size, ry)),
        ((rx, ry), (rx, ry + size)),
        ((rx + bw, ry + bh), (rx + bw - size, ry + bh)),
        ((rx + bw, ry + bh), (rx + bw, ry + bh - size)),
    ]
    for start, end in lines:
        pygame.draw.line(surf, col, start, end, 2)


def draw_title_box(
    surf: pygame.Surface,
    font_lg: pygame.font.Font,
    font_sm: pygame.font.Font,
    g: float,
    phase: str,
    pcol: tuple,
) -> None:
    bx, by, bw, bh = 30, 30, 420, 160
    draw_chamfered_rect(surf, C_BG, (bx, by, bw, bh))
    draw_chamfered_rect(surf, pcol, (bx, by, bw, bh), border_width=2)

    surf.blit(
        font_lg.render("PROJECT: HANDS OF LIFE", True, C_WHITE), (bx + 15, by + 10)
    )
    pygame.draw.line(surf, pcol, (bx + 15, by + 35), (bx + bw - 15, by + 35), 2)

    surf.blit(font_sm.render(f"STATUS // {phase}", True, pcol), (bx + 15, by + 45))
    surf.blit(
        font_sm.render(f"VITALITY // {g * 100:.1f}%", True, C_LBLU), (bx + 160, by + 45)
    )

    phil_lines = [
        "> organic synthesis sequence initiated.",
        "> bridging flesh and digital matter.",
        "> decay is inevitable, yet beautiful.",
        "> we are transient code in eternity.",
    ]
    for i, line in enumerate(phil_lines):
        surf.blit(
            font_sm.render(line, True, (180, 180, 200)), (bx + 15, by + 75 + i * 18)
        )


def draw_lexicon_panel(
    surf: pygame.Surface,
    font_sm: pygame.font.Font,
    font_xs: pygame.font.Font,
    g: float,
    dying: bool,
    ticks: int,
    segs: list,
) -> None:

    if g < 0.10:
        return

    bx, by, bw, bh = 30, 200, 420, 185
    draw_chamfered_rect(surf, C_BG, (bx, by, bw, bh))
    draw_chamfered_rect(surf, (60, 60, 100), (bx, by, bw, bh), border_width=1)
    _tech_corners(surf, bx, by, bw, bh, C_LBLU)

    surf.blit(
        font_sm.render("// LEXICON  -  ACTIVE NODES", True, C_LBLU), (bx + 12, by + 8)
    )
    pygame.draw.line(
        surf, (60, 60, 100), (bx + 12, by + 24), (bx + bw - 12, by + 24), 1
    )

    # Gather unique words from current tree segments
    active_words: list[str] = []
    seen: set = set()
    for seg in segs:
        if seg.word not in seen:
            seen.add(seg.word)
            active_words.append(seg.word)
        if len(active_words) >= 20:
            break

    # Prefer words that have lore entries
    lore_words = [w for w in active_words if w in WORD_LORE]
    if not lore_words:
        lore_words = active_words

    # Cycle 3 entries with a slow timer
    cycle_len = 2500  # ms per entry slot
    base_idx = (ticks // cycle_len) % max(1, len(lore_words))
    display = lore_words[base_idx : base_idx + 3]

    if len(display) < 3 and len(lore_words) >= 3:
        display += lore_words[: 3 - len(display)]

    focused = (ticks // cycle_len) % max(1, len(display))

    row_h = 48
    pad_y = by + 32

    for i, word in enumerate(display[:3]):
        ry = pad_y + i * row_h

        if word in WORD_LORE:
            definition, tag = WORD_LORE[word]
        else:
            tag = "LIFE" if word in LIFE_WORDS else "DEATH"
            definition = "undefined biometric signal"

        tag_col = C_NEON_G if tag == "LIFE" else C_NEON_R
        word_col = C_WHITE if tag == "LIFE" else (255, 160, 80)

        if i == focused:
            blink = (ticks // 400) % 2 == 0
            row_surf = pygame.Surface((bw - 24, row_h - 4), pygame.SRCALPHA)
            row_surf.fill((40, 40, 80, 120 if blink else 60))
            surf.blit(row_surf, (bx + 12, ry + 2))

        tag_surf = font_xs.render(f"[{tag}]", True, tag_col)
        surf.blit(tag_surf, (bx + 14, ry + 4))

        word_surf = font_sm.render(word.upper(), True, word_col)
        surf.blit(word_surf, (bx + 14 + 52, ry + 2))

        surf.blit(
            font_xs.render("//", True, (80, 80, 120)),
            (bx + 14 + 52 + word_surf.get_width() + 4, ry + 6),
        )

        max_def_w = bw - 30
        def_surf = font_xs.render(definition, True, (160, 160, 190))
        if def_surf.get_width() > max_def_w:
            short = definition
            while font_xs.size(short + "...")[0] > max_def_w and short:
                short = short[:-1]
            def_surf = font_xs.render(short + "...", True, (160, 160, 190))
        surf.blit(def_surf, (bx + 14, ry + 22))

        if i < 2:
            pygame.draw.line(
                surf,
                (50, 50, 80),
                (bx + 12, ry + row_h - 2),
                (bx + bw - 12, ry + row_h - 2),
                1,
            )

    total_life = sum(1 for s in segs if s.word in LIFE_WORDS)
    total_death = sum(1 for s in segs if s.word in DEATH_WORDS)
    footer = f"LIFE:{total_life:03d}  DEATH:{total_death:03d}  RATIO:{total_life / (total_death or 1):.2f}"
    surf.blit(font_xs.render(footer, True, (100, 100, 140)), (bx + 14, by + bh - 16))


def draw_signal_matrix(
    surf: pygame.Surface,
    font_xs: pygame.font.Font,
    g: float,
    dying: bool,
    ticks: int,
) -> None:
    """Animated binary/hex noise grid that pulses with tree vitality."""
    if g < 0.05:
        return

    bx, by, bw, bh = 30, 385, 420, 80
    draw_chamfered_rect(surf, C_BG, (bx, by, bw, bh))
    draw_chamfered_rect(surf, (50, 30, 70), (bx, by, bw, bh), border_width=1)

    surf.blit(
        font_xs.render("// BIOMETRIC SIGNAL MATRIX", True, (80, 60, 120)),
        (bx + 12, by + 6),
    )

    cols = 14
    rows = 3
    cell_w = (bw - 24) // cols
    cell_h = 16
    rng = random.Random(ticks // 120)

    base_col = C_NEON_G if not dying else C_NEON_R

    for row in range(rows):
        for col in range(cols):
            wave = math.sin((ticks * 0.003) + col * 0.8 + row) * 0.5 + 0.5
            bright = int(wave * g * 200)
            colour = (
                min(255, base_col[0] * bright // 200 + 10),
                min(255, base_col[1] * bright // 200 + 10),
                min(255, base_col[2] * bright // 200 + 10),
            )

            if rng.random() > 0.5:
                glyph = f"{rng.randint(0, 255):02X}"
            else:
                glyph = f"{rng.randint(0, 1)}{rng.randint(0, 1)}{rng.randint(0, 1)}{rng.randint(0, 1)}"

            cx = bx + 12 + col * cell_w
            cy = by + 20 + row * cell_h
            surf.blit(font_xs.render(glyph, True, colour), (cx, cy))


def draw_segmented_bar(
    surf: pygame.Surface,
    font_sm: pygame.font.Font,
    x: int,
    y: int,
    width: int,
    height: int,
    label: str,
    percentage: float,
    active_color: tuple,
) -> None:
    surf.blit(font_sm.render(label, True, C_WHITE), (x, y - 15))
    pygame.draw.rect(surf, (40, 40, 50), (x, y, width, height))
    pygame.draw.rect(surf, C_WHITE, (x, y, width, height), 1)

    segments = 20
    seg_w = (width - 4) / segments
    filled = int(percentage * segments)

    for i in range(segments):
        sx = x + 2 + int(i * seg_w)
        col = active_color if i < filled else (20, 20, 30)
        pygame.draw.rect(surf, col, (sx, y + 2, int(seg_w) - 2, height - 4))


def draw_rainbow_stream(
    surf: pygame.Surface,
    font_sm: pygame.font.Font,
    x: int,
    y: int,
    g: float,
    ticks: int,
) -> None:
    bw, bh = 140, 60
    draw_chamfered_rect(surf, C_BG, (x, y, bw, bh))
    draw_chamfered_rect(surf, C_WHITE, (x, y, bw, bh), border_width=1)
    surf.blit(font_sm.render("DATA STREAM", True, C_WHITE), (x + 10, y + 5))

    start_x = x + 20
    base_y = y + bh - 10

    for i, colour in enumerate(RAINBOW):
        wave = math.sin((ticks * 0.005) + i) * 0.5 + 0.5
        bar_h = max(2, int(35 * wave * g))
        col = colour if g > 0.05 else (80, 80, 80)
        pygame.draw.rect(surf, col, (start_x + i * 16, base_y - bar_h, 12, bar_h))


def draw_cyber_crosshair(
    surf: pygame.Surface,
    cx: int,
    cy: int,
    radius: int,
    ticks: int,
    color: tuple,
) -> None:
    ang = ticks * 0.001
    for i in range(4):
        offset = i * (math.pi / 2) + ang
        x1 = cx + math.cos(offset) * (radius * 0.5)
        y1 = cy + math.sin(offset) * (radius * 0.5)
        x2 = cx + math.cos(offset) * radius
        y2 = cy + math.sin(offset) * radius
        pygame.draw.line(surf, color, (x1, y1), (x2, y2), 2)
    pygame.draw.circle(surf, color, (cx, cy), radius, 1)
    pygame.draw.circle(surf, color, (cx, cy), 3)


def draw_data_popup(
    surf: pygame.Surface,
    font: pygame.font.Font,
    cx: float,
    cy: float,
    ticks: int,
    g: float,
    dying: bool,
    seed: int,
) -> None:
    """Floating data node attached to a branch tip with hover animation."""
    if g < 0.2:
        return

    rng = random.Random(seed)
    hover = math.sin((ticks * 0.002) + seed) * 5

    ox = rng.choice([-70, -50, 50, 70])
    oy = rng.choice([-60, -40, 40, 60]) + hover

    tx, ty = cx + ox, cy + oy
    col = C_LBLU if not dying else C_NEON_R
    if rng.random() > 0.8:
        col = C_MAG

    pygame.draw.line(surf, col, (cx, cy), (tx, ty), 1)
    pygame.draw.circle(surf, col, (int(cx), int(cy)), 3, 1)
    pygame.draw.circle(surf, col, (int(cx), int(cy)), 1)

    bw, bh = 85, 36
    rx = int(tx) if ox > 0 else int(tx) - bw
    ry = int(ty) - bh // 2

    pygame.draw.rect(surf, (15, 12, 22), (rx, ry, bw, bh))
    _tech_corners(surf, rx, ry, bw, bh, col)

    hex_id = f"0x{rng.randint(0x1000, 0xFFFF):04X}"
    status = "DECAY" if dying else "ACTIVE"
    val = int(g * 100)

    surf.blit(font.render(f"NODE // {hex_id}", True, C_WHITE), (rx + 5, ry + 4))
    surf.blit(font.render(f"{status} [{val}%]", True, col), (rx + 5, ry + 18))


def draw_bio_scan(
    surf: pygame.Surface,
    font_sm: pygame.font.Font,
    x: int,
    y: int,
    dying: bool,
    ticks: int,
    pcol: tuple,
) -> None:
    bw, bh = 140, 110
    active_ascii = ASCII_DEATH if dying else ASCII_LIFE
    idx = (ticks // 2000) % 2

    draw_chamfered_rect(surf, C_BG, (x, y, bw, bh))
    draw_chamfered_rect(surf, pcol, (x, y, bw, bh), border_width=1)
    surf.blit(font_sm.render("BIO-SCAN", True, pcol), (x + 10, y + 5))

    for i, line in enumerate(active_ascii[idx]):
        surf.blit(font_sm.render(line, True, C_WHITE), (x + 5, y + 25 + i * 12))


def draw_controls(
    surf: pygame.Surface,
    font_sm: pygame.font.Font,
) -> None:
    controls = ["L-HAND: ORBIT/ZOOM", "R-HAND: GROW/DIE"]
    for i, txt in enumerate(controls):
        rendered = font_sm.render(txt, True, C_LBLU)
        surf.blit(rendered, (WIDTH - rendered.get_width() - 30, HEIGHT - 60 + i * 20))