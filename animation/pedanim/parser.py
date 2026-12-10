"""Positions-file parsing.

The simulation writes one line per pedestrian per frame, tab-separated
``x\\ty\\tvx\\tvy\\ttype``, with frames concatenated and no separator. Each
frame is exactly ``N`` consecutive lines. This module turns such a file into
a ``(frames, N, 5)`` numpy array.
"""

from __future__ import annotations

import numpy as np

# Column indices into the per-pedestrian record.
X, Y, VX, VY, TYPE = 0, 1, 2, 3, 4
N_FIELDS = 5


class FrameParseError(ValueError):
    """Raised for malformed positions input."""


def parse_text(text: str, n: int) -> np.ndarray:
    """Parse concatenated position frames from text.

    Parameters
    ----------
    text : str
        Whole positions-file contents.
    n : int
        Pedestrians per frame (lines per frame).

    Returns
    -------
    np.ndarray
        Shape ``(frames, n, 5)``, dtype float64. The last column is ``type``
        kept as a float (+1.0 / -1.0) for convenience.

    Raises
    ------
    FrameParseError
        If ``n`` is not positive, the file is empty, a line has the wrong
        number of fields, a field is non-numeric, or the total line count is
        not an exact multiple of ``n``.
    """
    if n <= 0:
        raise FrameParseError(f"N must be positive, got {n}")

    rows: list[tuple[float, float, float, float, float]] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue  # tolerate stray blank lines (e.g. trailing newline)
        fields = line.split("\t")
        if len(fields) != N_FIELDS:
            # Fall back to any-whitespace split before giving up, so files
            # written with spaces are still readable.
            fields = line.split()
        if len(fields) != N_FIELDS:
            raise FrameParseError(
                f"line {lineno}: expected {N_FIELDS} fields "
                f"(x y vx vy type), got {len(fields)}: {raw!r}"
            )
        try:
            rec = tuple(float(f) for f in fields)
        except ValueError as exc:
            raise FrameParseError(f"line {lineno}: non-numeric field: {raw!r}") from exc
        rows.append(rec)  # type: ignore[arg-type]

    if not rows:
        raise FrameParseError("positions file is empty (no data lines)")

    total = len(rows)
    if total % n != 0:
        raise FrameParseError(
            f"line count {total} is not a multiple of N={n}; "
            f"the file would split into {total / n:.3f} frames. "
            "Check that N matches the simulation."
        )

    frames = total // n
    arr = np.asarray(rows, dtype=np.float64)
    return arr.reshape(frames, n, N_FIELDS)


def parse_file(path: str, n: int) -> np.ndarray:
    """Parse a positions file from disk. See :func:`parse_text`."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            text = fh.read()
    except FileNotFoundError:
        raise FrameParseError(f"positions file not found: {path}")
    except OSError as exc:
        raise FrameParseError(f"could not read positions file {path}: {exc}") from exc
    return parse_text(text, n)
