# Night Shift Operator: Retro-Futuristic Mission Patch

[![make.fun](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/c/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=night-shift-patch-1217)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/dikadavidsatu/night-shift-patch-1217/rank.svg)](https://make.fun/c/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=night-shift-patch-1217)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/dikadavidsatu/night-shift-patch-1217/reward.svg)](https://make.fun/c/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=night-shift-patch-1217)

Entry for the make.fun bounty
[Night Shift Operator: Retro-Futuristic Mission Patch](https://make.fun/c/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=night-shift-patch-1217).

A circular embroidered mission patch for an autonomous night-shift AI
operator, in a mid-century screen-print palette (teal, orange and cream on
deep navy): a helmeted operator with glowing eyes and headphones, a crescent
moon, an orbit ring, and a console reading 03:00 — ringed by stitched
lettering, "NIGHT SHIFT / OPERATOR", set in a hand-drawn bitmap font.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024×1024). Set `OUTPUT_DIR` to override the
output directory for local tests:

```sh
OUTPUT_DIR=/tmp/out python3 main.py
```

Pure Python standard library: a small custom rasteriser (discs, ellipses,
polygons, thick lines, arcs, curved bitmap text) rendered at 2× and
box-downscaled, with the PNG written via `zlib` + `struct`. No dependencies.

## License

MIT — see [LICENSE](LICENSE).
