#!/usr/bin/env python3
"""Render an animation of a pedestrian-dynamics positions file.

Reads a positions file produced by the C simulation (plus its sidecar
metadata, see METADATA_FORMAT.md) and renders an animation of the pedestrians
moving inside the room, saved as MP4 (if ffmpeg is available) or GIF.

Examples
--------
    python animate.py ../simulation_output/parallelogram/positions/positions_N18_rep0.txt
    python animate.py path/to/positions_N10_rep0.txt --show
    python animate.py path/to/positions_N10_rep0.txt -o out.gif --fps 15 --trail 20

With no metadata file present, supply -N (and optionally --shape):
    python animate.py positions_N10_rep0.txt -N 10 --shape rectangle \
        --geom half_width=5.685 --geom half_height=3.35
"""

from __future__ import annotations

import argparse
import sys

from pedanim import geometry, metadata, parser, render


def _parse_geom(pairs: list[str] | None) -> dict:
    """Parse repeated ``--geom key=value`` options into a geometry dict."""
    out: dict[str, float] = {}
    for item in pairs or []:
        if "=" not in item:
            raise SystemExit(f"--geom expects key=value, got {item!r}")
        key, val = item.split("=", 1)
        try:
            out[key.strip()] = float(val)
        except ValueError:
            raise SystemExit(f"--geom value for {key!r} must be a number, got {val!r}")
    return out


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Animate a pedestrian-dynamics positions file.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("positions", help="path to a positions_N*_rep*.txt file")
    p.add_argument("-o", "--output",
                   help="output path (.mp4 or .gif). Default: next to input, "
                        "mp4 if ffmpeg is available else gif.")
    p.add_argument("--show", action="store_true",
                   help="open an interactive preview window instead of/after saving")
    p.add_argument("--no-save", action="store_true",
                   help="do not write a file (use with --show)")
    p.add_argument("-N", "--num-peds", type=int, default=None,
                   help="pedestrians per frame; required if no metadata file exists")
    p.add_argument("--shape", default=None,
                   help=f"room shape override. Known: {geometry.known_shapes()}")
    p.add_argument("--geom", action="append", metavar="KEY=VALUE",
                   help="geometry parameter override (repeatable), e.g. --geom half_width=5.685")
    p.add_argument("--fps", type=int, default=10, help="frames per second (default 10)")
    p.add_argument("--trail", type=int, default=0, dest="trail_frames",
                   help="draw fading trajectory tails of this many past frames")
    p.add_argument("--arrow-scale", type=float, default=0.3,
                   help="velocity-arrow length in seconds of travel (default 0.3)")
    p.add_argument("--dpi", type=int, default=120, help="output resolution (default 120)")
    p.add_argument("--max-frames", type=int, default=None,
                   help="cap the number of frames rendered (useful for quick previews)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)

    try:
        meta = metadata.resolve(
            args.positions,
            cli_n=args.num_peds,
            cli_shape=args.shape,
            cli_geometry=_parse_geom(args.geom),
        )
    except metadata.MetadataError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    try:
        frames = parser.parse_file(args.positions, meta.n)
    except parser.FrameParseError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.max_frames is not None:
        frames = frames[: args.max_frames]

    print(
        f"loaded {frames.shape[0]} frames, N={meta.n}, shape={meta.shape or 'unknown'}"
        + (f" (metadata: {meta.source})" if meta.source else " (no metadata file)")
    )

    opts = render.RenderOptions(
        fps=args.fps,
        arrow_scale=args.arrow_scale,
        trail_frames=args.trail_frames,
        dpi=args.dpi,
    )

    try:
        fig, anim = render.build_animation(frames, meta, opts)
    except geometry.GeometryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not args.no_save:
        out = render.resolve_output_path(args.output, args.positions)
        try:
            print(f"writing {out} ...")
            render.save(fig, anim, out, fps=args.fps, dpi=args.dpi)
            print(f"done: {out}")
        except render.RenderError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    if args.show:
        render.show(fig)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
