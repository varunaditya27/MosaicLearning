"use client";

import { useRef } from "react";
import { gsap, ScrollTrigger, useGSAP } from "./gsap";

/** A made-up lecture: how sure the computer was at each moment. The product draws the same kind of chart from a real recording. */
const BARS = Array.from({ length: 56 }, (_, i) => ({ height: 26 + Math.round(74 * Math.abs(Math.sin(i * 0.7) * Math.cos(i * 0.31))), low: i >= 26 && i <= 31 }));
const WORDS: { text: string; check?: boolean }[] = "Plants make their food in the chloroplasts. The sunlight is captured by the green pigment called chlorophyll. This is called photosynthesis."
  .split(" ").map((text) => ({ text, check: false }));
const FLAGGED = WORDS.findIndex((w) => w.text === "captured");
for (let i = FLAGGED; i < FLAGGED + 4; i++) WORDS[i].check = true;
const FACTS = [
  "Audio up to 90 minutes, in English or an Indian language.",
  "A chart shows where the computer was less sure, so you know what to read twice.",
  "Fix any word, then press Generate.",
  "Delete the audio and the text whenever you like.",
];
const OUTPUTS = [{ kind: "read", name: "Notes" }, { kind: "practice", name: "Quiz" }, { kind: "watch", name: "Video" }, { kind: "present", name: "Slides" }] as const;

/**
 * The first act: it starts with a recording. With scroll animation the page pins, the playhead sweeps the audio, the words
 * appear as it passes, a doubtful stretch is flagged, and pressing Generate sends out the four kinds of material.
 * Without it (phones, reduced motion) this is the finished picture.
 */
export function Recording() {
  const root = useRef<HTMLElement>(null);

  useGSAP(() => {
    gsap.matchMedia().add("(min-width: 60.01rem) and (prefers-reduced-motion: no-preference)", () => {
      const q = gsap.utils.selector(root);
      const bars = q(".lp-wave__bar");
      const words = q(".lp-words__w");
      const facts = q(".lp-rec__fact");
      const chips = q(".lp-rec__chip");
      const top = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--masthead-h")) * 16 || 64;
      const SWEEP = 4.2;

      gsap.set(bars, { scaleY: 0.06, opacity: 0.22 });
      gsap.set(words, { opacity: 0.16 });
      gsap.set(facts, { opacity: 0.3 });
      gsap.set(q(".lp-rec__playhead"), { xPercent: 0, autoAlpha: 0 });
      gsap.set(q(".lp-rec__flag"), { autoAlpha: 0, y: 12 });
      gsap.set(q(".lp-rec__go"), { autoAlpha: 0, y: 16 });
      gsap.set(chips, { autoAlpha: 0, y: 30, scale: 0.5 });

      const tl = gsap.timeline({
        defaults: { ease: "none" },
        scrollTrigger: { trigger: q(".lp-rec__pin")[0], start: `top top+=${top}`, end: "+=230%", pin: true, scrub: 0.7, anticipatePin: 1 },
      });
      tl.to(bars, { scaleY: 1, duration: 0.9, stagger: { each: 0.012, from: "center" }, ease: "power2.out" }, 0)
        .to(q(".lp-rec__playhead"), { autoAlpha: 1, duration: 0.1 }, 0.9)
        .to(q(".lp-rec__playhead"), { left: "100%", duration: SWEEP }, 1)
        .to(bars, { opacity: 1, duration: 0.1, stagger: { each: SWEEP / bars.length } }, 1)
        .to(words, { opacity: 1, duration: 0.2, stagger: { each: (SWEEP - 0.4) / words.length } }, 1.2)
        .to(facts[0], { opacity: 1, duration: 0.3 }, 0.6)
        .to(facts[1], { opacity: 1, duration: 0.3 }, 1 + SWEEP * (26 / 56))
        .to(q(".lp-rec__flag"), { autoAlpha: 1, y: 0, duration: 0.4, ease: "back.out(1.6)" }, 1 + SWEEP * (26 / 56))
        .to(q(".lp-rec__playhead"), { autoAlpha: 0, duration: 0.2 }, 1 + SWEEP)
        .to(facts[2], { opacity: 1, duration: 0.3 }, 1 + SWEEP + 0.2)
        .to(q(".lp-rec__go"), { autoAlpha: 1, y: 0, duration: 0.4, ease: "power3.out" }, 1 + SWEEP + 0.3)
        .to(q(".lp-rec__go"), { scale: 0.92, duration: 0.15, yoyo: true, repeat: 1 }, ">+0.3")
        .to(chips, { autoAlpha: 1, y: 0, scale: 1, duration: 0.7, stagger: 0.18, ease: "back.out(1.5)" }, ">")
        .to(facts[3], { opacity: 1, duration: 0.3 }, "<+0.6");

      document.fonts.ready.then(() => ScrollTrigger.refresh());
    });
  }, { scope: root });

  return (
    <section ref={root} className="lp-rec" aria-labelledby="rec-title">
      <div className="lp-rec__pin">
        <div className="container lp-rec__grid">
          <div className="lp-rec__copy">
            <h2 id="rec-title" className="lp-title">It starts with a recording</h2>
            <p className="lp-lead">Upload the audio, or paste the text you already have. Nothing is made until you say so.</p>
            <ul className="lp-rec__facts">
              {FACTS.map((f) => <li key={f} className="lp-rec__fact">{f}</li>)}
            </ul>
          </div>
          <figure className="lp-rec__stage">
            <div className="lp-wave" role="img" aria-label="A chart of how sure the computer was across a lecture. Most of it is high, with one low stretch near the middle.">
              {BARS.map((b, i) => <span key={i} className={`lp-wave__bar${b.low ? " is-low" : ""}`} style={{ height: `${b.height}%`, "--d": `${(i % 9) * 0.17}s` } as React.CSSProperties} />)}
              <span className="lp-rec__playhead" aria-hidden="true" />
              <span className="lp-rec__flag" aria-hidden="true">Check this part</span>
            </div>
            <p className="lp-words">
              {WORDS.map((w, i) => <span key={i} className={`lp-words__w${w.check ? " is-check" : ""}`}>{w.text} </span>)}
            </p>
            <div className="lp-rec__send">
              <span className="btn btn--paper lp-rec__go" aria-hidden="true">Generate</span>
              <ul className="lp-rec__chips" aria-label="What gets made">
                {OUTPUTS.map((o) => <li key={o.name} className={`lp-rec__chip kind-${o.kind}`}>{o.name}</li>)}
              </ul>
            </div>
            <figcaption className="lp-rec__note">Example, not a real lecture.</figcaption>
          </figure>
        </div>
      </div>
    </section>
  );
}
