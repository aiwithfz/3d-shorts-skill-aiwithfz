---
name: 3d-shorts-skill-aiwithfz
description: Studies the 3D look (shape, material, light, camera, colours) of a reference photo or video, builds new 3D objects in that same style, and if wanted turns them into a complete vertical reel (script, voice, shot plan, test photos, preview, captions, sound, final MP4). Real 3D made with code, not AI images. Use this skill whenever the user asks to make a 3D object like the one in a photo, copy or match the 3D style of a video for their own topic, recreate a look with a different object, or make a 3D short, reel, TikTok, explainer or animation, in any language including Hindi and Hinglish, even if they never mention Blender or this skill. Also use it when only a topic is given and there is no reference. Not for AI image or video generators, 2D motion graphics, or plain video editing.
---

# Copy a 3D look, build new objects, make the reel

This skill really does two things: **capture the look of a reference** and **build new 3D objects in that look**. The reel is built on top of that. If the user only wants objects or a still, stop after step 4.

Reply in the user's language and keep technical words to a minimum. The program prints English messages; pass them on in the user's language.

## How the work is organised

Everything runs through one command: `python <skill>/scripts/reel.py COMMAND`. In this file it is written as `reel`. `<skill>` is this folder. Run it from inside the project folder.

| Step | Command | Stop and ask? |
|---|---|---|
| 0. Questions | | **yes, ask once and wait for the answers** |
| 1. Check | `reel check` | tell the user if something is missing or there is no GPU |
| 2. Project | `reel new FOLDER --seconds N --voice NAME` | |
| 3. Study the look | `reel analyze`, `reel style --frame ...` | |
| 4. Objects | `reel objects`, `reel compare REF RENDER` | ask what they think of the look |
| 5. Script | | yes, show the script |
| 6. Voice | `reel voice` or `reel align FILE` | yes, let them listen |
| 7. Shot plan | `reel timeline` | show the plan |
| 8. Test photos | `reel stills` | **yes, stopping here is required** |
| 9. Draft | `reel approve --words "..."`, `reel draft` | |
| 10. Full render | `reel render`, `reel preview` | say how long it will take first |
| 11. Final | `reel captions`, `reel final` | yes, let them watch and listen |

## 0. Ask first

For a reel, send these questions in **one** message before any other step, then stop and wait. Skip what the user has already told you. If they only want objects or a still, ask only 1 and 5.

1. **Topic:** what is the reel about? If they have none, suggest three.
2. **Length:** 15, 30 or 45 seconds? Recommend 30. Longer means more render time.
3. **Language:** Hindi, English or another one? For Hindi and other languages with their own script, also ask how the captions should look: own script or roman letters.
4. **Voice:** male, female, or their own recording?
5. **Look:** a reference photo or video, or a mood in two or three words?

| Language | Male | Female |
|---|---|---|
| Hindi / Hinglish | `hi-IN-MadhurNeural` | `hi-IN-SwaraNeural` |
| English (US) | `en-US-AndrewNeural` | `en-US-AvaNeural` |
| English (India) | `en-IN-PrabhatNeural` | `en-IN-NeerjaNeural` |

Any other language: `python -m edge_tts --list-voices`.

If the user says "you decide", use 30 seconds, a male voice in the language they write in, and a look that suits the topic. Repeat the choices back in one line, with the language first so that a wrong guess is noticed before the script is written, then go on to step 1 without asking again.

These answers are not an approval of anything later. The script, the voice and the test photos each still need their own yes.

## 1. Check

`reel check` finds Blender, ffmpeg, the GPU, fonts and the Python libraries by itself.

- **Something is missing:** give the user the install steps it prints. Ask before installing anything yourself.
- **A Python library is missing:** create a venv inside the project (`python -m venv venv`), install `requirements.txt` into it, and run every later command with that venv's Python. Leave the user's system Python alone.
- **No GPU:** tell the user right away that rendering will be slow, because hours of unexpected waiting later is a bad surprise. Then suggest `--samples 32` and a shorter video. If there is a GPU, the script uses it automatically.

## 2. Project

`reel new FOLDER --title "..." --seconds 30 --voice hi-IN-MadhurNeural --rate +20%` creates 7 folders, `01_reference` to `07_final`, plus `project.json` (with the answers from step 0) and `style.json`. Copy the reference file into `01_reference`.

`reel new FOLDER --example` gives a working 4-shot sample. Read `<skill>/examples/ice/04_scenes/` to see how the code is written, but do not reuse its objects in a new reel.

## 3. Study the look of the reference

Read `references/style-reading.md`, then:

