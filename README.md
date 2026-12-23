# 3d-shorts-skill-aiwithfz

**Give it the 3D look of a photo or video, and get your own new 3D objects in that same look.**

This is a skill for Claude Code and Google Antigravity. The AI studies a reference, works out how its 3D style is made, and then builds new objects in that style with code. If you want, it turns those objects into a complete vertical reel: script, voice, shot plan, test photos, preview, captions, sound and the final MP4.

▶️ **Watch the full video (Hindi):** [Claude Opus 5.6 - I Made My Zack D Films Style 3D Animation Videos (FREE Skill)](https://youtu.be/yprMg8wnyYM)

![The same three objects in three different looks](assets/demo-styles.jpg)

*The code for the fish, the molecule and the scales is the same in every row. Only the look has changed.*

## What "copying a style" means

The AI looks at five things in the reference:

| | What it looks at | What carries over to the new object |
|---|---|---|
| **Shape** | how round the edges are, how thick the parts are, how much detail there is | the same roundness and proportions |
| **Material** | plastic, clay, jelly, metal, glass | the same shine and surface |
| **Light** | where it comes from, soft or hard, coloured edges | the same shadows and glow |
| **Camera** | lens, height, background blur, movement | the same viewpoint and pace |
| **Colours** | background, main colour, attention colour | the same palette, in one file |

All of it is written to `style.json`. Change one number and every object changes with it.

**The look is copied, not the thing itself.** The skill does not take characters, logos, names or whole scenes from a reference. Same mood, your own objects.

## What it can make

- Everyday things: phones, bottles, boxes, glasses, food
- Animals, fruit, organs and other soft, joined shapes
- Cutaways that show the layers inside: soil, cables, tubes, fruit
- Water, ice, bubbles, jelly, juice
- Crowds of objects that really fall and collide
- 3D text and arrows for explaining things

![Four shots from the sample reel](assets/demo-shots.jpg)

*The sample that comes with the skill: "Why ice floats".*

## How to use it

After installing, just ask in Claude Code or Antigravity:

> Study the 3D look of this photo and make a tea cup, a biscuit and a kettle in the same style.

> There is a video in 01_reference. Copy its style and make a 25 second reel about how electricity is made.

> I have no reference. I want a clay look. Topic: how bees make honey.

> I want to make a 3D reel.

You can ask in any language, and the reel can be in any language that has a matching voice.

What happens next:

1. **Five questions:** topic, length, language, voice and look. Anything you have already said is skipped
2. The **look** is studied and written down
3. **Objects** are built and compared side by side with the reference
4. **Script** and **voice** (computer voice, or your own recording)
5. **Shot plan** and **test photos**
6. **Your approval.** The full render will not start without it
7. **Preview**, then the **final reel** with captions and sound

If you only want objects, you can stop at step 3.

## Install

### Claude Code

Put the folder in Claude's skills folder and keep its name:

| System | Location |
|---|---|
| Windows | `%USERPROFILE%\.claude\skills\3d-shorts-skill-aiwithfz` |
| Mac / Linux | `~/.claude/skills/3d-shorts-skill-aiwithfz` |

With git:

```
git clone https://github.com/aiwithfz/3d-shorts-skill-aiwithfz ~/.claude/skills/3d-shorts-skill-aiwithfz
```

(On Windows, run this in PowerShell.)

Then open a new Claude Code session and type: *"run the 3d-shorts skill check"*. If anything is missing, it tells you how to install it.

### Google Antigravity

1. Make a new folder for your reels and open a terminal in it (PowerShell on Windows).
2. Run:

   ```
   git clone https://github.com/aiwithfz/3d-shorts-skill-aiwithfz .agents/skills/3d-shorts-skill-aiwithfz
   ```

3. Open that folder in Antigravity and start a new chat.
4. Type: *"run the 3d-shorts skill check"*. If anything is missing, it tells you how to install it.
5. Then type: *"I want to make a 3D reel"* and answer the questions.

To have the skill in every project, put it in Antigravity's global skills folder instead:

| System | Location |
|---|---|
| Windows | `%USERPROFILE%\.gemini\config\skills\3d-shorts-skill-aiwithfz` |
| Mac / Linux | `~/.gemini/config/skills/3d-shorts-skill-aiwithfz` |

Antigravity's free plan has a weekly limit, so a reel may not fit into it in one go.

## Requirements

- Claude Code or Google Antigravity
- Python 3.10 or newer, and `pip install -r requirements.txt`
- Blender 4.2 or newer (tested with 5.2)
- ffmpeg
- A GPU is optional. If you have one it is used automatically; if not, the skill warns you first that rendering will be slow

Blender and ffmpeg are found automatically. If yours are in an unusual place, set `BLENDER_PATH` and `FFMPEG_PATH`.

## Good to know

- **This is not an AI image generator.** It does not turn a photo into an exact 3D scan. The AI understands the look and builds the object from scratch.
- **It takes time.** A full quality 30 second reel can take quite a while, and much longer without a GPU. That is why test photos and a small draft come first.
- **Voice and internet:** for the computer voice, your script text is sent to Microsoft's online service. Your own recording stays on your computer.
- **Realistic human faces** do not come out well this way. Objects, animals and diagrams work best.
- **Where it was tested:** Windows with an NVIDIA GPU, in Claude Code and in Google Antigravity (one complete 30 second English reel). There is code for Mac and Linux, but it has not been run there.
- **The result depends on the AI model.** The model writes the code for the objects, so another model can give a different quality.

## Folders

```
SKILL.md       the full method for the AI, and rules learned from real mistakes
references/    how to read a look, and recipes for objects
blender/       code for objects, materials, light and camera
scripts/       reel.py: all commands
templates/     empty starting point for a new project
examples/      a working sample
assets/        studio light and demo pictures
```

## License

MIT, see [LICENSE](LICENSE). The studio light file is CC0, see [assets/CREDITS.md](assets/CREDITS.md).
