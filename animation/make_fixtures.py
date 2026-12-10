#!/usr/bin/env python3
"""Write small synthetic positions + metadata files to disk.

Produces a tiny per-shape dataset (rectangle and parallelogram) under a
chosen directory, following the layout and metadata contract in
METADATA_FORMAT.md. Useful to try the renderer without real simulation
output.

Usage:
    python make_fixtures.py [output_dir]   # default: ./_demo_output
"""

from __future__ import annotations

import math
import os
import sys

from tests import fixtures


def _orbit_frames(n: int, n_frames: int, half_w: float, half_h: float) -> str:
    """Generate CCW-orbiting pedestrians so the demo visibly rotates."""
    lines = []
    radius = 0.4 * min(half_w, half_h)
    speed = 1.0
    for f in range(n_frames):
        for i in range(n):
            phase = 2 * math.pi * i / n
            ang = phase + 0.05 * f
            x = radius * math.cos(ang)
            y = radius * math.sin(ang)
            vx = -speed * math.sin(ang)
            vy = speed * math.cos(ang)
            typ = 1 if i % 5 != 0 else -1
            lines.append(f"{x:.6f}\t{y:.6f}\t{vx:.6f}\t{vy:.6f}\t{typ}")
    return "\n".join(lines) + "\n"


def write_shape(root: str, meta: dict, positions_text: str) -> str:
    shape = meta["shape"]
    d = os.path.join(root, shape, "positions")
    os.makedirs(d, exist_ok=True)
    base = f"positions_N{meta['N']}_rep0"
    pos_path = os.path.join(d, base + ".txt")
    meta_path = os.path.join(d, base + ".meta.json")
    with open(pos_path, "w", encoding="utf-8") as fh:
        fh.write(positions_text)
    with open(meta_path, "w", encoding="utf-8") as fh:
        fh.write(fixtures.meta_json(meta))
    return pos_path


def main(argv: list[str]) -> int:
    root = argv[1] if len(argv) > 1 else "_demo_output"

    # Rectangle: a richer orbiting demo (N=12, 120 frames).
    rect_meta = dict(fixtures.RECTANGLE_META)
    rect_meta["N"] = 12
    g = rect_meta["geometry"]
    rect_text = _orbit_frames(12, 120, g["half_width"], g["half_height"])
    p1 = write_shape(root, rect_meta, rect_text)

    # Parallelogram orbiting demo (N=10, 120 frames).
    para_meta = dict(fixtures.PARALLELOGRAM_META)
    para_meta["N"] = 10
    pg = para_meta["geometry"]
    para_text = _orbit_frames(10, 120, pg["half_width"], pg["half_height"])
    p2 = write_shape(root, para_meta, para_text)

    print("wrote:")
    print(" ", p1)
    print(" ", p2)
    print(f"\nTry:\n  python animate.py {p1} --show")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
