# Object recipes

Start `objects.py` and `shots.py` with `from kit import *`. Units: the hero object is ~2 units, Z is up, the camera looks from the -Y side.

**Contents:** [which tool when](#which-tool-when) · [SDF](#sdf-soft-joined-shapes) · [hollow and cut open](#hollow-or-cut-open-objects) · [material](#material) · [motion](#motion) · [crowds and falling](#crowds-and-falling) · [scene](#scene-layout) · [staying fast](#staying-fast)

## Which tool when

| Object | Tool |
|---|---|
| box, phone, book, brick | `cube(name, (x,y,z), mat, round_=.12)` |
| round: ball, eye, bubble | `ico(name, r, mat, loc)` |
| turned: bottle, glass, bulb, spinning top | `lathe(name, [(r, z), ...], mat)` from bottom to top |
| pipe, wire, twig, tail, arm | `tube(name, [(x,y,z), ...], r, mat)`, `r` can also be a list |
| uneven: rock, dough, gum | `lump(name, r, mat, seed=, crease=)` |
| cloth, foil, leaf, wave | points from numpy, then `grid_obj(name, V, mat)`, V = (n, m, 3) |
| animal, fruit, organ, joined shape | `Field` (SDF) |
| one object from several parts | `group([a, b, c], loc, rot, scale)` |
| many copies | `copy_of(ob, loc, scale, rot)` |
| 3D text | `text3d("WORD", size, mat, loc)` |
| arrow for explaining | `arrow(mat, [(x,z), ...], grow=0..1)` |

First work out which 3-6 simple parts the object is made of. If the big shape is right, little detail is enough; the reverse is not true.

## SDF: soft joined shapes

A grid where every point stores "how far from the surface". Negative = inside.

```python
def mango():
    F = Field((-1, -.8, -1.1), (1, .8, 1.1), .02)          # corner, corner, fineness
    d = smin(F.sphere((0, 0, -.1), .7, (1, .85, 1.1)), F.sphere((.2, 0, .45), .42), .35)   # .35 = how much they blend
    d = d + .012 * F.noise(3, seed=2)                      # slightly uneven
    a = F.mesh(d, "mango", soft("mango", "main"))
    t = tube("stalk", [(.25, 0, .85), (.28, 0, 1.0), (.36, 0, 1.12)], .035, plastic("stalk", "dark"))
    return group([a, t])
```

- Join: `smin(a, b, k)` (soft), `np.minimum` (sharp). Cut away: `smax(a, -b, k)`.
- `F.sphere(c, r, scale)`, `F.capsule(a, b, r0, r1)`, `F.tube(F.path([(x, z, r), ...]))`
- Stripe or spot: a thin slice of the same `d` in another colour: `F.mesh(smax(d - .012, abs(F.X) - .05, .02), ...)`
- Fineness: `.02` is good, `.03` for drafts. Halving it takes 8 times the memory.
- Keep the `Field` a little larger than the object, otherwise the edge is cut off flat.

## Hollow or cut open objects

```python
F = Field((-1.6, -.9, -2.4), (1.6, .9, 2.4), .025)
lum = F.tube(F.path([(-.3, -2.8, .4), (.2, 0, .5), (-.1, 2.8, .4)]))     # the hollow inside, reaching past the frame
d, at = wall(F, lum, th=.18)                                              # the wall, cut open on the camera side
F.mesh(d, "tube", flesh(), at)
```

`flesh(ramp=[(0, "#..."), (1, "#...")])`: ramp 0 = inner layer, 1 = outer. Fruit, soil layers, cables and tree trunks are all made this way.

## Material

| You want | Write |
|---|---|
| the finish from the style | `plastic("name", "main")` |
| jelly, gum, sweets, skin | `soft("name", "main")` |
| clay | `clay("name", "main")` |
| metal | `metal("name", "#D9DEE4", rough=.2)` |
| glowing graphic | `neon("name", "accent")` |
| juice, blood, acid, block of water | `juice("name", "second")` |
| ice, diamond, thick glass | `glass("name", "#DDF4FF", ior=1.31, clear=.3)` |
| thin drinking glass, window | `thin_glass()` |
| bubble, drop | `bubble_mat()` |

`bump=[(fineness, depth)]` adds surface detail: `[(6, .3)]` waves, `[(40, .12)]` pores.

## Motion

`t` = 0..1 within the shot, `s` = seconds. Make everything a pure function of `s`, with no memory of the previous frame.

```python
z = ramp(s, .2, .8)                       # 0 -> 1 between .2 and .8 seconds
ob.scale = (pop(s, .6, .4),) * 3          # springs in at .6 s
ob.location.z = .06 * math.sin(3 * s)     # a small wave that keeps it alive
z = z0 - 4.9 * u * u                      # falling
wobble = math.exp(-4 * u) * math.cos(9 * u)  # settling after an impact
```

To make it feel alive: **wind up → fast action → slight overshoot → settle**. Soft things flatten on impact (z 0.8, x and y 1.12).

## Crowds and falling

```python
@lru_cache(None)
def sim():
    r = np.full(30, .15)
    p0 = np.random.default_rng(3).uniform((-1, -.5, 2), (1, .5, 6), (30, 3))
    def project(q, tm):                     # walls and floor
        q[:, 2] = np.maximum(q[:, 2], r); q[:, 0] = np.clip(q[:, 0], -1.4, 1.4); q[:, 1] = np.clip(q[:, 1], -.6, .6)
        return q
    return smooth_track(simulate(p0, r, 90, 1 / 30, project)), r

P, r = sim(); X = at_frame(P, s * 30)
```

`pack(sdf, r, seed, box)`: fill a shape with balls, without any falling.

## Scene layout

```python
def shot_01(t, s):
    world()                        # background + HDRI. A different mood for one shot: world(glow=, mid=, edge=)
    floor(0)                       # z = 0. Leave it out for scenes in the air, under water or inside something
    lights((0, 0, 1), 1.0)         # centre of the subject, size of the subject
    ...
    camera((0, -7, 2), (0, 0, 1), focus=(0, -.5, 1))
```

In 9:16 with a 50 lens, at distance `d` you see a width of about `0.4 * d` and a height of about `0.72 * d`. Keep the bottom ~25% free for captions.

## Staying fast

- If building a scene takes more than 1-2 seconds, use a coarser `Field` or keep the mesh data in `@lru_cache` (numpy arrays, not Blender objects, which are deleted every frame).
- Glass inside glass is the most expensive thing. Use one real `glass` and `thin_glass` for the rest.
- Many identical objects: build one, then `copy_of`.