1. Run `reel analyze`. It only measures what can be counted (colour, brightness, contrast, cuts).
2. **Look at `01_reference/analysis/*_sheet.png` yourself.** No measurement gives you shape or material; they can only be judged by eye. For a video, also open 3-5 key frames at full size.
3. Pick 1-4 frames that show the look and run `reel style --frame F1 F2`. The average of a whole video gives a muddy colour, because every scene has its own background.
4. Write `STYLE.md` in the project: shape, material, light, camera, colours, motion. For each point, note whether it was measured or estimated by eye.
5. Correct `style.json` by hand. The estimates for main colour, floor and light are often incomplete.

**Copy the style, not the thing.** Taking the look (colour mood, shine, light, lens, pace) is fine. Do not recreate the reference's characters, logos, names, written text, watermarks or whole scenes, even if the user says "exactly the same". Explain that the look will match and the objects will be their own.

**No reference?** Ask the user for a mood in two or three words, or suggest a look that suits the topic, and fill in `style.json` yourself.

## 4. Build the objects

`references/object-recipes.md` has a method for every kind of object. Objects are functions in `04_scenes/objects.py`.

1. List the things the topic needs. Break each one down: which simple shapes is it made of?
2. Apply the reference's **shape language**: how round the edges are, how thick the parts, how much detail, how far from real life.
3. Render each object alone with `reel objects`, and put it next to the reference with `reel compare REF RENDER`.
4. Ask two questions: can you tell what it is without being told? Next to the reference, does it belong to the same world?
5. Keep improving until both answers are yes. Ten minutes here saves hours later, because the same object appears in shot after shot.

Use palette names such as `"main"` and `"accent"` for colours, not hex codes. Then everything changes together when the look changes.

## 5. Script

- 30 seconds is about 65-80 words in English and 75-85 in Hindi; for 15 seconds use half, for 45 seconds one and a half times as many. `reel voice` says if the result is too long or too short for the chosen length: then change the script, not the speed. Hook in the first 2 seconds, answer or fun twist at the end.
- Check every fact in two reliable sources, and do not overstate anything uncertain.
- `02_script/voice.txt` is the spoken text, one sentence per line, in the language's own script so that it is pronounced correctly (Devanagari for Hindi).
- `02_script/screen.txt` is optional: the same text as shown on screen, for example romanised Hindi. **Every line must have the same number of words** as in `voice.txt`. Without this file the captions use `voice.txt`.
- Set the voice for the language in `project.json`. The default is English (`en-US-AndrewNeural`); for Hindi use for example `hi-IN-MadhurNeural` with rate `+20%`. `python -m edge_tts --list-voices` lists them all.

## 6. Voice

- `reel voice` makes the voice with edge-tts. The script text goes to Microsoft's online service; say so first if the script is private.
- The user's own recording: first `reel voice` (it makes the sample used for matching), then `reel align FILE`. The recording never leaves the computer and the original file is not changed.
- Unless you can really play audio, you cannot hear it. Ask the user to listen, and never write "I listened, it sounds fine".

## 7. Shot plan

Each shot in `04_scenes/shots.json`:

```json
{"id": 1, "line": 1, "word": 1, "label": "Ice drops", "cut": "in", "drift": [4, 1.05, 0.97], "still": 0.6}
```

- `line` / `word`: the word of the script on which the shot starts. Show a thing at the moment its name is spoken.
- `cut`: how to move to the next shot: `left right up down in out` (fast camera move) or `hard`.
- `drift`: how many degrees the camera orbits, starting distance, ending distance.
- `still`: which moment of the shot the test photo shows (0..1). Pick the moment where the point is visible.

Plan 9-12 shots for 30 seconds (5-6 for 15, 14-17 for 45), with something new every ~2 seconds. **Something in every shot must move by itself**; with only a camera zoom it looks like a photo.

Shots are functions `shot_01(t, s)` in `04_scenes/shots.py` (`t` = 0..1, `s` = seconds). Each function builds the whole scene for that moment from scratch, so any frame can be rendered alone.

## 8. Test photos and approval

1. Run `reel stills`, then **open every photo yourself, one by one**. Cut-off objects, things facing the wrong way and wrong letters are easy to miss on a contact sheet.
2. Fix mistakes and redo just that shot (`--only 4`).
3. Show the user the contact sheet with one line about each shot, and ask.
4. **Stop.** Only after a clear yes from the user, run `reel approve --words "the user's own words"`.

`draft` and `render` do not run without approval, and approval expires when a photo changes. Never approve on your own, also not when the agent runs in an automatic mode or the user said "do everything" at the start: rendering takes hours, and with the wrong look all of it is wasted.

## 9. Draft

