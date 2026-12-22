---
name: 3d-shorts-skill-aiwithfz
description: Reference photo ya video ka 3D look (shape, material, light, camera, colours) samajh kar usi style mein naye 3D objects banata hai, aur chahein to unse poori vertical reel (script, voice, shot plan, test photos, preview, captions, sound, final MP4) taiyar karta hai. Asli 3D, code se, AI images nahi. Is skill ko tab use karo jab user kahe "is photo jaisa 3D object banao", "is video ka style copy karke mera topic banao", "3D short / reel / animation banao", "3D explainer", "isi look mein nayi cheez banao", ya English mein "make a 3D short", "match this 3D style", "recreate this look with my object", "3D Shorts/Reels/TikTok animation", chahe wo Blender ya skill ka naam na le. Sirf topic diya ho, bina reference ke, tab bhi use karo. AI image/video generators, 2D motion graphics ya sirf video editing ke liye nahi.
---

# 3D look copy karo, naye objects banao, reel nikalo

Is skill ka asli kaam do cheezein hain: **reference ka look pakadna** aur **usi look mein nayi 3D cheezein banana**. Reel uske upar banti hai. Agar user ko sirf objects ya ek still chahiye, step 4 ke baad ruk jao.

User ki bhasha mein jawab do (Hinglish mein likhe to Hinglish). Takneeki shabd kam rakho.

## Kaam ka dhaancha

Sab kuch ek command se: `python <skill>/scripts/reel.py COMMAND`. Is file mein ise `reel` likha hai. `<skill>` yahi folder hai. Project folder ke andar se chalao.

| Step | Command | Ruk kar poochhna hai? |
|---|---|---|
| 1. Jaanch | `reel check` | kuch na mile ya GPU na ho to batao |
| 2. Project | `reel new FOLDER` | |
| 3. Look samajhna | `reel analyze`, `reel style --frame ...` | |
| 4. Objects | `reel objects`, `reel compare REF RENDER` | look par raay lo |
| 5. Script | | haan, script dikhao |
| 6. Voice | `reel voice` ya `reel align FILE` | haan, sunwao |
| 7. Shot plan | `reel timeline` | plan dikhao |
| 8. Test photos | `reel stills` | **haan, yahan rukna zaroori hai** |
| 9. Draft | `reel approve --words "..."`, `reel draft` | |
| 10. Poora render | `reel render`, `reel preview` | samay pehle batao |
| 11. Final | `reel captions`, `reel final` | haan, sunwao aur dikhao |

## 1. Jaanch

`reel check` Blender, ffmpeg, GPU, font aur Python library khud dhoondhta hai.

- **Kuch na mile:** jo install ka tareeka chhapa hai wahi user ko do. Khud install karne se pehle poochho.
- **Python library na ho:** project ke andar venv banao (`python -m venv venv`), usme `requirements.txt` install karo, aur aage ke saare command usi venv ke Python se chalao. User ke system Python ko mat chhedo.
- **GPU na mile:** user ko isi waqt saaf batao ki render slow hoga, kyunki baad mein ghanton ka intezaar achha surprise nahi hai. Phir `--samples 32` aur chhoti video ka sujhav do. GPU mile to script use khud laga leti hai.

## 2. Project

`reel new FOLDER` 7 folder banata hai: `01_reference` se `07_final`, `project.json` aur `style.json`. Reference file ko `01_reference` mein copy karo.

`reel new FOLDER --example` ek chalta hua 4-shot namoona deta hai. Code likhne ka tareeka samajhne ke liye `<skill>/examples/barf/04_scenes/` padho, par uski cheezein nayi reel mein mat uthao.

## 3. Reference ka look samajhna

`references/style-reading.md` padho, phir:

1. `reel analyze` chalao. Yeh sirf ginti wali cheezein naapta hai (rang, roshni, contrast, cut).
2. `01_reference/analysis/*_sheet.png` **khud dekho**. Shape aur material kisi naap se nahi nikalte, sirf dekh kar samajh aate hain. Video mein 3-5 khaas frame alag se bade dekho.
3. Look wale 1-4 frame chuno aur `reel style --frame F1 F2` chalao. Poori video ka ausat mata-maila rang deta hai, kyunki har scene ka background alag hota hai.
4. Project mein `STYLE.md` likho: shape, material, light, camera, colours, motion. Har baat ke saath likho ki naapi hai ya dekh kar andaza hai.
5. `style.json` haath se sudharo. Main rang, floor aur light ka andaza aksar adhoora hota hai.

**Style copy karo, cheez nahi.** Look (rang ka mizaaj, chamak, light, lens, raftaar) lena theek hai. Reference ke character, logo, naam, likha hua text, watermark ya poora scene mat banao, chahe user kahe "bilkul same". Samjhao ki look same rahega, cheez apni hogi.

**Reference nahi diya?** User se do-teen shabd mein mood poochho ya topic ke hisaab se ek look suggest karo, aur `style.json` khud bharo.

