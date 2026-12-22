# How to read the look of a reference

Look at the contact sheet and write the answer to each question in `STYLE.md`. Mark **[M]** for measured, **[E]** for estimated by eye.

## 1. Shape (always first)

Changing colours does not change a style. Changing shapes does.

- **Edges:** sharp, slightly rounded, or fully puffy? What share of the object's thickness is the edge radius? → `cube(round_=...)`, `smin(..., k)`
- **Thickness:** are things thicker and shorter than in real life (toy-like), or true to size?
- **Detail:** are pores, scratches or seams visible, or is the surface plain?
- **Exaggeration:** are eyes, heads or hands larger than real? By how much?
- **Straightness:** perfectly even, or slightly uneven as if made by hand? → `fbm`, `lump`
- **Inside:** are things shown cut open? How many layers, in which colours? → `wall`, `flesh(ramp=...)`

## 2. Material

Look at the highlight. It tells you everything.

| Highlight | Meaning | style.json `material` |
|---|---|---|
| small, sharp, white | glossy plastic, lacquer | roughness .10-.20, coat .8-1 |
| soft-edged | satin, rubber | roughness .25-.40, coat .3-.6 |
| very wide, barely visible | clay, matte | roughness .7-.9, coat 0 |
| thin parts glow, warm edges | wax, gum, skin | sss .2-.5, or `soft()` |
| reflects the surroundings | metal | `metal()` |

Two or three materials per scene are enough. If every object has its own material, the look falls apart.

## 3. Light

- **Where is the key?** Opposite the shadow. → `light.key_side`
- **Large or small?** Soft shadow edge = large light. → `key_size` (3 soft, 1 hard, 5 very soft)
- **Is there a rim?** A bright line along the edge, and in which colour? → `rim`, `rim_color`
- **Dark areas:** black, or tinted? If tinted, use that as `fill_color`; if strong, raise `fill`.
- **Overall light:** `hdri` (.3 dark studio, .75 normal, 1 open)

## 4. Camera

- **Lens:** near things look swollen = wide (24-35). Flat and calm = 70-100. In between = 50.
- **Fstop:** background fully blurred 1.4-2, slightly 2.8-4, all sharp 8.
- **Height:** table level, 30° from above, or straight down?
- **Space:** how much of the frame does the subject fill? Where is room left for captions?
- **Movement:** does it ever stop? How many seconds per shot? How do shots change? The `cuts` from `analyze` can include fast camera moves, so confirm by looking at the frames.

## 5. Colours

- Background: colour in the middle and at the edges → `background.glow`, `edge` (`mid` is between them)
- Is the subject warm or cool against the background? What are the 2-3 main colours?
- `palette`: `main` (hero), `second` (the other object), `accent` (draws attention), `light`, `dark`, `arrow` (explaining marks)
- You can add your own names: `"ice": "#DDF4FF"`, then use `plastic("x", "ice")` in code

## 6. Numbers in `style.json`

| Where | What | Usual range |
|---|---|---|
| `background.size` | how far the glow spreads | .4 - .9 |
| `background.center` | where the glow sits (0,0 is bottom left) | [.5, .58] |
| `light.key / rim / fill` | light strength | 150-400 / 100-700 / 30-120 |
| `floor.kind` | `smooth`, `wood`, `none` | |
| `floor.roughness` | lower = mirror-like floor | .15 - .8 |
| `render.view` | `Khronos PBR Neutral` keeps colours true, `AgX` is filmic | |
| `render.exposure` | brightness of the whole picture | -1 to 1 |

## 7. Matching

`reel compare REF RENDER` puts both side by side and says which number to move which way. Keep this order: **background → brightness → shape → material → colour**. Change one thing at a time, otherwise you cannot tell what did what.

If the numbers are close but it still feels different, the cause is almost always shape: edges too sharp or parts too thin.
