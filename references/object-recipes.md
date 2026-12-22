# Objects ki recipe

`objects.py` aur `shots.py` ke upar `from kit import *`. Naap: hero cheez ~2 unit, Z upar, camera -Y ki taraf se dekhta hai.

**Isme:** [kaunsa tool kab](#kaunsa-tool-kab) · [SDF](#sdf-judi-hui-naram-cheez) · [khokhli aur kati hui](#khokhli-ya-kati-hui-cheez) · [material](#material) · [chaal](#chaal) · [bheed aur girna](#bheed-aur-girna) · [scene](#scene-ka-dhaancha) · [tez rakhna](#tez-rakhna)

## Kaunsa tool kab

| Cheez | Tool |
|---|---|
| dabba, phone, kitaab, eent | `cube(naam, (x,y,z), mat, round_=.12)` |
| gol: goli, aankh, bulbula | `ico(naam, r, mat, loc)` |
| ghoom kar bani: bottle, gilaas, bulb, lattu | `lathe(naam, [(r, z), ...], mat)` neeche se upar |
| pipe, taar, tahni, poonch, haath | `tube(naam, [(x,y,z), ...], r, mat)`, `r` list bhi ho sakti hai |
| tedha-medha: pathar, aata, gum | `lump(naam, r, mat, seed=, crease=)` |
| kapda, foil, patta, lehar | numpy se bindu, phir `grid_obj(naam, V, mat)`, V = (n, m, 3) |
| jaanwar, phal, organ, judi hui shape | `Field` (SDF) |
| kai hisson ki ek cheez | `group([a, b, c], loc, rot, scale)` |
| bahut saari copy | `copy_of(ob, loc, scale, rot)` |
| 3D text | `text3d("SHABD", size, mat, loc)` |
| samjhane wala teer | `arrow(mat, [(x,z), ...], grow=0..1)` |

Pehle socho cheez kin 3-6 saade hisson se bani hai. Bada aakaar sahi ho to thodi detail bhi chal jaati hai; ulta nahi chalta.

## SDF: judi hui naram cheez

Ek grid jisme har bindu par "satah se kitni door" likha hai. Minus = andar.

```python
def aam():
    F = Field((-1, -.8, -1.1), (1, .8, 1.1), .02)          # kone, kona, bareeki
    d = smin(F.sphere((0, 0, -.1), .7, (1, .85, 1.1)), F.sphere((.2, 0, .45), .42), .35)   # .35 = kitna ghule
    d = d + .012 * F.noise(3, seed=2)                      # halka tedhapan
    a = F.mesh(d, "aam", soft("aam", "main"))
    t = tube("dandi", [(.25, 0, .85), (.28, 0, 1.0), (.36, 0, 1.12)], .035, plastic("dandi", "dark"))
    return group([a, t])
```

- Jodna: `smin(a, b, k)` (naram), `np.minimum` (teekha). Kaatna: `smax(a, -b, k)`.
- `F.sphere(c, r, scale)`, `F.capsule(a, b, r0, r1)`, `F.tube(F.path([(x, z, r), ...]))`
- Dhaari ya dhabba: wahi `d` ka patla hissa doosre rang mein: `F.mesh(smax(d - .012, abs(F.X) - .05, .02), ...)`
- Bareeki: `.02` achhi, `.03` draft. Aadhi karo to 8 guna memory.
- `Field` cheez se thoda bada rakho, warna kinara chapta kat jaata hai.

## Khokhli ya kati hui cheez

```python
F = Field((-1.6, -.9, -2.4), (1.6, .9, 2.4), .025)
lum = F.tube(F.path([(-.3, -2.8, .4), (.2, 0, .5), (-.1, 2.8, .4)]))     # andar ki khaali jagah, frame ke bahar tak
d, at = wall(F, lum, th=.18)                                              # deewar, camera ki taraf se kati
F.mesh(d, "nali", flesh(), at)
```

`flesh(ramp=[(0, "#..."), (1, "#...")])`: ramp 0 = andar ki parat, 1 = bahar. Isi se phal, zameen ki paratein, cable, ped ka tana bante hain.

## Material

| Chahiye | Likho |
|---|---|
| style wali finish | `plastic("naam", "main")` |
| jelly, gum, mithai, skin | `soft("naam", "main")` |
| clay | `clay("naam", "main")` |
| dhaatu | `metal("naam", "#D9DEE4", rough=.2)` |
| chamakta graphic | `neon("naam", "accent")` |
| juice, khoon, tezaab, paani ka dabba | `juice("naam", "second")` |
| barf, heera, moti kaanch | `glass("naam", "#DDF4FF", ior=1.31, clear=.3)` |
| patla gilaas, khidki | `thin_glass()` |
| bulbula, boond | `bubble_mat()` |

`bump=[(bareeki, gehrai)]` se satah par detail: `[(6, .3)]` lehar, `[(40, .12)]` pores.

## Chaal

`t` = shot ka 0..1, `s` = second. Sab `s` ka saaf function ho; pichhle frame ki yaad nahi.

```python
z = ramp(s, .2, .8)                       # .2 se .8 second mein 0 -> 1
ob.scale = (pop(s, .6, .4),) * 3          # .6 s par uchhal kar aana
ob.location.z = .06 * math.sin(3 * s)     # zinda rakhne wali halki lehar
z = z0 - 4.9 * u * u                      # girna
hil = math.exp(-4 * u) * math.cos(9 * u)  # takkar ke baad thamna
```

Zinda lagne ka tareeka: **taiyari → tez kaam → halka ooper se nikalna → thamna**. Naram cheez takkar par chapti ho (z 0.8, x aur y 1.12).

## Bheed aur girna

```python
@lru_cache(None)
def sim():
    r = np.full(30, .15)
    p0 = np.random.default_rng(3).uniform((-1, -.5, 2), (1, .5, 6), (30, 3))
    def project(q, tm):                     # deewar aur farsh
        q[:, 2] = np.maximum(q[:, 2], r); q[:, 0] = np.clip(q[:, 0], -1.4, 1.4); q[:, 1] = np.clip(q[:, 1], -.6, .6)
        return q
    return smooth_track(simulate(p0, r, 90, 1 / 30, project)), r

P, r = sim(); X = at_frame(P, s * 30)
```

`pack(sdf, r, seed, box)`: kisi shape ke andar goliyan bharna, bina girne ke.

## Scene ka dhaancha

```python
def shot_01(t, s):
    world()                        # background + HDRI. Ek shot ka alag mahaul: world(glow=, mid=, edge=)
    floor(0)                       # z = 0. Hawa/paani/andar ke scene mein mat lagao
    lights((0, 0, 1), 1.0)         # subject ka beech, subject kitna bada
    ...
    camera((0, -7, 2), (0, 0, 1), focus=(0, -.5, 1))
```

9:16 mein lens 50 par, `d` doori se chaudai ≈ `0.4 * d` aur unchai ≈ `0.72 * d` dikhti hai. Neeche ka ~25% caption ke liye khaali rakho.

## Tez rakhna

- Scene banna 1-2 second se zyada le to `Field` mota karo ya mesh ka data `@lru_cache` mein rakho (numpy array; Blender object nahi, wo har frame mit jaata hai).
- Kaanch ke andar kaanch sabse mehnga hai. Ek hi asli `glass`, baaki `thin_glass`.
- Bahut saari ek jaisi cheez: ek banao, `copy_of` karo.