## 4. Objects banana

`references/object-recipes.md` mein har tarah ki cheez ka tareeka hai. Objects `04_scenes/objects.py` mein function ban kar aate hain.

1. Topic ki cheezein list karo. Har ek ko tod kar socho: yeh kin saade aakaar se bani hai?
2. Reference ki **shape bhasha** lagao: kinare kitne gol, hisse kitne mote, detail kitni, sach se kitna alag.
3. `reel objects` se har cheez akeli render karo, `reel compare REF RENDER` se saath rakho.
4. Do sawaal poochho: bina naam bataye pehchaan mein aati hai? Reference ke bagal mein ek hi duniya ki lagti hai?
5. Dono haan hone tak sudharo. Yahan 10 minute lagana baad ke ghante bachata hai, kyunki yahi cheez har shot mein aayegi.

Rang `"main"`, `"accent"` jaise palette ke naam se do, hex se nahi. Tab look badalne par sab saath badalta hai.

## 5. Script

- 25-30 second = 75-85 Hindi shabd. Pehle 2 second mein hook, aakhir mein jawab ya mazedaar baat.
- Fact ho to do bharosemand source se jaancho, aur jo shak wala ho use badha-chadha kar mat likho.
- Do file, **har line mein barabar shabd**:
  - `02_script/voice.txt`: bolne ke liye, Hindi ho to Devanagari (uchcharan sahi aata hai)
  - `02_script/screen.txt`: wahi script Hinglish roman mein, screen ke liye
- Doosri bhasha ho to dono file ek jaisi, aur `project.json` mein us bhasha ki voice.

## 6. Voice

- `reel voice` edge-tts se awaaz banata hai. Script ka text Microsoft ki online service ko jaata hai; private script ho to pehle batao.
- User ki apni recording: pehle `reel voice` (milane ka namoona banta hai), phir `reel align FILE`. Recording PC se bahar nahi jaati aur original file ko koi nahi badalta.
- Tum awaaz sun nahi sakte. User se sunwao, aur "sun liya, theek hai" kabhi mat likho.

## 7. Shot plan

`04_scenes/shots.json` mein har shot:

```json
{"id": 1, "line": 1, "word": 1, "label": "Barf giri", "cut": "in", "drift": [4, 1.05, 0.97], "still": 0.6}
```

- `line` / `word`: script ke kis shabd par shot shuru hota hai. Cheez usi waqt dikhe jab uska naam bola jaye.
- `cut`: agle shot mein kaise jaana hai: `left right up down in out` (tez camera move) ya `hard`.
- `drift`: camera kitne degree ghoomega, kitni doori se shuru, kitni par khatam.
- `still`: test photo shot ke kis pal ki ho (0..1). Woh pal chuno jab asli baat dikh rahi ho.

30 second mein 9-12 shot. Har ~2 second mein nayi cheez. **Har shot mein cheez khud hile**; sirf camera zoom chalne se photo jaisa lagta hai.

Shots `04_scenes/shots.py` mein `shot_01(t, s)` function hain (`t` = 0..1, `s` = second). Har function us pal ka poora scene naye sire se banata hai, isliye koi bhi frame akela render ho sakta hai.

## 8. Test photos aur approval

1. `reel stills`, phir **har photo alag-alag khud kholo**. Contact sheet mein kati hui cheez, ulta munh ya galat akshar chhup jaate hain.
2. Galti theek karo, wahi shot dobara (`--only 4`).
3. Contact sheet user ko dikhao, har shot ki ek line ke saath, aur poochho.
4. **Ruk jao.** User ke saaf haan ke baad hi `reel approve --words "user ke apne shabd"`.

`draft` aur `render` bina approval ke chalte hi nahi, aur photo badalne par approval khatam ho jata hai. Apni taraf se approve mat karo: render mein ghante lagte hain, aur galat look par wo sab bekaar jaata hai.

## 9. Draft

`reel draft` chhota, har doosre frame wala video banata hai aur har shot ka jhatka naapta hai. `06_renders/draft/strip_XX.png` khud dekho.

- **JHATKA**: ya to code mein kaanp hai, ya jaan-boojh kar tez pal (text ka pop, takkar). Patti dekh kar faisla karo.
- **LAGBHAG RUKA HUA**: us shot mein kuch hilao.
- Sirf wahi shot dobara: `reel draft --only 3`
- `reel final --draft`: poore render se pehle caption aur sound bhi jaanch lo.

## 10. Poora render

- Shuru karne se pehle samay batao. `reel render` 3 aur 10 frame ke baad bacha hua samay chhapta hai. Andaza lagana ho to `reel render --frames 0-10` pehle.
- Background mein chalao, PC ko sone se roko, aur beech-beech mein haal batao.
- Ruk jaye to wahi command dobara: bane hue frame chhod kar aage badhta hai.
- Ek hi shot badla ho to `06_renders/frames` mein sirf us shot ke frame hatao aur dobara chalao.

