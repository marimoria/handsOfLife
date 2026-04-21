"""
word_tree.py
Word Tree of Life & Death -- entry point.

Run this file directly:
    python word_tree.py

Requirements:
    pip install pygame opencv-python mediapipe numpy

Run download_tracker_model.py once first to fetch the MediaPipe hand model.

File structure:
    word_tree.py  - this file, main game loop only
    tree.py       - L-system + Branch / Berry data classes
    tracker.py    - camera + MediaPipe hand tracking + Smoother
    rendering.py  - 3D projection, colour maths, branch/berry drawing
    overlay.py    - all overlay widgets (title, lexicon, bars, etc.)
    constants.py  - every magic number, colour, word list, ASCII art
"""

import math
import sys

import pygame

from constants import WIDTH, HEIGHT, FPS
from overlay import (
    get_phase,
    draw_title_box,
    draw_lexicon_panel,
    draw_signal_matrix,
    draw_segmented_bar,
    draw_rainbow_stream,
    draw_cyber_crosshair,
    draw_data_popup,
    draw_bio_scan,
    draw_controls,
)
from rendering import (
    project,
    branch_color,
    word_color,
    draw_flower,
    draw_text_center,
)
from tracker import HandTracker, Smoother
from tree import build_tree


def _make_font(size: int, bold: bool = False) -> pygame.font.Font:
    """Return the best monospace font available on this system."""
    for name in ("couriernew", "courier", "liberationmono", "monospace"):
        try:
            return pygame.font.SysFont(name, size, bold=bold)
        except Exception:
            pass
    return pygame.font.Font(None, size)


class TreeCache:
    """
    Caches the last built tree and only rebuilds when the dying flag changes.
    """

    def __init__(self) -> None:
        self._last_dying: bool | None = None
        self.segs = []
        self.berries = []
        self.max_d = 1

    def get(self, g: float, dying: bool):
        if not self.segs or dying != self._last_dying:
            self.segs, self.berries, self.max_d = build_tree(5, dying)
            self._last_dying = dying
        return self.segs, self.berries, self.max_d


def _project_tree(segs, berries, P):
    """Project all branches and berries to screen space, sorted by depth."""
    projected_segs = []
    for s in segs:
        a = P(s.x1, s.y1, s.z1)
        b = P(s.x2, s.y2, s.z2)
        m = P(s.mx, s.my, s.mz)
        avg_z = (a[2] + b[2]) / 2
        projected_segs.append((s, a, b, m, avg_z))
    projected_segs.sort(key=lambda item: item[4])

    projected_berries = [(br, P(br.x, br.y, br.z)) for br in berries]
    return projected_segs, projected_berries


def _draw_branches_and_words(screen, projected_segs, g, dying, maxd, wfont):
    """Draw branch lines and word labels."""
    for i, (s, a, b, m, _) in enumerate(projected_segs):
        progress = (g * 1.1) - s.dr
        if progress <= 0:
            continue
        scale = min(1.0, progress * 5.0)

        bx_tip = a[0] + (b[0] - a[0]) * scale
        by_tip = a[1] + (b[1] - a[1]) * scale

        col = branch_color(s.dr, g, dying)
        lw = max(1, int((maxd - s.depth + 1) * 0.9))
        pygame.draw.line(screen, col, (a[0], a[1]), (int(bx_tip), int(by_tip)), lw)

        # Skip word labels on dense inner branches
        if s.depth > 2 and not s.is_leaf and (i % 3 != 0):
            continue

        dx = bx_tip - a[0]
        dy = by_tip - a[1]
        if math.sqrt(dx * dx + dy * dy) < 6:
            continue

        mx_lbl = a[0] + dx * 0.5
        my_lbl = a[1] + dy * 0.5
        fsize = max(10, 18 - int(s.depth * 1.2))

        ang_deg = math.degrees(math.atan2(-dy, dx))
        if ang_deg < -90 or ang_deg > 90:
            ang_deg += 180

        draw_text_center(
            screen,
            wfont(fsize),
            s.word,
            word_color(s.dr, g, dying),
            mx_lbl,
            my_lbl,
            ang_deg,
            int(255 * scale),
        )


