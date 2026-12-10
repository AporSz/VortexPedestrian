# Pedestrian animation

Renders an animation of pedestrians moving inside the simulation room from the
C simulation's position-output files. Pure consumer of the simulation output:
it reads a positions file plus a sidecar metadata file and writes an MP4 or GIF.

The shape/metadata contract this tool consumes is documented in
[`METADATA_FORMAT.md`](METADATA_FORMAT.md). **A future simulation change that
adds room shapes must write metadata conforming to that file.**

## Install

Python 3.8+ and (for MP4 output) `ffmpeg` on your PATH. GIF output needs only
Pillow.

```sh
cd animation
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```sh
# Simplest: metadata sidecar is found automatically next to the positions file.
python animate.py ../simulation_output/parallelogram/positions/positions_N18_rep0.txt

# Interactive preview (no file written):
python animate.py <positions.txt> --show --no-save

# Choose output path/format and playback options:
python animate.py <positions.txt> -o out.gif --fps 15 --trail 20 --arrow-scale 0.4
```

Output format follows the `-o` extension (`.mp4` or `.gif`). With no `-o`, the
tool writes next to the input as `.mp4` if `ffmpeg` is available, else `.gif`.

### No metadata file?

The tool degrades gracefully. Supply the pedestrian count per frame with `-N`,
and optionally the shape and its geometry:

```sh
python animate.py positions_N10_rep0.txt -N 10 \
    --shape rectangle --geom half_width=5.685 --geom half_height=3.35
```

If the shape is unknown or missing, pedestrians and velocity arrows still
render; only the room outline is skipped (with a warning).

### Options

| Option            | Meaning                                                        |
|-------------------|----------------------------------------------------------------|
| `-o, --output`    | Output path; extension picks MP4 or GIF.                       |
| `--show`          | Open an interactive preview window.                            |
| `--no-save`       | Do not write a file (use with `--show`).                       |
| `-N, --num-peds`  | Pedestrians per frame; required when no metadata file exists.  |
| `--shape`         | Room shape override.                                           |
| `--geom KEY=VAL`  | Geometry parameter override (repeatable).                      |
| `--fps`           | Frames per second (default 10).                                |
| `--trail`         | Draw fading trajectory tails of N past frames.                 |
| `--arrow-scale`   | Velocity-arrow length in seconds of travel (default 0.3).      |
| `--dpi`           | Output resolution (default 120).                               |
| `--max-frames`    | Cap frames rendered (quick previews).                          |

## Try it without real data

```sh
python make_fixtures.py _demo_output
python animate.py _demo_output/rectangle/positions/positions_N12_rep0.txt --trail 15
python animate.py _demo_output/parallelogram/positions/positions_N10_rep0.txt -o para.gif
```

## Tests

```sh
python -m pytest
```

Unit tests cover the frame parser and the metadata parser using small
synthetic fixtures (`tests/fixtures.py`); a smoke test renders a GIF end to end
(skipped if matplotlib is absent).

## Layout and the one extension point

```
animation/
  animate.py            CLI entry point (parsing/geometry/rendering wired here)
  make_fixtures.py      writes synthetic demo data
  pedanim/
    parser.py           concatenated-frame positions parser  -> (frames, N, 5)
    metadata.py         metadata/shape contract parser + CLI merge
    geometry.py         shape outline registry  <-- THE shape extension point
    render.py           matplotlib FuncAnimation builder + savers
  tests/                parser / metadata / geometry / render tests + fixtures
  METADATA_FORMAT.md    the contract the simulation must satisfy
```

Room geometry lives in exactly two places: `geometry.py` (the outline
registry) and `metadata.py` (how geometry parameters are read). To add a shape,
implement its outline function and register it in `geometry._REGISTRY`.
`rectangle` and `parallelogram` are implemented; `square`, `circle`,
`triangle`, `hexagon`, `octagon` are clearly-marked stubs that currently warn
and skip the outline.
