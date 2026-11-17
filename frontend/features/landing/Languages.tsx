"use client";

import { useRef, type CSSProperties } from "react";
import { gsap, ScrollTrigger, useGSAP } from "./gsap";
import { LANGUAGES } from "./languages";

const KINDS = ["watch", "practice", "present", "read"] as const;

/** The same short lecture, written by the engine in four Indian languages. The words are the engine's own. */
export function Languages() {
  const root = useRef<HTMLElement>(null);

  useGSAP(() => {
    gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", () => {
      gsap.from(".lp-language", {
        y: 90, autoAlpha: 0, rotate: (i) => (i % 2 ? 4 : -4), scale: 0.92, duration: 0.9, ease: "back.out(1.3)", stagger: 0.18,
        scrollTrigger: { trigger: ".lp-languages__grid", start: "top 78%", once: true },
      });
      ScrollTrigger.refresh();
    });
  }, { scope: root });

  return (
    <section ref={root} className="lp-languages lp-fill" aria-labelledby="languages-title">
      <div className="container">
        <div className="lp-languages__head" data-reveal>
          <h2 id="languages-title" className="lp-title">The same lecture, in your language</h2>
          <p className="lp-lead">Notes, quizzes and slides in Hindi, Kannada, Telugu and Tamil. Videos are in English for now.</p>
        </div>
        <div className="lp-languages__grid">
          {LANGUAGES.map((l, i) => (
            <article key={l.code} className={`lp-language kind-${KINDS[i]}`} lang={l.code} style={{ "--i": i } as CSSProperties}>
              <p className="lp-language__native">{l.native} <span className="lp-language__name" lang="en">{l.english}</span></p>
              <h3>{l.title}</h3>
              <p className="lp-language__heading">{l.heading}</p>
              <p>{l.line}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
