"""Room-outline geometry: the single shape extension point.

Everything about room geometry lives here and in the metadata parser. To add
a shape, implement a function that returns the outline polygon (a closed loop
of ``(x, y)`` vertices) from the ``geometry`` dict, and register it in
``_REGISTRY``. The renderer never hardcodes geometry; it only asks this
module for an outline.

Outlines are returned as ``np.ndarray`` of shape ``(k, 2)`` giving the ordered
vertices of a closed polygon (the closing segment back to the first vertex is
implied; callers that need an explicit closed loop can use
:func:`closed_loop`). Curved shapes (circle) are returned as a fine polygon
approximation so a single drawing path handles every shape.
"""

from __future__ import annotations

import math
import warnings
from typing import Any, Callable

import numpy as np

OutlineFn = Callable[[dict[str, Any]], np.ndarray]


class GeometryError(ValueError):
    """Raised when a shape's geometry parameters are missing or invalid."""


def _require(geometry: dict[str, Any], key: str, shape: str) -> float:
    if key not in geometry:
        raise GeometryError(
            f"{shape} geometry is missing required parameter {key!r}; "
            f"got keys {sorted(geometry)}"
        )
    try:
        return float(geometry[key])
    except (TypeError, ValueError):
        raise GeometryError(f"{shape} geometry parameter {key!r} must be a number")


def _rotate(points: np.ndarray, rotation_deg: float) -> np.ndarray:
    if not rotation_deg:
        return points
    theta = math.radians(rotation_deg)
    c, s = math.cos(theta), math.sin(theta)
    rot = np.array([[c, -s], [s, c]])
    return points @ rot.T


def closed_loop(vertices: np.ndarray) -> np.ndarray:
    """Return ``vertices`` with the first point appended, for plotting."""
    if len(vertices) == 0:
        return vertices
    return np.vstack([vertices, vertices[:1]])


def regular_polygon(n: int, circumradius: float, rotation_deg: float = 0.0) -> np.ndarray:
    """Vertices of a regular ``n``-gon, one vertex pointing up by default.

    Vertices are at angles ``rotation_deg + 90 + k*360/n`` degrees at distance
    ``circumradius`` from the origin, matching METADATA_FORMAT.md.
    """
    angles = np.radians(rotation_deg + 90.0 + np.arange(n) * (360.0 / n))
    return np.column_stack([circumradius * np.cos(angles), circumradius * np.sin(angles)])


# --- Implemented shapes ---------------------------------------------------

def _rectangle(geometry: dict[str, Any]) -> np.ndarray:
    hw = _require(geometry, "half_width", "rectangle")
    hh = _require(geometry, "half_height", "rectangle")
    verts = np.array([
        [-hw, -hh],
        [hw, -hh],
        [hw, hh],
        [-hw, hh],
    ])
    return _rotate(verts, float(geometry.get("rotation_deg", 0.0)))


def _parallelogram(geometry: dict[str, Any]) -> np.ndarray:
    hw = _require(geometry, "half_width", "parallelogram")
    hh = _require(geometry, "half_height", "parallelogram")
    shear = float(geometry.get("shear", 0.0))
    # Counter-clockwise from bottom-left; top edge shifted by +/- shear.
    verts = np.array([
        [-hw - shear, -hh],
        [hw - shear, -hh],
        [hw + shear, hh],
        [-hw + shear, hh],
    ])
    return _rotate(verts, float(geometry.get("rotation_deg", 0.0)))


# --- Stubs for shapes to be implemented later -----------------------------
# These are intentionally minimal. Each raises NotImplementedError so a
# future effort gets a clear, actionable message. The renderer catches this
# and warns-and-skips the outline, so animations still run meanwhile.

def _square(geometry: dict[str, Any]) -> np.ndarray:
    # TODO: implement outline. Expected param: half_side.
    #   half = _require(geometry, "half_side", "square")
    #   return _rotate(np.array([[-half,-half],[half,-half],[half,half],[-half,half]]),
    #                  geometry.get("rotation_deg", 0.0))
    raise NotImplementedError("square outline not implemented yet")


def _circle(geometry: dict[str, Any]) -> np.ndarray:
    # TODO: implement outline as a fine polygon approximation.
    #   radius = _require(geometry, "radius", "circle")
    #   t = np.linspace(0, 2*np.pi, 128, endpoint=False)
    #   return np.column_stack([radius*np.cos(t), radius*np.sin(t)])
    raise NotImplementedError("circle outline not implemented yet")


def _triangle(geometry: dict[str, Any]) -> np.ndarray:
    # TODO: implement. Expected param: circumradius. Use regular_polygon(3, ...).
    raise NotImplementedError("triangle outline not implemented yet")


def _hexagon(geometry: dict[str, Any]) -> np.ndarray:
    # TODO: implement. Expected param: circumradius. Use regular_polygon(6, ...).
    raise NotImplementedError("hexagon outline not implemented yet")


def _octagon(geometry: dict[str, Any]) -> np.ndarray:
    # TODO: implement. Expected param: circumradius. Use regular_polygon(8, ...).
    raise NotImplementedError("octagon outline not implemented yet")


_REGISTRY: dict[str, OutlineFn] = {
    "rectangle": _rectangle,
    "parallelogram": _parallelogram,
    # Stubs — fill these in and they light up automatically.
    "square": _square,
    "circle": _circle,
    "triangle": _triangle,
    "hexagon": _hexagon,
    "octagon": _octagon,
}


def known_shapes() -> list[str]:
    return sorted(_REGISTRY)


def outline(shape: str | None, geometry: dict[str, Any]) -> np.ndarray | None:
    """Return the outline polygon for ``shape``, or ``None`` to skip drawing.

    Returns ``None`` (and warns) when the shape is unknown or its outline is
    not implemented yet, so the animation degrades gracefully. Raises
    :class:`GeometryError` only when a *known, implemented* shape has bad
    parameters, since that is a real user error worth surfacing.
    """
    if not shape:
        return None
    fn = _REGISTRY.get(shape.lower())
    if fn is None:
        warnings.warn(
            f"unknown shape {shape!r}; skipping room outline. "
            f"Known shapes: {known_shapes()}",
            stacklevel=2,
        )
        return None
    try:
        return fn(geometry)
    except NotImplementedError as exc:
        warnings.warn(f"{exc}; skipping room outline.", stacklevel=2)
        return None


def bounds(
    shape: str | None,
    geometry: dict[str, Any],
    positions: np.ndarray | None = None,
    margin: float = 0.5,
) -> tuple[float, float, float, float]:
    """Axis limits ``(xmin, xmax, ymin, ymax)`` for the plot.

    Uses the outline when available, else the extent of ``positions``, else a
    small default box. ``margin`` (metres) is added on every side.
    """
    poly = None
    try:
        poly = outline(shape, geometry)
    except GeometryError:
        poly = None

    xs: list[float] = []
    ys: list[float] = []
    if poly is not None and len(poly):
        xs += [float(poly[:, 0].min()), float(poly[:, 0].max())]
        ys += [float(poly[:, 1].min()), float(poly[:, 1].max())]
    if positions is not None and positions.size:
        xs += [float(positions[..., 0].min()), float(positions[..., 0].max())]
        ys += [float(positions[..., 1].min()), float(positions[..., 1].max())]
    if not xs:
        xs, ys = [-1.0, 1.0], [-1.0, 1.0]
    return (min(xs) - margin, max(xs) + margin, min(ys) - margin, max(ys) + margin)
