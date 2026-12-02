<div align="center">

# The mascot

How the mascot is built into the web app, and how to replace it.

</div>

## What a screen sees

Screens never draw the mascot. They write `<Companion mood="celebrating" />` and nothing else. A mood is a feeling, not a picture: `idle`, `hello`, `curious`, `thinking`, `explaining`, `celebrating`, `encouraging`, `oops`, `unsure`. The list is in `frontend/components/companion/types.ts`.

The mascot is decoration, so it is hidden from screen readers. Anything it reacts to is also said in words on the page. When the person has asked for reduced motion, it is drawn as a still picture for the mood and nothing moves.

## Where it appears

Mira is for students and visitors. She is never shown to a signed-in teacher: `Companion` hides itself for a teacher, and `EmptyState` falls back to its drawn scene, so no screen has to check. Before anyone is signed in (the landing page, a 404) she shows.

| Place | Mood |
|---|---|
| Landing page, beside the headline | `hello` |
| Sign-in and sign-up, on the Student tab only | `hello`, `thinking` while the form is sent, `oops` after a failure |
| Student home, beside the heading | `hello`, then `celebrating` after joining a class, `unsure` after a wrong code |
| Student screens with nothing yet (no classes, nothing shared) | `curious` |
| Any student page while it loads | `thinking`, beside the grey placeholder (`Loading`) |
| A student page that failed to load (classes, a class, a material) | `oops` |
| A material, beside its title | `explaining` for notes, explanation, slides and answers, `encouraging` for a quiz |
| A student's checked quiz | `celebrating` at 70% or more, otherwise `encouraging`. Never a sad mood for a low score |
| A page that does not exist, and the shared error page | `unsure` and `oops` |

Clicking Mira makes her hop.

## The character

Mira is a young teacher: round glasses, a blue tunic and a lanyard whose badge is the four-tile mark. It is drawn as SVG parts, each a group named by `data-part`, and moved with GSAP. It is always alive: it breathes, sways, blinks (sometimes twice), glances about, and its lock of hair and lanyard swing. A mood adds a gesture: `hello` waves with the arm, forearm and hand, `explaining` gestures with both hands while the mouth moves, `celebrating` jumps and throws confetti.

## Replacing the character

A character is one folder in `frontend/components/companion/characters/`. It exports an object with a `name` and a React component that takes `{ mood, animate }`, draws an `<svg>`, and moves itself however it likes. `mira/` is the working example: `Rig.tsx` is the drawing, `poses.ts` the still pose for each mood, `motion.ts` the GSAP animation, `index.tsx` the entry point.

To switch character, add its folder and change the one line in `frontend/components/companion/active.ts`. No screen changes.

A new character must draw something for every mood. It may use any technique (SVG with GSAP, Lottie, a canvas), as long as it respects `animate: false` by showing a still picture.

## In lesson videos

Narrated videos have Mira standing in a strip on the right of the frame for the whole video. The scene camera is zoomed out about 8% to make the strip, so lesson pictures are drawn that much smaller, and the scene's own camera zoom is switched off while Mira is there so she can never cover the lesson.

Its mouth follows the narration. The English voice (Kokoro) gives the start time of each word, and `presenter/timeline.py` turns those into a mouth shape per word. The Hindi, Kannada, Telugu and Tamil voice gives no word times, so her mouth moves on word times estimated from the length of the audio. Either way it is an approximation of lip-sync, not phoneme-accurate. When a part of the picture is revealed she nods and points toward it.

The silent animation has no presenter. A job that asks for both the animation and the narrated video renders the scenes twice, once with Mira and once without, so the animation stays plain. Set `PRESENTER_ENABLED=false` in the engine's environment to leave Mira out of videos.

The video character is a second drawing of the same design, written with Manim shapes in `content-engine/app/render/scenes/presenter/mira.py`, because the engine cannot run the web drawing. To replace the mascot everywhere, replace both: the web folder under `frontend/components/companion/characters/` and the video module, then change the one import in `presenter/__init__.py`. A video character takes a `Timeline`, exposes `mobject` and `attach(scene)`, and uses the `Moment` the timeline gives it (mouth shape, blink, nod, reach, sway).