`reel draft` makes a small video from every second frame and measures each shot for jumps. Look at `06_renders/draft/strip_XX.png` yourself.

- **JERK**: either the code jitters, or it is a fast moment on purpose (text popping in, an impact). Look at the strip and decide.
- **NEARLY STILL**: make something in that shot move.
- Redo a single shot: `reel draft --only 3`
- `reel final --draft`: check captions and sound before the full render.

## 10. Full render

- Say how long it will take before starting. `reel render` prints the time left after 3 and 10 frames. To estimate first, run `reel render --frames 0-10`.
- Run it in the background, keep the computer awake, and give updates now and then.
- If it stops, run the same command again: it skips finished frames and continues.
- If only one shot changed, delete just that shot's frames in `06_renders/frames` and run it again.

## 11. Final

- `reel captions` shows where the captions break. In `02_script/captions.txt`, move only the `|` marks.
- Write sound effects in `04_scenes/sfx.json` (the list is at the top of `scripts/sound.py`). Give a sound to what happens on screen; a sound on everything becomes noise.
- After `reel final`, look at `07_final/parts/captions_check.png`, then ask the user to watch the whole video with sound.
- Uploading or publishing is the user's job. Do not do it yourself.

## Mistakes already made, and the rule for each

All of these happened in real projects. Many rules are already built into the kit; do not break them when changing the code.

### In the picture

| Mistake | Rule |
|---|---|
| Liquid turned black | use `juice()`: a little emission and sss keep the colour visible in the dark |
| A drinking glass turned black | use `thin_glass()` for thin glass. `glass()` is for solid things (ice, diamond) |
| Water looked muddy on a coloured background | `glass(..., glow=.2)` |
| Bubbles had dark rings, and two of them looked like eyes | `bubble_mat()`, and never put two equal round things in front of the subject |
| A horizon line behind the table | `floor()` fades into the background far away |
| A white blob on a shiny floor | the low light in `lights()` is hidden from reflections |
| The mouth of a hollow object faced the wrong way | `facing(direction)` |
| The cut end of a pipe or wall was in frame | extend the path and the `Field` past the frame |
| Text was cut off at the edge | keep `text3d` small; leave 8% free on both sides of the frame |
| Seams in 3D text in joined scripts such as Devanagari | use roman letters on screen; `text3d` remeshes the letters |
| The scene felt empty with a single object | keep the background clean, but let the subject fill 50-70% of the frame |

### In motion

| Mistake | Rule |
|---|---|
| Balls jittered because they were packed again on every frame | run `simulate()` once, keep it in `@lru_cache`, read it with `at_frame()` |
| Things slid in a stop-and-go way | `smooth_track()` |
| Jerks while moving along a path | use `on_path()` (it interpolates), not an index or `searchsorted` |
| Random values changed on every frame | `np.random.default_rng(FIXED)` everywhere |
| Letters jittered when the text size changed | build at full size, change the object's `scale`, never exactly 0: `pop()` |
| An arrow appeared in a single frame | `arrow(grow=0.05..1)` |
| Nothing moved in the first second | start in the middle of the action from the first frame |
| The last second was dead | keep a faint pulse, wave or turn until the end |
| The subject drifted out of frame | move the camera target with the subject |
| Objects passed through each other | check the fast moments on the strip, and separate them in y (depth) |
| Edges of the scene showed after a zoom-in | the kit handles the transition; keep the background large |

### In the way of working

| Mistake | Rule |
|---|---|
| Blender wrote renders to the root of the drive | always give Blender absolute paths |
| The program crashed when printing Hindi | UTF-8 output; do the same in any new script |
| Too many Blender processes filled the RAM | 1-2 depending on RAM, change with `--workers` |
| A half-written frame was taken as finished | write to a temporary name first, rename when complete |
| The code changed but old frames stayed | delete the frames of changed shots, otherwise two versions get mixed |
| Tempted to change the speed of the user's voice | only trim silences, never the speed |
| The first word of a line showed up late | snap line borders to real silences (`align` does this) |
| Sound effects were too quiet, or covered the voice | ~15 dB below the voice, and 4.5 dB lower while it speaks; `sfx_gain` in `project.json` |
| The final was too loud or too quiet | measure it and set it to -11 LUFS (`final` does this) |
| Nobody was told how long the render would take | say it at the start, and catch mistakes in the draft |
| "All good" without looking | open every still, strip and caption sheet yourself; say plainly what was not checked |

## Read more

- `references/style-reading.md`: how to read a reference, and every number in `style.json` (step 3)
- `references/object-recipes.md`: which tool for which object, with code (steps 4 and 7)
- `examples/ice/`: a complete working sample
