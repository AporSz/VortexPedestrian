# VortexPedestrian

Pedestrian-dynamics simulation in C reproducing vortex/antivortex crowd motion
from Echeverría-Huarte et al. (`paper.pdf`). A Python animation tool under
`animation/` visualizes the output.

## Build

```
make            # gcc -O3 main.c -o simu -lm
```

## Run

```
./simu                        # default room shape: rectangle
./simu --shape parallelogram  # select a room shape by name
./simu parallelogram          # positional form, equivalent to --shape
```

`--shape` chooses the room geometry at runtime. A bare `./simu` behaves like
before and uses the rectangle. An unknown name prints the list of known shapes
and exits non-zero.

Known shapes:

- `rectangle` — implemented (default). Axis-aligned, half-extents `SSX`, `SSY`.
- `parallelogram` — implemented. Rectangle sheared horizontally; a point at
  height `y` is offset in `x` by `shear * (y / half_height)`. The shear
  (metres) is the `PARALLELOGRAM_SHEAR` constant at the top of `main.c`
  (default `1.5`).
- `square`, `circle`, `triangle`, `hexagon`, `octagon` — registered but not
  implemented yet; selecting one prints a clear message and exits non-zero.
  See the `build_room()` switch in `main.c` for the per-shape extension notes.

Note: the room shape is a **runtime** choice. The output toggles `POSITIONS`,
`ANGULARMOM_TIMESERIES`, and `MEAN_ANGULARMOM` remain **compile-time** defines
at the top of `main.c`.

## Output layout

Output is written per shape (created automatically):

```
simulation_output/<shape>/positions/positions_N<N>_rep<rep>.txt
simulation_output/<shape>/positions/positions_N<N>_rep<rep>.meta.json
simulation_output/<shape>/angmom_ts/angmom_ts_N<N>_gamma<g>.txt
simulation_output/<shape>/angmom_mean/angmom_mean_N<N>_gamma<g>.txt
```

Each positions file gets a sidecar `.meta.json` describing the shape and
geometry, conforming to `animation/METADATA_FORMAT.md` (owned by the animation
tool). The positions format is tab-separated `x\ty\tvx\tvy\ttype` per
pedestrian per frame, `N` lines per frame.

## Animate

```
cd animation
.venv/bin/python animate.py ../simulation_output/parallelogram/positions/positions_N18_rep0.txt
```

The animation reads the sidecar metadata to draw the room outline. See
`animation/README.md` for more options.

## Notes

- Do not run `make tidy`: it deletes every `.txt` in the tree, including the
  required input `HexGrid_InitialPos.txt`.
- `simu` and `simulation_output/` are generated artifacts.
