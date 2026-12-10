"""Metadata / shape contract parsing.

The animation tool owns the metadata contract documented in
``METADATA_FORMAT.md``. This module is the single place that reads it, so the
rest of the code never has to know how metadata is stored on disk.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, replace
from typing import Any

# Documented defaults (see METADATA_FORMAT.md). Mirrors main.c constants.
DEFAULT_DT = 0.01
DEFAULT_WFPOS_S = 0.5
DEFAULT_R_PED = 0.25
DEFAULT_UNITS = "m"

META_SUFFIX = ".meta.json"
SHARED_META_NAME = "shape.meta.json"


class MetadataError(ValueError):
    """Raised when a metadata file exists but is malformed."""


@dataclass
class Metadata:
    """Everything the renderer needs besides the raw positions."""

    shape: str | None
    n: int
    geometry: dict[str, Any] = field(default_factory=dict)
    dt: float = DEFAULT_DT
    wfpos_s: float = DEFAULT_WFPOS_S
    r_ped: float = DEFAULT_R_PED
    units: str = DEFAULT_UNITS
    source: str | None = None  # path it was loaded from, or None if synthesized

    @property
    def frame_period_s(self) -> float:
        """Wall-clock seconds between two stored frames."""
        return self.wfpos_s


def _coerce(d: dict[str, Any], source: str | None) -> Metadata:
    """Validate and build a Metadata from a parsed JSON dict."""
    if not isinstance(d, dict):
        raise MetadataError(
            f"metadata must be a JSON object, got {type(d).__name__}"
            + (f" in {source}" if source else "")
        )

    if "N" not in d:
        raise MetadataError(
            "metadata is missing required field 'N'"
            + (f" in {source}" if source else "")
        )
    try:
        n = int(d["N"])
    except (TypeError, ValueError):
        raise MetadataError(f"metadata field 'N' must be an integer, got {d['N']!r}")
    if n <= 0:
        raise MetadataError(f"metadata field 'N' must be positive, got {n}")

    shape = d.get("shape")
    if shape is not None:
        shape = str(shape).strip().lower()

    geometry = d.get("geometry", {})
    if not isinstance(geometry, dict):
        raise MetadataError("metadata field 'geometry' must be an object")

    def _num(key: str, default: float) -> float:
        if key not in d:
            return default
        try:
            return float(d[key])
        except (TypeError, ValueError):
            raise MetadataError(f"metadata field {key!r} must be a number, got {d[key]!r}")

    return Metadata(
        shape=shape,
        n=n,
        geometry=geometry,
        dt=_num("dt", DEFAULT_DT),
        wfpos_s=_num("wfPos_s", DEFAULT_WFPOS_S),
        r_ped=_num("r_ped", DEFAULT_R_PED),
        units=str(d.get("units", DEFAULT_UNITS)),
        source=source,
    )


def loads(text: str, source: str | None = None) -> Metadata:
    """Parse metadata from a JSON string."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise MetadataError(
            f"invalid JSON in metadata{f' {source}' if source else ''}: {exc}"
        ) from exc
    return _coerce(data, source)


def meta_path_for(positions_path: str) -> str:
    """Per-file metadata path for a positions file.

    ``.../positions_N18_rep0.txt`` -> ``.../positions_N18_rep0.meta.json``
    """
    base, _ext = os.path.splitext(positions_path)
    return base + META_SUFFIX


def find_metadata_file(positions_path: str) -> str | None:
    """Locate a metadata file for a positions file.

    Preference order: the per-file sidecar, then a shared ``shape.meta.json``
    in the same directory. Returns ``None`` if neither exists.
    """
    per_file = meta_path_for(positions_path)
    if os.path.isfile(per_file):
        return per_file
    shared = os.path.join(os.path.dirname(positions_path), SHARED_META_NAME)
    if os.path.isfile(shared):
        return shared
    return None


def load_for_positions(positions_path: str) -> Metadata | None:
    """Load metadata for a positions file, or ``None`` if none is found."""
    path = find_metadata_file(positions_path)
    if path is None:
        return None
    with open(path, "r", encoding="utf-8") as fh:
        return loads(fh.read(), source=path)


def infer_shape_from_path(positions_path: str) -> str | None:
    """Best-effort shape name from the ``<shape>/positions/`` layout."""
    parts = os.path.normpath(positions_path).split(os.sep)
    try:
        i = parts.index("positions")
    except ValueError:
        return None
    if i == 0:
        return None
    return parts[i - 1].lower()


def resolve(
    positions_path: str,
    *,
    cli_n: int | None = None,
    cli_shape: str | None = None,
    cli_geometry: dict[str, Any] | None = None,
) -> Metadata:
    """Produce the Metadata to use, merging the sidecar file with CLI overrides.

    Order of precedence (highest first): explicit CLI values, then the
    metadata file, then inference/defaults. Degrades gracefully: with no
    metadata file and no shape, returns a Metadata whose ``shape`` is ``None``
    so the renderer simply skips the outline.
    """
    meta = load_for_positions(positions_path)

    if meta is None:
        if cli_n is None:
            raise MetadataError(
                "no metadata file found next to\n  "
                f"{positions_path}\n"
                "and no -N/--num-peds given. Supply -N with the number of "
                "pedestrians per frame (and optionally --shape)."
            )
        shape = cli_shape or infer_shape_from_path(positions_path)
        return Metadata(
            shape=shape.lower() if shape else None,
            n=cli_n,
            geometry=dict(cli_geometry or {}),
            source=None,
        )

    overrides: dict[str, Any] = {}
    if cli_n is not None:
        overrides["n"] = cli_n
    if cli_shape is not None:
        overrides["shape"] = cli_shape.lower()
    if cli_geometry:
        merged = dict(meta.geometry)
        merged.update(cli_geometry)
        overrides["geometry"] = merged
    if overrides:
        meta = replace(meta, **overrides)
    return meta
