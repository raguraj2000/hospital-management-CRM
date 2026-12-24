# West and south elevations, from the site photos

New set. The earlier sheets in `../elevations/` are untouched; those assumed the ground floor, these follow the real one.

| File in `out/` | What it is |
| --- | --- |
| `west_elevation.png`, `south_elevation.png` | Dimensioned elevation sheets |
| `west_view.jpg`, `south_view.jpg` | The finished house from about the same spots as the two site photos |
| `walk_wall_closed/` | **Current set.** The same four with the walk-path wall closed, as in plan v7 |

Where things come from (the sheets use the same colours):

- **Plan v7** (dark): shutters, Store 3 door, main door, walk path, inner stair, entrance and walk-path lights, solid kitchen wall.
- **Site photos** (blue, about 1 ft either way): shopfronts, awning and posts, slotted parapet, outside stair, hanging panel, ground-floor doors, railing, the walk-path opening, ground and parapet levels. The camera was solved from known plan points and the rest measured through it.
- **Assumed** (orange): door heads, ceiling, roof slab level, roof parapet, stair cabin, tank on the cabin. The colours, store signs, three foot-path wall lamps, window grille and sunshade are suggestions too.

## Differences between the photos and plan v7

- There is an opening in the walk-path wall on site. Plan v7 shows none, and the owner wants it closed.
  The first four images still show it as a window. `WALK_WINDOW` in `scene.py` switches between the two.
- The outside stair is about 19 ft long on site. Plan v7 draws about 10 ft of steps. Drawn as on site.

## Rebuild

Needs `gcc`, `numpy` and `Pillow` only. Nothing is downloaded.

```bash
for v in west south west_photo south_photo; do python3 render.py $v 3840 36; done
python3 sheet.py west south west_photo south_photo
```

`scene.py` is the building (feet, same axes as `../plan.py`), `pt.c` a small path tracer, `finish.py` the tone and sky, `sheet.py` the dimensions.