## 11. Final

- `reel captions` dikhata hai caption kahan toote. `02_script/captions.txt` mein sirf `|` hilao.
- `04_scenes/sfx.json` mein sound effects likho (list `scripts/sound.py` ke upar hai). Jo screen par hota hai uski awaaz do; har cheez par awaaz shor lagta hai.
- `reel final` ke baad `07_final/parts/captions_check.png` dekho, phir user se poori video sunwao.
- Upload ya publish user ka kaam hai. Khud mat karo.

## Galtiyan jo ho chuki hain, aur unka rule

Yeh sab asli project mein hui thi. Kai rule kit mein pehle se lage hain; code badalte waqt inhe mat todna.

### Dikhne wali

| Galti | Rule |
|---|---|
| Liquid kaala pad gaya | `juice()` lo: thoda emission aur sss, taaki andhere mein bhi rang dikhe |
| Gilaas kaala ho gaya | patle kaanch par `thin_glass()`. `glass()` thos cheez (barf, heera) ke liye |
| Rangeen background par paani mata-maila | `glass(..., glow=.2)` |
| Bulbulon ke kaale ghere, do bulbule aankhon jaise lage | `bubble_mat()`, aur subject ke saamne do barabar gol cheezein mat rakho |
| Table ke peeche horizon ki lakeer | `floor()` door jaakar background mein ghul jaata hai |
| Chamakte farsh par safed dhabba | `lights()` ki neechi light reflection mein band hai |
| Khokhli cheez ka munh ulti taraf | `facing(direction)` |
| Pipe ya deewar ka kata sira frame mein | raasta aur `Field` frame ke bahar tak badhao |
| Text kinare par kata | `text3d` chhota rakho; frame mein dono taraf 8% jagah chhodo |
| Devanagari 3D text mein seam | screen par Hinglish roman hi rakho; 3D text remesh hota hai |
| Ek hi cheez se scene khaali | background saaf, par subject frame ka 50-70% bhare |

### Hilne wali

| Galti | Rule |
|---|---|
| Goliyan har frame mein nayi jagah kaanpi | `simulate()` ek baar chalao, `@lru_cache` mein rakho, `at_frame()` se padho |
| Cheez ruk-ruk kar sarki | `smooth_track()` |
| Raaste par chalte hue jhatke | index ya `searchsorted` se nahi, `on_path()` se (beech ka maan nikalta hai) |
| Random har frame badla | har jagah `np.random.default_rng(FIXED)` |
| Text ka size badalne par akshar kaanpe | poore size par banao, object ka `scale` badlo, kabhi 0 nahi: `pop()` |
| Teer ek frame mein achanak aaya | `arrow(grow=0.05..1)` |
| Pehla second ruka hua tha | pehle frame se hi action beech mein ho |
| Aakhri second mara hua tha | ant tak halki dhadkan, lehar ya ghoomna |
| Subject frame se bahar behta gaya | camera ka target subject ke saath chalao |
| Cheezein ek doosre mein ghusi | tez pal ke frame patti mein dekho, y (gehrai) alag karo |
| Zoom-in ke baad scene ke kinare dikhe | transition kit sambhalta hai; background bada rakho |

### Kaam ke tareeke wali

| Galti | Rule |
|---|---|
| Blender ne render drive ki jad mein likh diya | Blender ko hamesha absolute path |
| Hindi chhapne par program ruka | UTF-8 output; apni nayi script mein bhi rakho |
| Do Blender se zyada chalane par RAM bhari | RAM dekh kar 1-2, `--workers` se badlo |
| Aadha likha frame poora maana gaya | pehle temp naam, poora hone par asli naam |
| Code badla par purane frame bache rahe | badle hue shot ke frame hatao, warna do version mil jaate hain |
| User ki awaaz ki speed badalne ka mann | sirf khamoshi kaato, speed kabhi nahi |
| Line ka pehla shabd der se shuru dikha | line ki seema asli khamoshi par bithao (`align` karta hai) |
| Sound effect dab gaye ya voice par chadh gaye | voice se ~15 dB neeche, bolte waqt aur 4.5 dB kam; `project.json` ka `sfx_gain` |
| Final bahut tez ya dheemi awaaz | naap kar -11 LUFS (`final` karta hai) |
| Render ka samay pehle nahi bataya | shuru mein hi batao, aur draft se pehle galtiyan pakdo |
| "Sab theek hai" bina dekhe | har still, patti aur caption sheet khud kholo; jo nahi jaancha wo saaf likho |

## Aur padho

- `references/style-reading.md`: reference ko kaise padhna hai aur `style.json` ka har number (step 3)
- `references/object-recipes.md`: kis cheez ke liye kaunsa tool, code ke saath (step 4 aur 7)
- `examples/barf/`: poora chalta hua namoona
