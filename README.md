# 3d-shorts-skill-aiwithfz

**Ek photo ya video ka 3D look do, aur usi look mein apni nayi 3D cheezein banwao.**

Yeh Claude Code ki ek skill hai. Claude reference dekh kar samajhta hai ki uska 3D style kaise bana hai, phir usi style mein naye objects code se banata hai. Chaho to un objects se poori vertical reel bhi ban jaati hai: script, awaaz, shot plan, test photos, preview, captions, sound aur final MP4.

![Wahi teen cheezein, teen alag look mein](assets/demo-styles.jpg)

*Upar: machhli, molecule aur taraazu ka code ek hi hai. Har row mein sirf look badla hai.*

## Style copy ka matlab

Claude reference mein yeh paanch cheezein dekhta hai:

| | Kya dekhta hai | Nayi cheez mein kya aata hai |
|---|---|---|
| **Shape** | kinare kitne gol, hisse kitne mote, detail kitni | wahi golai, wahi mota-patla mizaaj |
| **Material** | plastic, clay, jelly, dhaatu, kaanch | wahi chamak aur wahi satah |
| **Light** | kahan se aa rahi hai, naram ya teekhi, kinare par rang | wahi parchhai aur glow |
| **Camera** | lens, unchai, dhundhla background, chaal | wahi nazar aur wahi raftaar |
| **Colours** | background, main rang, dhyan kheenchne wala rang | wahi palette, ek file mein |

Yeh sab `style.json` mein likha jaata hai. Ek number badlo, saari cheezein saath badal jaati hain.

**Look copy hota hai, cheez nahi.** Reference ke character, logo, naam ya poora scene skill nahi uthati. Mizaaj wahi, cheez aapki.

## Kaisi cheezein ban sakti hain

- Roz ki cheezein: phone, bottle, dabba, gilaas, khaana
- Jaanwar, phal, organ aur doosri naram judi hui shape
- Kati hui cheez jiske andar ki paratein dikhen: zameen, cable, nali, phal
- Paani, barf, bulbule, jelly, juice
- Bahut saari cheezein jo sach mein girti aur takrati hain
- 3D text aur samjhane wale teer

![Namoona reel ke chaar shot](assets/demo-shots.jpg)

*Skill ke saath aaya namoona: "Barf paani par kyon tairti hai".*

## Kaise use karein

Install ke baad Claude Code mein seedha likho:

> Is photo ka 3D look samjho aur usi style mein ek chai ka cup, ek biscuit aur ek ketli banao.

> 01_reference mein ek video hai. Uska style copy karke "bijli kaise banti hai" par 25 second ki reel banao.

> Reference nahi hai. Clay jaisa look chahiye, topic: madhumakkhi shahad kaise banati hai.

Aage ka raasta:

1. **Look** samajh kar likha jaata hai
2. **Objects** bante hain aur reference ke saath rakh kar milaye jaate hain
3. **Script** aur **awaaz** (computer ki, ya aapki apni recording)
4. **Shot plan** aur **test photos**
5. **Aapka approval.** Iske bina poora render shuru hi nahi hota
6. **Preview**, phir **final reel** captions aur sound ke saath

Sirf objects chahiye to step 2 par ruk sakte ho.

## Install

Folder ko Claude ke skills folder mein rakho, naam wahi rehne do:

| System | Jagah |
|---|---|
| Windows | `%USERPROFILE%\.claude\skills\3d-shorts-skill-aiwithfz` |
| Mac / Linux | `~/.claude/skills/3d-shorts-skill-aiwithfz` |

Git ho to seedha:

```
git clone https://github.com/aiwithfz/3d-shorts-skill-aiwithfz ~/.claude/skills/3d-shorts-skill-aiwithfz
```

(Windows par yeh PowerShell mein chalao.)

Phir naya Claude Code session kholo aur likho: *"3d-shorts skill ka check chalao"*. Kuch kam ho to install ka tareeka wahi bata dega.

## Requirements

- Claude Code
- Python 3.10 ya naya, aur `pip install -r requirements.txt`
- Blender 4.2 ya naya (jaanch 5.2 par hui hai)
- ffmpeg
- GPU zaroori nahi. Ho to apne aap use hota hai; na ho to skill pehle hi bata degi ki render slow hoga

Blender aur ffmpeg apne aap dhoondhe jaate hain. Kisi alag jagah rakhe hon to `BLENDER_PATH` aur `FFMPEG_PATH` set karo.

## Pehle jaan lo

- **Yeh AI photo generator nahi hai.** Photo se hu-ba-hu 3D scan nahi nikalta. Claude look samajh kar cheez naye sire se banata hai.
- **Samay lagta hai.** 30 second ki poori quality reel mein kaafi der lag sakti hai, bina GPU ke bahut zyada. Isliye pehle test photos aur chhota draft bante hain.
- **Awaaz aur internet:** computer wali awaaz ke liye script ka text Microsoft ki online service ko jaata hai. Aapki apni recording aapke PC par hi rehti hai.
- **Insaan ka asli chehra** is tareeke se achha nahi banta. Cheezein, jaanwar aur diagram sabse achhe bante hain.
- **Kahan jaancha gaya:** Windows par, NVIDIA GPU ke saath. Mac aur Linux ka code hai, par wahan chala kar nahi dekha gaya.

## Folder

```
SKILL.md       Claude ke liye poora tareeka aur galtiyon se bane rule
references/    look kaise padhna hai, objects ki recipe
blender/       objects, material, light aur camera ka code
scripts/       reel.py: saare command
templates/     naye project ka khaali dhaancha
examples/      chalta hua namoona
assets/        studio light aur demo photos
```

## License

MIT, dekho [LICENSE](LICENSE). Studio light ki file CC0 hai, dekho [assets/CREDITS.md](assets/CREDITS.md).
