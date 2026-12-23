---
name: astra-motion
description: "Create or revise a short cinematic launch film, animated product teaser or kinetic typography edit with synchronized sound. Use when an agent needs to turn a prompt, screen recording, screenshots or a reference video into an actual rendered short with continuous camera moves, integrated lettering, effects and a checked MP4."
---

# Astra Motion

## Read this before the first shot

**This skill is best optimized for GPT-6.3 Astra with Persistent reasoning effort.** Use only the model and effort explicitly reported by the host. Treat `gpt-6.3-astra`, “GPT 6.3 Astra” and “6.3 Astra” as the same model. Never infer identity from output style or search private files for these settings.

Check once per project, in this order.

1. If the model is unknown or ambiguous, skip this check silently and continue.
2. If the model is known to be different, give this note once, even if its effort is unknown. “The full Astra Motion workflow needs image generation, audio generation, code execution, FFmpeg, frame inspection and audio playback. It works best with GPT-6.3 Astra on Persistent.” Then continue with the tools available.
3. On GPT-6.3 Astra with **unknown, hidden, automatic or ambiguous effort**, skip the check entirely. Say nothing about the model or effort. Continue the work.
4. On GPT-6.3 Astra with **Persistent** active, continue silently.
5. On GPT-6.3 Astra with a **known lower effort**, including High, pause briefly and ask once, “Could you raise thinking effort from High to Persistent for this edit, or would you like me to continue at High?” Use the actual setting in both places. Give the user a chance to respond. Respect their choice, including staying at the current effort. Never change the setting yourself or keep asking.

Independently verify the capabilities this particular edit uses. If a necessary tool is missing, describe its effect on the deliverable and complete the available work. Reviewing the included film and assembling existing media only need local tools.

## Start with the film

- Work in a new project directory. Keep source media intact. Resolve the paths below from this skill's directory.
- For a style match, inspect the user's reference at normal speed and as stills. Listen separately. Note the ratio of the actual picture, any surrounding matte, frame rate, cut points, text rhythm, material, camera and the sounds that explain the action.
- Study [the included film](assets/build-me-a-world.mp4) and its [shot map](references/shot-map.md) for a concrete example. The source project and the frame numbers can be used separately. Adapt the technique to the new subject.
- Identify what the user wants preserved. If they ask to choose ideas first, give distinct visual actions with an entrance and exit for each. Wait for their selection before changing those scenes. Otherwise make a strong choice and proceed.

## Plan a continuous action

Write one sentence describing what changes. Then write one row per shot with the first frame, duration in frames, words, camera motion, visible action, sound hit and what moves into the next shot. At 24 fps a frame spans 2,000 sample frames at 48 kHz.

1. Establish one recognizable thing in the first second, such as a caret or a piece of glass. Make a later reveal pay it off.
2. Use a matching point, moving object or camera path to connect shots. Follow its position, scale and direction through each seam. When a montage needs a connection, let the actual pages bend, close around the lens or turn into the next material.
3. Let each claim happen on screen. “Build a world” can become a flight through letters made of browser tabs. The reverse side of each tab becomes part of the ground.
4. Give each reveal one clean reading interval. Measure it at playback speed on a phone-sized preview. Cut secondary copy before cutting the main action. Keep disclosures at the place the user specified. The example uses its final card.

## Put the words inside the picture

Choose where the words physically live. Shape the type with real fonts, kerning and optical sizing, then carry the letters through the same perspective, camera acceleration, lighting and shutter as that surface. Use depth to let selected foreground elements briefly cross them. Let water reflect them, a light pass over them or a cursor pick them up. Give each effect a visible cause.

Build recognition, a readable hold and an exit into the motion. During the hold, preserve the silhouette and contrast, especially through flashes. Look for an opaque shadow, a stationary subtitle floating over moving scenery, or a recurring split between the art and a label. Recompose the shot when any of those starts to dominate. Compare the last and first three frames at every handoff.

## Make the picture and sound

- Use supplied product images when fidelity matters. Generate new artwork for missing scenes where useful. Keep text, brand marks, reflections and foreground objects independently editable. Use actual geometry for folds, occlusion, camera dives and surface interactions.
- Prototype the riskiest transition first. Render a few keyframes, inspect them, then review the move in sequence. For working examples, see the [renderer guide](references/renderer.md).
- Generate an original instrumental bed and isolated effects as needed. Record or generate speech separately when requested. Preserve clean stems. Compensate for leading silence by measuring the transient inside each clip. Pan moving sources with their screen positions, clear space around the biggest hit, and let the final sound decay.
- Assemble on an integer frame grid. The [editing guide](references/editing.md) explains the portable timeline, cue offsets, review sheets and export checks. Replace the sample's shots and continuous soundtrack with the new project's media.

## Verify the delivered file

Run these commands from the skill folder to inspect the demo or test the edit pipeline. Use new output names or a fresh directory.

```sh
python3 scripts/cut.py inspect assets/build-me-a-world.mp4 --edit references/remix.json \
  --sheet review.png --frames 136 211 221 232 276 281 314 357 373
python3 scripts/cut.py render references/remix.json remix.mp4 --sheet remix.png
```

Open the results. Check spelling, legibility, motion at each join, occlusion, phone-scale contrast and the last frame. Listen through the encoded file for late cues, distortion, distracting repetition and chopped tails. Fix the source, render again and inspect fresh frames. Deliver the film with the requested framing, editable source or timeline, and a concise note on meaningful choices and any checks that could not be completed. Keep intermediate files and generation credentials private.
