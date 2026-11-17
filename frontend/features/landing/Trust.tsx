"use client";

import { useRef } from "react";
import { gsap, ScrollTrigger, useGSAP } from "./gsap";

/** A real check of real notes: the engine's own scores and its one note. */
const SCORES = [
  ["Fits the grade and subject", 1],
  ["Facts are correct", 1],
  ["Covers the lesson", 0.9],
  ["Right for the age", 1],
  ["Easy to follow", 1],
  ["Writing quality", 1],
] as const;

export function Trust() {
  const root = useRef<HTMLElement>(null);

  useGSAP(() => {
    gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", () => {
      gsap.from(".lp-score__bar", {
        scaleX: 0, transformOrigin: "left center", duration: 0.9, ease: "power3.out", stagger: 0.12,
        scrollTrigger: { trigger: ".lp-check", start: "top 80%", once: true },
      });
      gsap.from(".lp-check__note", {
        y: 14, autoAlpha: 0, duration: 0.6, ease: "power3.out", scrollTrigger: { trigger: ".lp-check", start: "top 70%", once: true }, delay: 0.5,
      });
      ScrollTrigger.refresh();
    });
  }, { scope: root });

  return (
    <section ref={root} className="lp-trust lp-fill" aria-labelledby="trust-title">
      <div className="container lp-trust__grid">
        <div className="lp-trust__copy" data-reveal>
          <h2 id="trust-title" className="lp-title">Checked before you see it</h2>
          <p className="lp-lead">A second look scores every draft. If one falls short, it is rewritten. If it still falls short, you see a warning.</p>
          <p className="lp-hand">Every page says so: made by AI, not yet checked by a teacher.</p>
        </div>
        <div className="lp-check" data-reveal>
          <p className="lp-check__verdict">Passed our quick check.</p>
          <table className="lp-scores">
            <caption className="visually-hidden">The quick check on a set of notes about the heart</caption>
            <thead><tr><th scope="col">What we checked</th><th scope="col" className="num">Score</th></tr></thead>
            <tbody>
              {SCORES.map(([name, score]) => (
                <tr key={name}>
                  <th scope="row">{name}</th>
                  <td>
                    <span className="lp-score"><span className="lp-score__bar" style={{ width: `${score * 100}%` }} /></span>
                    <span className="num">{score.toFixed(2)}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="lp-check__note"><strong>Covers the lesson.</strong> The homework assignment mentioned in the transcript (measuring pulse before and after climbing stairs) is omitted from the material.</p>
        </div>
      </div>
    </section>
  );
}
