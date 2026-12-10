# Metadata / Shape Contract

This document defines the sidecar metadata format that the animation tool
(`animation/`) consumes alongside each positions file produced by the C
simulation. **The animation tool owns this contract.** Any future
simulation change (new room shapes) must write metadata conforming to this
document so the animation can draw the room outline correctly.

## Where the files live

The animation expects the per-shape output layout:

```
simulation_output/<shape>/positions/positions_N<N>_rep<rep>.txt
simulation_output/<shape>/positions/positions_N<N>_rep<rep>.meta.json
```

- `<shape>` is the lowercase shape name, e.g. `rectangle`, `parallelogram`,
  `square`, `circle`, `triangle`, `hexagon`, `octagon`.
- The metadata file sits **next to** its positions file, with the same base
  name plus the suffix `.meta.json`. Example:
  - positions: `positions_N18_rep0.txt`
  - metadata:  `positions_N18_rep0.meta.json`

A single shared metadata file per shape directory is also accepted as a
fallback: `simulation_output/<shape>/positions/shape.meta.json`. The
per-file metadata takes precedence when both exist.

## Positions file format (read-only, defined by the simulation)

Plain text, tab-separated, one line per pedestrian per frame:

```
x\ty\tvx\tvy\ttype
```

- `x`, `y`   — position in simulation length units (metres).
- `vx`, `vy` — velocity (m/s).
- `type`     — integer turning preference: `+1` = counter-clockwise (CCW),
  `-1` = clockwise (CW).

Frames are concatenated with **no separator**. Each frame is exactly `N`
consecutive lines, so the reader splits the file into frames using `N` from
the metadata (or the `-N` CLI option). The number of lines must be an exact
multiple of `N`.

## Metadata format (JSON)

A single JSON object. Required and optional fields:

| Field        | Type     | Required | Meaning                                                      |
|--------------|----------|----------|--------------------------------------------------------------|
| `shape`      | string   | yes      | Shape name (see list above). Lowercase.                      |
| `N`          | integer  | yes      | Number of pedestrians = lines per frame.                     |
| `dt`         | number   | no       | Simulation time step in seconds (`0.01`).                    |
| `wfPos_s`    | number   | no       | Position write period in seconds (`0.5`). Sets playback time.|
| `r_ped`      | number   | no       | Pedestrian radius in metres (default `0.25`).                |
| `units`      | string   | no       | Length unit label for axes (default `"m"`).                  |
| `geometry`   | object   | yes      | Shape-specific parameters (see below).                       |

### `geometry` object

The geometry object carries exactly the parameters needed to draw one
shape's outline. The tool dispatches on `shape`. Coordinates are in the same
frame as the positions data: the room is centred on the origin `(0, 0)`,
matching the simulation (`x in [-SSX, SSX]`, `y in [-SSY, SSY]`).

All shapes support an optional `rotation_deg` (number, default `0`): a
counter-clockwise rotation of the outline about the origin, in degrees.

Per shape:

#### `rectangle`
```json
{ "half_width": 5.685, "half_height": 3.35 }
```
- `half_width`  = SSX (`11.37/2`).
- `half_height` = SSY (`6.7/2`).
Outline: axis-aligned rectangle spanning
`[-half_width, half_width] x [-half_height, half_height]`.

#### `parallelogram`
```json
{ "half_width": 5.685, "half_height": 3.35, "shear": 1.5 }
```
- `half_width`, `half_height` as for rectangle (the bounding extent before
  shear, measured at `y = 0`).
- `shear` = horizontal offset (metres) applied to the top edge relative to
  the bottom edge; a point at height `y` is shifted in `x` by
  `shear * (y / half_height)`. `shear = 0` reduces to a rectangle.
Vertices (before optional rotation), counter-clockwise from bottom-left:
```
(-half_width - shear, -half_height)
( half_width - shear, -half_height)
( half_width + shear,  half_height)
(-half_width + shear,  half_height)
```

#### Shapes defined for later (stubs in the tool)

These are documented so the simulation change can emit them; the tool has
clearly-marked stub entries that currently warn and skip the outline.

- `square`:   `{ "half_side": 3.35 }` — axis-aligned square
  `[-half_side, half_side]^2`.
- `circle`:   `{ "radius": 3.35 }` — circle centred at origin.
- `triangle`: `{ "circumradius": 3.35 }` — equilateral triangle, one vertex
  pointing up (+y), inscribed in a circle of the given circumradius.
- `hexagon`:  `{ "circumradius": 3.35 }` — regular hexagon, flat-top or
  pointy-top set by `rotation_deg`. Circumradius = centre-to-vertex.
- `octagon`:  `{ "circumradius": 3.35 }` — regular octagon, circumradius =
  centre-to-vertex.

For the regular polygons (`triangle`, `hexagon`, `octagon`), the generic
convention is: vertices at angles
`rotation_deg + 90 + k * 360/n` degrees (so `k = 0` points up) at distance
`circumradius` from the origin. Implementers filling the stubs should follow
this so a single helper can draw all of them.

## Example

`simulation_output/parallelogram/positions/positions_N18_rep0.meta.json`:
```json
{
  "shape": "parallelogram",
  "N": 18,
  "dt": 0.01,
  "wfPos_s": 0.5,
  "r_ped": 0.25,
  "units": "m",
  "geometry": { "half_width": 5.685, "half_height": 3.35, "shear": 1.5 }
}
```

## Graceful degradation

If no metadata file is found:
- `N` must be supplied via the `-N/--num-peds` CLI option (otherwise the
  tool errors with a clear message).
- `shape`/geometry may be supplied via CLI (`--shape`, and shape params) or
  omitted; with an unknown or missing shape the tool draws pedestrians and
  velocities but **skips the room outline** instead of crashing.
- `dt`, `wfPos_s`, `r_ped` fall back to the documented defaults
  (`0.01`, `0.5`, `0.25`).