def _draw_popups(screen, font_xs, projected_segs, g, dying, ticks):
    """Draw floating data-node pop-ups on leaf tips."""
    leaf_nodes = [
        (i, s, a, b) for i, (s, a, b, m, _) in enumerate(projected_segs) if s.is_leaf
    ]
    step = max(1, len(leaf_nodes) // 3)

    for j in range(0, len(leaf_nodes), step):
        orig_i, s, a, b = leaf_nodes[j]
        progress = (g * 1.1) - s.dr
        if progress <= 0:
            continue
        scale = min(1.0, progress * 5.0)
        if scale <= 0.95:
            continue

        bx_tip = a[0] + (b[0] - a[0]) * scale
        by_tip = a[1] + (b[1] - a[1]) * scale
        draw_data_popup(screen, font_xs, bx_tip, by_tip, ticks, g, dying, orig_i)


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Hands of Life")
    clock = pygame.time.Clock()

    font_xs = _make_font(11)
    font_sm = _make_font(14)
    font_lg = _make_font(22, bold=True)
    font_root = _make_font(18, bold=True)
    _font_cache: dict[int, pygame.font.Font] = {}

    def wfont(sz: int) -> pygame.font.Font:
        if sz not in _font_cache:
            _font_cache[sz] = _make_font(sz)
        return _font_cache[sz]

    tracker = HandTracker()
    tree_cache = TreeCache()

    sm_gr = Smoother(0.93, 0.0)
    sm_az = Smoother(0.82, 0.0)
    sm_el = Smoother(0.82, 18.0)
    sm_r = Smoother(0.88, 2.5)
    sm_bx = Smoother(0.85, WIDTH // 2)
    sm_by = Smoother(0.85, int(HEIGHT * 0.88))

    growth: float = 0.0
    dying: bool = False
    _peak: bool = False
    az: float = 0.0
    el: float = 18.0
    radius: float = 2.5

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        ticks = pygame.time.get_ticks()

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_q):
                running = False

        tracker.update()

        # Tree origin follows right wrist
        target_bx = float(WIDTH // 2)
        target_by = float(int(HEIGHT * 0.88))
        if tracker.right_lm:
            target_bx = tracker.right_lm[tracker.WRIST][0] * WIDTH
            target_by = tracker.right_lm[tracker.WRIST][1] * HEIGHT
        bx_s = sm_bx.update(target_bx)
        by_s = sm_by.update(target_by)

        # Growth gesture (right hand openness)
        rg = tracker.right_growth()
        if rg is not None:
            rg = 0.0 if rg < 0.05 else rg
            growth = sm_gr.update(rg)
            if growth >= 0.95:
                _peak = True
                dying = False
            if _peak and rg < 0.6:
                dying = True
            if growth <= 0.05:
                _peak = False
                dying = False

        # Camera orbit + zoom (left hand)
        la, le = tracker.left_orbit()
        if la is not None and le is not None:
            az = float(la)
            el = float(le)
        lz = tracker.left_pinch()
        if lz is not None:
            radius = float(lz)

        az_s = sm_az.update(az)
        el_s = sm_el.update(el)
        r_s = sm_r.update(radius)
        g = growth

        segs, berries, maxd = tree_cache.get(g, dying)

        def P(x3, y3, z3):
            return project(x3, y3, z3, WIDTH, HEIGHT, az_s, el_s, r_s, bx_s, by_s)

        projected_segs, projected_berries = _project_tree(segs, berries, P)

        # Background
        cam_surf = tracker.get_full_frame()
        if cam_surf:
            screen.blit(cam_surf, (0, 0))
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((8, 6, 14, 210))
            screen.blit(overlay, (0, 0))
        else:
            screen.fill((8, 6, 14))

        # Tree glow
        glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        gc = (150, 190, 255) if not dying else (220, 155, 195)
        for ring in range(10, 0, -1):
            al = int(10 * (ring / 10))
            rx = int(WIDTH * 0.22 * ring / 10)
            ry = int(HEIGHT * 0.06 * ring / 10)
            pygame.draw.ellipse(
                glow,
                (*gc, al),
                (int(bx_s) - rx, int(by_s) - ry // 2, rx * 2, ry),
            )
        screen.blit(glow, (0, 0))

        # Tree geometry
        if g >= 0.02:
            _draw_branches_and_words(screen, projected_segs, g, dying, maxd, wfont)

            f_scale = min(1.0, max(0.0, (g * 1.2) - 0.9) * 4.0)
            berry_r = max(4, int(6 + g * 4))
            for br, bp in projected_berries:
                draw_flower(screen, bp[0], bp[1], br.kind, berry_r, f_scale)

            _draw_popups(screen, font_xs, projected_segs, g, dying, ticks)

        # HUD
        pname, pcol = get_phase(g, dying)

        draw_title_box(screen, font_lg, font_sm, g, pname, pcol)
        draw_lexicon_panel(screen, font_sm, font_xs, g, dying, ticks, segs)
        draw_signal_matrix(screen, font_xs, g, dying, ticks)

        bar_x, bar_y = 30, HEIGHT - 120
        draw_segmented_bar(
            screen, font_sm, bar_x, bar_y, 250, 15, "ORGANIC INTEGRITY", g, pcol
        )
        sync = (math.sin(ticks * 0.002) * 0.5 + 0.5) if g > 0 else 0.0
        draw_segmented_bar(
            screen,
            font_sm,
            bar_x,
            bar_y + 40,
            250,
            15,
            "NEURAL SYNC",
            sync,
            (194, 49, 201),
        )

        rx = WIDTH - 180
        draw_cyber_crosshair(screen, rx + 70, 70, 40, ticks, pcol)
        draw_rainbow_stream(screen, font_sm, rx, 140, g, ticks)
        draw_bio_scan(screen, font_sm, rx, 230, dying, ticks, pcol)
        draw_controls(screen, font_sm)

        pygame.display.flip()

    tracker.close()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()