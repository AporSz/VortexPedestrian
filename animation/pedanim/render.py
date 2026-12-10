"""Rendering: turn parsed frames + metadata into an animation.

Uses matplotlib FuncAnimation. Pedestrians are drawn as true-radius circles
(data coordinates, equal aspect), coloured by turning type, with per-frame
velocity arrows and the room outline from :mod:`pedanim.geometry`. This module
contains no hardcoded room geometry; it only asks ``geometry`` for an outline.
"""

from __future__ import annotations

import os
import shutil
import warnings
from dataclasses import dataclass

import numpy as np

from . import geometry, parser
from .metadata import Metadata

# Colours for the two turning preferences.
COLOR_CCW = "#1f77b4"  # +1
COLOR_CW = "#d62728"   # -1


@dataclass
class RenderOptions:
    fps: int = 10
    arrow_scale: float = 0.3      # seconds of velocity drawn as arrow length
    trail_frames: int = 0         # number of past frames to draw as a fading trail
    dpi: int = 120
    figsize: tuple[float, float] = (8.0, 6.0)
    title: str | None = None


class RenderError(RuntimeError):
    pass


def _ped_colors(types: np.ndarray) -> list[str]:
    return [COLOR_CCW if t >= 0 else COLOR_CW for t in types]


def build_animation(frames: np.ndarray, meta: Metadata, opts: RenderOptions):
    """Build a matplotlib Figure + FuncAnimation for the given frames.

    Returns ``(fig, anim)``. Imports matplotlib lazily so the parser/metadata
    layers (and their tests) do not require it.
    """
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation
    from matplotlib.collections import PatchCollection
    from matplotlib.lines import Line2D
    from matplotlib.patches import Circle, Polygon

    n_frames, n_peds, _ = frames.shape
    xy = frames[:, :, (parser.X, parser.Y)]       # (F, N, 2)
    vel = frames[:, :, (parser.VX, parser.VY)]    # (F, N, 2)
    types = frames[0, :, parser.TYPE]
    colors = _ped_colors(types)

    fig, ax = plt.subplots(figsize=opts.figsize)
    ax.set_aspect("equal")
    xmin, xmax, ymin, ymax = geometry.bounds(meta.shape, meta.geometry, positions=xy)
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_xlabel(f"x [{meta.units}]")
    ax.set_ylabel(f"y [{meta.units}]")

    # Room outline (data coordinates). None -> skip, already warned.
    poly = geometry.outline(meta.shape, meta.geometry)
    if poly is not None and len(poly):
        ax.add_patch(
            Polygon(poly, closed=True, fill=False, edgecolor="black", lw=1.5, zorder=1)
        )

    # Pedestrians as true-radius circle patches.
    circles = [
        Circle((0.0, 0.0), radius=meta.r_ped, color=colors[i], alpha=0.85, zorder=3)
        for i in range(n_peds)
    ]
    patch_coll = PatchCollection(circles, match_original=True, zorder=3)
    ax.add_collection(patch_coll)

    # Velocity arrows via quiver. Length ~ arrow_scale seconds of travel.
    quiv = ax.quiver(
        xy[0, :, 0], xy[0, :, 1], vel[0, :, 0], vel[0, :, 1],
        color="black", angles="xy", scale_units="xy",
        scale=1.0 / max(opts.arrow_scale, 1e-9),
        width=0.004, zorder=4,
    )

    trails: list[Line2D] = []
    if opts.trail_frames > 0:
        for i in range(n_peds):
            (ln,) = ax.plot([], [], color=colors[i], lw=1.0, alpha=0.4, zorder=2)
            trails.append(ln)

    legend_handles = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor=COLOR_CCW,
               markersize=10, label="CCW (+1)"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=COLOR_CW,
               markersize=10, label="CW (\u22121)"),
    ]
    ax.legend(handles=legend_handles, loc="upper right", framealpha=0.9)

    time_text = ax.text(0.02, 0.98, "", transform=ax.transAxes, va="top", fontsize=10)

    base_title = opts.title or (
        f"{meta.shape or 'unknown shape'}  N={n_peds}"
    )
    ax.set_title(base_title)

    def _set_circle_offsets(frame_idx: int) -> None:
        for i, c in enumerate(circles):
            c.center = (xy[frame_idx, i, 0], xy[frame_idx, i, 1])
        patch_coll.set_paths(circles)

    def init():
        _set_circle_offsets(0)
        quiv.set_offsets(xy[0])
        quiv.set_UVC(vel[0, :, 0], vel[0, :, 1])
        for ln in trails:
            ln.set_data([], [])
        time_text.set_text("")
        return [patch_coll, quiv, time_text, *trails]

    def update(frame_idx: int):
        _set_circle_offsets(frame_idx)
        quiv.set_offsets(xy[frame_idx])
        quiv.set_UVC(vel[frame_idx, :, 0], vel[frame_idx, :, 1])
        if trails:
            lo = max(0, frame_idx - opts.trail_frames)
            for i, ln in enumerate(trails):
                ln.set_data(xy[lo:frame_idx + 1, i, 0], xy[lo:frame_idx + 1, i, 1])
        t = frame_idx * meta.frame_period_s
        time_text.set_text(f"t = {t:6.1f} s   frame {frame_idx + 1}/{n_frames}")
        return [patch_coll, quiv, time_text, *trails]

    anim = FuncAnimation(
        fig, update, frames=n_frames, init_func=init,
        interval=1000.0 / max(opts.fps, 1), blit=False,
    )
    return fig, anim


def _writer_for(output_path: str, fps: int):
    """Pick a matplotlib writer based on extension and tool availability."""
    from matplotlib.animation import FFMpegWriter, PillowWriter

    ext = os.path.splitext(output_path)[1].lower()
    have_ffmpeg = shutil.which("ffmpeg") is not None

    if ext in (".mp4", ".mov", ".mkv", ".webm"):
        if not have_ffmpeg:
            raise RenderError(
                f"output '{output_path}' needs ffmpeg, which was not found on PATH. "
                "Install ffmpeg or choose a .gif output."
            )
        return FFMpegWriter(fps=fps)
    if ext == ".gif":
        return PillowWriter(fps=fps)
    raise RenderError(
        f"unsupported output extension {ext!r}; use .mp4 or .gif"
    )


def resolve_output_path(output: str | None, positions_path: str) -> str:
    """Decide the output path: honour an explicit one, else auto-pick format.

    With no explicit output, prefer MP4 when ffmpeg is present, else GIF, next
    to the positions file.
    """
    if output:
        return output
    base = os.path.splitext(os.path.basename(positions_path))[0]
    ext = ".mp4" if shutil.which("ffmpeg") else ".gif"
    return os.path.join(os.path.dirname(positions_path) or ".", base + ext)


def save(fig, anim, output_path: str, fps: int, dpi: int) -> None:
    writer = _writer_for(output_path, fps)
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    anim.save(output_path, writer=writer, dpi=dpi)


def show(fig) -> None:
    import matplotlib.pyplot as plt
    plt.show()
