# Reference ka look kaise padhein

Contact sheet dekh kar har sawaal ka jawab `STYLE.md` mein likho. **[N]** naapa hua, **[A]** dekh kar andaza.

## 1. Shape (sabse pehle yahi)

Rang badalne se style nahi badalta, shape badalne se badalta hai.

- **Kinare:** teekhe, halke gol, ya bilkul phoole hue? Kinare ki golai cheez ki motai ka kitna hissa hai? → `cube(round_=...)`, `smin(..., k)`
- **Motai:** cheezein asli se moti/chhoti hain (toy jaisi) ya sahi naap ki?
- **Detail:** pores, kharonch, silai dikhti hai, ya saada satah?
- **Badhava:** aankh, sir, haath asli se bade? Kitne guna?
- **Seedhapan:** ekdum barabar, ya haath se bana hua sa tedha? → `fbm`, `lump`
- **Andar ka hissa:** cheez kati hui dikhate hain? Parat kitni, rang kya? → `wall`, `flesh(ramp=...)`

## 2. Material

Chamak ka dhabba (highlight) dekho. Wahi sab batata hai.

| Highlight | Matlab | style.json `material` |
|---|---|---|
| chhota, teekha, safed | gloss plastic, lacquer | roughness .10-.20, coat .8-1 |
| naram kinare wala | satin, rubber | roughness .25-.40, coat .3-.6 |
| bahut phaila, mushkil se dikhe | clay, matte | roughness .7-.9, coat 0 |
| patle hisse chamakte hain, kinare garam | wax, gum, skin | sss .2-.5, ya `soft()` |
| aas-paas ka scene dikhta hai | metal | `metal()` |

Ek hi scene mein 2-3 material kaafi hote hain. Har cheez alag material ki ho to look bikhar jaata hai.

## 3. Light

- **Key kahan se?** Parchhai ki ulti taraf. → `light.key_side`
- **Badi ya chhoti?** Parchhai ka kinara naram = badi light. → `key_size` (3 naram, 1 teekhi, 5 bahut naram)
- **Rim hai?** Kinare par chamakti lakeer, kaunse rang ki? → `rim`, `rim_color`
- **Andhere hisse:** kaale, ya kisi rang ke? Rangeen ho to wahi `fill_color`, zyada ho to `fill` badhao.
- **Kul roshni:** `hdri` (.3 andhera studio, .75 aam, 1 khula)

## 4. Camera

- **Lens:** paas ki cheez phool kar badi lage to wide (24-35). Chapta aur shaant lage to 70-100. Beech mein 50.
- **Fstop:** background ekdum dhundhla 1.4-2, halka 2.8-4, sab saaf 8.
- **Unchai:** table level, upar se 30°, ya seedha upar?
- **Jagah:** subject kitna bhara hai? Caption ki jagah kahan chhodi hai?
- **Chaal:** kabhi rukta hai? Ek shot kitne second? Shot kaise badalta hai? `analyze` ke `cuts` mein tez camera move bhi gine ja sakte hain, isliye frame dekh kar pakka karo.

## 5. Rang

- Background: beech aur kinare ka rang → `background.glow`, `edge` (`mid` dono ke beech)
- Subject ka rang background ke saamne garam/thanda? 2-3 main rang kaunse?
- `palette`: `main` (hero), `second` (doosri cheez), `accent` (dhyan kheenchne wala), `light`, `dark`, `arrow` (samjhane wale nishan)
- Apne naam bhi jod sakte ho: `"ice": "#DDF4FF"`, phir code mein `plastic("x", "ice")`

## 6. `style.json` ke number

| Kahan | Kya | Aam range |
|---|---|---|
| `background.size` | glow kitna faila | .4 - .9 |
| `background.center` | glow kahan (0,0 neeche baayan) | [.5, .58] |
| `light.key / rim / fill` | light ki taakat | 150-400 / 100-700 / 30-120 |
| `floor.kind` | `smooth`, `wood`, `none` | |
| `floor.roughness` | kam = sheeshe jaisa farsh | .15 - .8 |
| `render.view` | `Khronos PBR Neutral` rang sahi rakhta hai, `AgX` filmy | |
| `render.exposure` | poori photo ki roshni | -1 se 1 |

## 7. Milana

`reel compare REF RENDER` dono ko saath rakhta hai aur batata hai kaunsa number kidhar le jaana hai. Yeh kram rakho: **background → roshni → shape → material → rang**. Ek baar mein ek hi cheez badlo, warna pata nahi chalta kisne kya kiya.

Naap kareeb aane ke baad bhi alag lage, to wajah lagbhag hamesha shape hoti hai: kinare zyada teekhe ya hisse zyada patle.
