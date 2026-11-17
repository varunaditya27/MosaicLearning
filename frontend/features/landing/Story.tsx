"use client";

import { useRef } from "react";
import { gsap, ScrollTrigger, useGSAP } from "./gsap";
import { STORY } from "./samples";
import { NotesTile, QuizTile, SlideTile, VideoTile } from "./Tiles";

const BEATS = [
  { kind: "read", name: "Notes", line: "Short notes, in the lecture's own order." },
  { kind: "practice", name: "Quiz", line: "A question that checks the idea, with the reason." },
  { kind: "watch", name: "Video", line: "A drawing that builds up as the narrator speaks." },
  { kind: "present", name: "Slides", line: "A slide to teach from, with a plain-words line." },
] as const;

/**
 * One lecture becomes four kinds of material. With scroll animation, the page pins and each sentence lights up and
 * sends its tile into place; without it (phones, reduced motion) this is a finished, readable layout.
 */
export function Story() {
  const root = useRef<HTMLElement>(null);

  useGSAP(() => {
    gsap.matchMedia().add("(min-width: 60.01rem) and (prefers-reduced-motion: no-preference)", () => {
      const q = gsap.utils.selector(root);
      const sentences = q(".lp-s");
      const tiles = q(".lp-story__tiles > .tile");
      const beats = q(".lp-beat");
      const top = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--masthead-h")) * 16 || 64;

      gsap.set(sentences, { "--hl": 0 });
      gsap.set(tiles, { autoAlpha: 0 });
      gsap.set(beats, { opacity: 0.3 });
      gsap.set(q(".lp-story__done"), { autoAlpha: 0 });

      const tl = gsap.timeline({
        defaults: { ease: "none" },
        scrollTrigger: { trigger: q(".lp-story__pin")[0], start: `top top+=${top}`, end: "+=200%", pin: true, scrub: 0.7, anticipatePin: 1 },
      });
      sentences.forEach((sentence, i) => {
        tl.addLabel(`beat${i}`)
          .to(sentence, { "--hl": 1, duration: 0.6 })
          .to(beats[i], { opacity: 1, duration: 0.4 }, `beat${i}`)
          .fromTo(tiles[i], { autoAlpha: 0, x: -150, y: 34, scale: 0.6, rotate: i % 2 ? 6 : -6 },
            { autoAlpha: 1, x: 0, y: 0, scale: 1, rotate: 0, duration: 1, ease: "back.out(1.2)" }, `beat${i}+=0.35`);
      });
      tl.to(q(".lp-paper"), { opacity: 0.4, duration: 0.6 }, ">+0.2")
        .to(q(".lp-story__done"), { autoAlpha: 1, y: 0, duration: 0.5 }, "<");

      document.fonts.ready.then(() => ScrollTrigger.refresh());
    });
  }, { scope: root });

  return (
    <section id="story" ref={root} className="lp-story" aria-labelledby="story-title">
      <div className="lp-story__pin">
        <div className="container lp-story__grid">
          <div className="lp-story__copy">
            <h2 id="story-title" className="lp-title">Press Generate, and it sorts itself into four</h2>
            <div className="lp-paper">
              <p className="lp-paper__who">Class 8, Science</p>
              <p>
                {STORY.sentences.map((sentence, i) => (
                  <span key={sentence}><mark className={`lp-s kind-${BEATS[i].kind}`}>{sentence}</mark>{" "}</span>
                ))}
              </p>
            </div>
            <ol className="lp-beats">
              {BEATS.map((b) => (
                <li key={b.name} className={`lp-beat kind-${b.kind}`}>
                  <span className="lp-beat__chip" aria-hidden="true" />
                  <span><strong>{b.name}.</strong> {b.line}</span>
                </li>
              ))}
            </ol>
            <p className="lp-story__done lp-hand">That is the mosaic: four tiles from four sentences.</p>
          </div>
          <div className="lp-story__tiles">
            <NotesTile notes={{ ...STORY.notes, points: STORY.notes.points.slice(0, 3) }} />
            <QuizTile quiz={STORY.quiz} />
            <VideoTile scene={STORY.scene} />
            <SlideTile slide={STORY.slide} />
          </div>
        </div>
      </div>
    </section>
  );
}
