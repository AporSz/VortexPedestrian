"""Tests for the shape outline registry."""

import warnings

import numpy as np
import pytest

from pedanim import geometry
from pedanim.geometry import GeometryError


def test_rectangle_outline():
    poly = geometry.outline("rectangle", {"half_width": 2.0, "half_height": 1.0})
    assert poly.shape == (4, 2)
    assert float(poly[:, 0].min()) == -2.0
    assert float(poly[:, 0].max()) == 2.0
    assert float(poly[:, 1].min()) == -1.0
    assert float(poly[:, 1].max()) == 1.0


def test_parallelogram_zero_shear_is_rectangle():
    rect = geometry.outline("rectangle", {"half_width": 2.0, "half_height": 1.0})
    para = geometry.outline("parallelogram", {"half_width": 2.0, "half_height": 1.0, "shear": 0.0})
    np.testing.assert_allclose(np.sort(rect, axis=0), np.sort(para, axis=0))


def test_parallelogram_shear_shifts_top_edge():
    poly = geometry.outline("parallelogram", {"half_width": 2.0, "half_height": 1.0, "shear": 0.5})
    # top vertices (y>0) shifted +0.5 in x; bottom (y<0) shifted -0.5
    top = poly[poly[:, 1] > 0]
    bottom = poly[poly[:, 1] < 0]
    np.testing.assert_allclose(sorted(top[:, 0]), [-1.5, 2.5])
    np.testing.assert_allclose(sorted(bottom[:, 0]), [-2.5, 1.5])


def test_rectangle_missing_param_raises():
    with pytest.raises(GeometryError, match="missing required parameter"):
        geometry.outline("rectangle", {"half_width": 2.0})


def test_unknown_shape_warns_and_skips():
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        poly = geometry.outline("dodecahedron", {})
    assert poly is None
    assert any("unknown shape" in str(x.message) for x in w)


def test_stub_shapes_warn_and_skip():
    for shape in ("square", "circle", "triangle", "hexagon", "octagon"):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            poly = geometry.outline(shape, {"circumradius": 1.0, "radius": 1.0, "half_side": 1.0})
        assert poly is None, shape
        assert any("not implemented" in str(x.message) for x in w), shape


def test_none_shape_returns_none():
    assert geometry.outline(None, {}) is None


def test_regular_polygon_points_up():
    poly = geometry.regular_polygon(3, 1.0)
    # first vertex points up (+y) at the top
    np.testing.assert_allclose(poly[0], [0.0, 1.0], atol=1e-12)


def test_closed_loop():
    poly = geometry.outline("rectangle", {"half_width": 1.0, "half_height": 1.0})
    loop = geometry.closed_loop(poly)
    assert loop.shape == (5, 2)
    np.testing.assert_allclose(loop[0], loop[-1])


def test_bounds_uses_outline():
    xmin, xmax, ymin, ymax = geometry.bounds(
        "rectangle", {"half_width": 2.0, "half_height": 1.0}, margin=0.5
    )
    assert xmin == -2.5 and xmax == 2.5
    assert ymin == -1.5 and ymax == 1.5


def test_bounds_falls_back_to_positions():
    pos = np.array([[[0.0, 0.0], [3.0, 4.0]]])  # (1 frame, 2 peds, 2)
    xmin, xmax, ymin, ymax = geometry.bounds(None, {}, positions=pos, margin=1.0)
    assert xmin == -1.0 and xmax == 4.0
    assert ymin == -1.0 and ymax == 5.0
