# Astra Motion

An agent skill for making short launch films where the words move with the world. Start with a brief, a reference clip or a few screenshots. Finish with a rendered MP4, a timed soundtrack and an edit you can change.

[![A four-point star bursts over an alpine lake. The words “lit the sky.” reflect in the water.](assets/aurora.jpg)](https://github.com/orev7s/astra-motion/releases/latest/download/Build-Me-a-World-2027.mp4)

**Build Me a World** &nbsp;·&nbsp; 18.25 seconds &nbsp;·&nbsp; 24 fps &nbsp;·&nbsp; Stereo

[Watch the 720p film](https://raw.githubusercontent.com/orev7s/astra-motion/main/assets/build-me-a-world.mp4) &nbsp;·&nbsp; [Download the 1080p master](https://github.com/orev7s/astra-motion/releases/latest/download/Build-Me-a-World-2027.mp4) &nbsp;·&nbsp; [Download the skill](https://github.com/orev7s/astra-motion/releases/latest/download/astra-motion.zip)

Eight launch pages twist into a loop. A wall of browser windows spells GPT-7. The camera slips through the P as the windows flip over to become the shore of a lake. A star takes off, a cursor drags it through the seasons and a map finds you on the water.

![The browser loop, the GPT-7 window sculpture, Claude at sunset and a live map tracking a kayak](assets/sequence.jpg)

## Give it to an agent

The whole folder is the skill. Clone it into the skills directory for your agent, or unzip the [release](https://github.com/orev7s/astra-motion/releases/latest) there. Keep the included media and scripts next to [SKILL.md](SKILL.md).

**Codex**

```sh
gh repo clone orev7s/astra-motion ~/.agents/skills/astra-motion
```

**Claude Code**

```sh
gh repo clone orev7s/astra-motion ~/.claude/skills/astra-motion
```

Start a new session. Invoke `$astra-motion` in Codex or `/astra-motion` in Claude Code. Other agents can read [SKILL.md](SKILL.md) directly. Try giving the agent a screen recording and this brief.

> Make an 18-second launch film for this drawing app. Start with my cursor drawing a circle. Fly through it into the canvas. Let the title appear in the wet paint, then pull back to reveal the finished poster. Give the brush, the dive and the last click distinct sounds. Deliver a 1080p MP4 and the editable timeline.

For a new production, the recommended setup is **GPT-6.3 Astra on Persistent** with image generation, audio generation, code execution, FFmpeg and the ability to inspect frames and listen to audio. The skill includes guidance for other models and for hosts that don't expose effort. The example runs locally without generation services.

## Try it locally

With Python 3.9+, FFmpeg 6+ and ffprobe on your path, run these commands from the repository root. They inspect the bundled film and rebuild the seven sections of its timeline using the stereo mix.

```sh
python3 scripts/cut.py inspect assets/build-me-a-world.mp4 --sheet frames.png \
  --frames 136 211 221 232 276 281 314 357 373
python3 scripts/cut.py render references/remix.json remix.mp4 --sheet cuts.png
```

Open the two review sheets. Watch how the pages, words and camera move through each cut. The [shot map](references/shot-map.md) pairs every change in the picture with its sound.

| I want to… | Start here |
| --- | --- |
| Make a film from a new brief | [Agent instructions](SKILL.md) |
| Study the 438 frames and sound cues | [Shot map](references/shot-map.md) and [frame ledger](studio/ledger.json) |
| Change clips, durations, stills or sound | [Editing guide](references/editing.md) and [sample timeline](references/remix.json) |
| Bend my screens into a loop, fly through a word or time a starburst | [3D renderer guide](references/renderer.md) |
| Change reflections, weather or the camera path | [Scene source](studio/src) and [shaders](studio/src/shaders) |

The optional renderer runs on Linux with Python 3.12, Cairo and OpenGL 3.3 via EGL. Mesa software rendering works. Once you finish [setup](references/renderer.md#set-up), try the following with your own screenshots.

```sh
.venv/bin/python studio/render.py --frame 211 --word DROP \
  --pages home.png canvas.png gallery.png -o title.png
.venv/bin/python studio/render.py --range 202 244 --word DROP \
  --pages home.png canvas.png gallery.png --demo-audio -o dive.mp4
```

## About the example

The included [film](assets/build-me-a-world.mp4) has a generated instrumental score and custom sound design. The renderer uses the finished eye shot from that film by default. Supply a close-up with `--eye` to make your own reflection. The reference recording and its original music are excluded.

The example is independent of the companies depicted. Brand names and marks belong to their owners. The bundled marks come from [Lobe Icons](studio/assets/marks/LICENSE.txt). Inter and Liberation include their [font licenses](studio/assets/fonts).
