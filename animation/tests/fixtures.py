"""Tiny synthetic fixtures. No real simulation output is needed to develop.

Generates a small concatenated positions file plus its metadata for a known
shape. Used by the tests and by ``make_fixtures.py`` to write example files
on disk for a manual render.
"""

from __future__ import annotations

import json

# A rectangle fixture: N=3 pedestrians, 2 frames. Tab-separated x y vx vy type.
RECTANGLE_META = {
    "shape": "rectangle",
    "N": 3,
    "dt": 0.01,
    "wfPos_s": 0.5,
    "r_ped": 0.25,
    "units": "m",
    "geometry": {"half_width": 5.685, "half_height": 3.35},
}

RECTANGLE_POSITIONS = (
    # frame 0: 3 pedestrians (two CCW, one CW)
    "0.000000\t0.000000\t1.000000\t0.000000\t1\n"
    "1.000000\t1.000000\t0.000000\t1.000000\t1\n"
    "-1.000000\t-1.000000\t-1.000000\t0.000000\t-1\n"
    # frame 1
    "0.100000\t0.000000\t1.000000\t0.100000\t1\n"
    "1.000000\t1.100000\t-0.100000\t1.000000\t1\n"
    "-1.100000\t-1.000000\t-1.000000\t0.050000\t-1\n"
)

PARALLELOGRAM_META = {
    "shape": "parallelogram",
    "N": 2,
    "dt": 0.01,
    "wfPos_s": 0.5,
    "r_ped": 0.25,
    "units": "m",
    "geometry": {"half_width": 5.685, "half_height": 3.35, "shear": 1.5},
}

PARALLELOGRAM_POSITIONS = (
    "0.500000\t0.500000\t1.000000\t0.000000\t1\n"
    "-0.500000\t-0.500000\t-1.000000\t0.000000\t-1\n"
    "0.600000\t0.500000\t1.000000\t0.000000\t1\n"
    "-0.600000\t-0.500000\t-1.000000\t0.000000\t-1\n"
)


def meta_json(meta: dict) -> str:
    return json.dumps(meta, indent=2)
