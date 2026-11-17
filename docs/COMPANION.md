<div align="center">

# The mascot

How the mascot is built into the web app, and how to replace it.

</div>

## What a screen sees

Screens never draw the mascot. They write `<Companion mood="celebrating" />` and nothing else. A mood is a feeling, not a picture: `idle`, `hello`, `curious`, `thinking`, `explaining`, `celebrating`, `encouraging`, `oops`, `unsure`. The list is in `frontend/components/companion/types.ts`.

The mascot is decoration, so it is hidden from screen readers. Anything it reacts to is also said in words on the page. When the person has asked for reduced motion, it is drawn as a still picture for the mood and nothing moves.

## Where it appears

| Place | Mood |
|---|---|
| Landing page, beside the headline | `hello` |
| Student home, beside the heading | `hello`, then `celebrating` after joining a class, `unsure` after a wrong code |
| Student screens with nothing yet (no classes, nothing shared) | `curious` |
| A student's checked quiz | `celebrating` at 70% or more, otherwise `encouraging`. Never a sad mood for a low score |

Teacher screens do not show it. Clicking the mentor makes it hop. A student's "We could not open this material" screen shows her `unsure`.

## The character

The mentor is a young teacher: round glasses, a blue tunic and a lanyard whose badge is the four-tile mark. It is drawn as SVG parts, each a group named by `data-part`, and moved with GSAP. It is always alive: it breathes, sways, blinks (sometimes twice), glances about, and its lock of hair and lanyard swing. A mood adds a gesture: `hello` waves with the arm, forearm and hand, `explaining` gestures with both hands while the mouth moves, `celebrating` jumps and throws confetti.

## Replacing the character

A character is one folder in `frontend/components/companion/characters/`. It exports an object with a `name` and a React component that takes `{ mood, animate }`, draws an `<svg>`, and moves itself however it likes. `mentor/` is the working example (`ari/`, the earlier character, is kept as a second one): `Rig.tsx` is the drawing, `poses.ts` the still pose for each mood, `motion.ts` the GSAP animation, `index.tsx` the entry point.

To switch character, add its folder and change the one line in `frontend/components/companion/active.ts`. No screen changes.

A new character must draw something for every mood. It may use any technique (SVG with GSAP, Lottie, a canvas), as long as it respects `animate: false` by showing a still picture.

The reference picture for the earlier character is `assets/brand/mascot/ari.png`. The mentor has none yet; its stills are rendered by drawing each mood in `poses.ts`.

## In lesson videos

Narrated videos have the mentor standing in a strip on the right of the frame for the whole video. The scene camera is zoomed out about 8% to make the strip, so lesson pictures are drawn that much smaller, and the scene's own camera zoom is switched off while the mentor is there so she can never cover the lesson.

Its mouth follows the narration. The speech model gives the start time of each word, and `presenter/timeline.py` turns those into a mouth shape per word. It is an approximation of lip-sync, not phoneme-accurate, and it works for English only because the narration voice is English only. When a part of the picture is revealed she nods and points toward it.

The silent animation has no presenter. A job that asks for both the animation and the narrated video renders the scenes twice, once with the mentor and once without, so the animation stays plain. Set `PRESENTER_ENABLED=false` in the engine's environment to leave the mentor out of videos.

The video character is a second drawing of the same design, written with Manim shapes in `content-engine/app/render/scenes/presenter/mentor.py`, because the engine cannot run the web drawing. To replace the mascot everywhere, replace both: the web folder under `frontend/components/companion/characters/` and the video module, then change the one import in `presenter/__init__.py`. A video character takes a `Timeline`, exposes `mobject` and `attach(scene)`, and uses the `Moment` the timeline gives it (mouth shape, blink, nod, reach, sway).
