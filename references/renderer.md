# Render the working scenes

The optional [studio](../studio/render.py) renders the 3D surfaces, window textures, tracking graphics, type, weather and light from the film. Use it for original shots and experiments. For cutting finished footage or listening to the demo, skip the studio install and use [the portable editor](editing.md).

## Set up

Run from the root of a working copy. These commands were tested on Linux with Python 3.12, FFmpeg and ffprobe, Cairo and an EGL driver for OpenGL 3.3. Mesa software rendering works on a CPU. FFmpeg needs the libx264 and AAC encoders. Use an environment separate from your other projects.

```sh
python3 studio/render.py --list
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r studio/requirements.txt
.venv/bin/python studio/render.py --frame 136 -o loop.png
.venv/bin/python studio/render.py --range 263 295 --demo-audio -o burst.mp4
python3 scripts/cut.py inspect burst.mp4 --sheet burst.png --frames 3 12 13 14 18 27
```

Open both PNGs. The strip should have a moving star, a dim pre-impact frame, a white core, a four-point remnant and an aurora. The interval is half-open. Frames 263 through 294 give 32 frames. The inspection sheet for this exported clip uses local frame numbers starting at zero.

## Replace the material

Pass one to eight local PNG or JPEG files. The studio cycles them across the eight pages, 3D letters and the panels of land. Choose pictures near 16:9 to minimize the center crop. Check high contrast at thumbnail size before building the full scene.

```sh
.venv/bin/python studio/render.py --scene cascade \
  --pages homepage.png editor.png detail.jpg -o my-loop.mp4
.venv/bin/python studio/render.py --frame 211 --word DROP \
  --pages homepage.png editor.png detail.jpg -o my-type.png
.venv/bin/python studio/render.py --range 202 244 --word DROP \
  --pages homepage.png editor.png detail.jpg --text 'planet=made the lake.' \
  --audio my-sound.wav -o my-dive.mp4
```

`--word` replaces the window sculpture. Use three to seven uppercase ASCII letters, digits or hyphens. The camera looks for the widest open space *inside* a letter. DROP and LOOP are good tests. A word with no usable opening will fail early with an explanation. Inspect the dive before committing to a word.

`--text` changes the short line belonging to one shot ID. Repeat it to change several lines. Run `--help` for the editable IDs. Title geometry and the timing of the prompt are tuned for short copy close to the example's length. Check long or non-Latin text manually and adapt the font, shaping, hold and camera path where needed. A new line only changes its own layer. Edit the screen designs and marks separately for new branding.

```sh
.venv/bin/python studio/render.py --frame 315 --text 'history=made winter.' -o frost.png
.venv/bin/python studio/render.py --frame 359 --text 'inside=dropped in.' -o descent.png
.venv/bin/python studio/render.py --frame 180 --eye close-up.jpg \
  --pages homepage.png detail.jpg --text 'eye=look closer' -o reflection.png
```

The example reads the 23 already composited eye frames from the included film when no `--eye` is supplied. Give it a new centered, tightly cropped still to generate the reflection from your pages. No unprocessed eye footage is included.

## Sound and output

- Render a still with `--frame` and a new PNG path. Use `--range START STOP` or `--scene ID` with a new MP4 path for motion. `--range 0 438` renders the whole film. The studio works at 1920 × 1080 and 24 fps. Each output gets a fresh filename.
- Video includes a silent stereo track by default. Use `--demo-audio` for the matching portion of the demo mix, or `--audio` to start your WAV on the first frame of the exported section. A short WAV is padded with silence. For precise multi-track placement use [cut.py](../scripts/cut.py).
- For a complete edit, copy [remix.json](remix.json), correct paths relative to its new location and substitute your render for the corresponding shot. Use `in_frame` zero for a fresh segment. Replace the sample's audio entry if you want your own mix. The portable editor takes audio only from the `audio` list.
- If the system has no physical GPU but Mesa is installed, try `LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=2` before the command. Render a single frame before a sequence. Separate heavy scenes into different runs on memory-constrained machines.

## Where to make structural edits

| Change | Entry point |
| --- | --- |
| Timing and words | [Ledger](../studio/ledger.json), [shot router](../studio/src/edit.py) |
| The prompt and application pages | [Interfaces](../studio/src/interfaces.py), [browser atlas](../studio/src/panes.py) |
| Browser strip and aperture | [Weave](../studio/src/weave.py), [title dolly](../studio/src/genesis.py) |
| Panels, topography and reflections | [Valley](../studio/src/valley.py), [lake mesh](../studio/src/alpine.py), [type](../studio/src/lettering.py) |
| Star launch, explosion and curtains of light | [Star](../studio/src/light.py), [particles](../studio/src/supernova.py), [sky shader](../studio/src/shaders/sky.frag) |
| Seasonal sweep | [Cursor, weather and sun](../studio/src/chronicle.py) |
| Reservoir survey and camera plunge | [Camera](../studio/src/locator.py), [sonar](../studio/src/shaders/locator_ink.glsl), [kayak](../studio/src/locator_deck.py) |

Changing the duration involves retiming the animation curves and the matching sound cues. The ledger contains cut points. Each renderer owns the movement between them.
