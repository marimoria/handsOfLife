"""
tree.py
L-system expansion and 3D tree geometry.

Functions:
    build_tree(iters, dying) -> (list[Branch], list[Berry], int)

Classes:
    Branch  - one directed segment of the tree skeleton.
    Berry   - a decorative flower attached to the tree.
"""

import math
import random

from constants import (
    RULES,
    LIFE_WORDS,
    DEATH_WORDS,
    L_ANG,
    MAX_SEG,
    MAX_BERRY,
)


class Branch:
    """One directed segment of the tree skeleton."""

    __slots__ = (
        "x1",
        "y1",
        "z1",
        "x2",
        "y2",
        "z2",
        "mx",
        "my",
        "mz",
        "depth",
        "word",
        "is_leaf",
        "dr",
    )

    def __init__(
        self,
        x1: float,
        y1: float,
        z1: float,
        x2: float,
        y2: float,
        z2: float,
        depth: int,
        word: str,
    ) -> None:
        self.x1, self.y1, self.z1 = x1, y1, z1
        self.x2, self.y2, self.z2 = x2, y2, z2
        self.mx = (x1 + x2) / 2
        self.my = (y1 + y2) / 2
        self.mz = (z1 + z2) / 2
        self.depth = depth
        self.word = word
        self.is_leaf = False
        self.dr = 0.0  # depth ratio (0 = trunk, 1 = tip)


class Berry:
    """A decorative flower/berry attached to the tree."""

    __slots__ = ("x", "y", "z", "kind")

    def __init__(self, x: float, y: float, z: float, kind: str) -> None:
        self.x, self.y, self.z = x, y, z
        self.kind = kind  # "A": magenta flower, "B": blue flower


def _expand(word: str, rng: random.Random) -> str:
    """Apply one generation of L-system rules stochastically."""
    out: list[str] = []
    for ch in word:
        if ch not in RULES:
            out.append(ch)
            continue
        threshold = rng.random()
        cumulative = 0.0
        for rule, prob in RULES[ch]:
            cumulative += prob
            if cumulative > threshold:
                out.append(rule)
                break
        else:
            out.append(RULES[ch][-1][0])
    return "".join(out)


def build_tree(
    iters: int,
    dying: bool,
) -> tuple[list[Branch], list[Berry], int]:
    """
    Expand the L-system for iters generations and convert the resulting
    string into 3D Branch and Berry objects.

    Returns a tuple of (segs, berries, max_d) where max_d is the maximum
    branching depth reached, used for colour gradients.
    """
    pool = DEATH_WORDS if dying else LIFE_WORDS

    exp_rng = random.Random(42)
    lstring = "X"
    for _ in range(iters):
        lstring = _expand(lstring, exp_rng)
        if len(lstring) > 12_000:
            break

    walk_rng = random.Random(43)
    ang_r = math.radians(L_ANG)
    seg_len = 0.28 / max(1.0, iters * 2.8)

    x = y = z = 0.0
    angle: float = math.pi / 2
    depth: int = 0
    max_d: int = 0
    stack: list = []
    segs: list[Branch] = []
    berries: list[Berry] = []

    def _forward() -> None:
        nonlocal x, y
        if len(segs) >= MAX_SEG:
            return
        nx = x + math.cos(angle) * seg_len
        ny = y + math.sin(angle) * seg_len
        word_index = (depth * 17 + len(segs) * 3) % len(pool)
        segs.append(Branch(x, y, z, nx, ny, z, depth, pool[word_index]))
        x, y = nx, ny

    for ch in lstring:
        if len(segs) >= MAX_SEG and len(berries) >= MAX_BERRY:
            break
        if ch == "F":
            _forward()
        elif ch == "X":
            pass
        elif ch == "A" and len(berries) < MAX_BERRY:
            berries.append(Berry(x, y, z, "A"))
        elif ch == "B" and len(berries) < MAX_BERRY:
            berries.append(Berry(x, y, z, "B"))
        elif ch == "+":
            angle += ang_r * (0.9 + walk_rng.random() * 0.2)
        elif ch == "-":
            angle -= ang_r * (0.9 + walk_rng.random() * 0.2)
        elif ch == "[":
            stack.append((x, y, z, angle, depth))
            depth += 1
            max_d = max(max_d, depth)
            z += (walk_rng.random() - 0.5) * seg_len * 4.0
        elif ch == "]":
            x, y, z, angle, depth = stack.pop()

    endpoints = {(round(s.x1, 5), round(s.y1, 5)) for s in segs}
    for seg in segs:
        seg.is_leaf = (round(seg.x2, 5), round(seg.y2, 5)) not in endpoints
        seg.dr = seg.depth / max(1, max_d)

    return segs, berries, max_d