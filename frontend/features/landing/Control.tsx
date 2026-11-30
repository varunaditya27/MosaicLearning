"use client";

import { useRef } from "react";
import { gsap, ScrollTrigger, useGSAP } from "./gsap";

const STEPS = [
  { kind: "read", title: "A draft is made", text: "Notes, quiz, slides and video start as drafts. Students cannot see them." },
  { kind: "practice", title: "A quick check", text: "Each draft is scored for facts, fit and clarity. One that falls short is rewritten." },
  { kind: "watch", title: "You read it", text: "Open each piece from your review list." },
  { kind: "present", title: "Ask for changes", text: "Say what to fix. You get a new version and the old one is kept." },
  { kind: "read", title: "Approve and share", text: "Choose the classes. You can take it down again at any time." },
] as const;

/** The path from draft to class. As it comes into view a line runs along the five steps and each one lights as it is reached. */
export function Control() {
  const root = useRef<HTMLElement>(null);

  useGSAP(() => {
    gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", () => {
      const steps = gsap.utils.selector(root)(".lp-step");
      gsap.set(steps, { autoAlpha: 0, y: 50, scale: 0.94 });
      gsap.set(".lp-track__fill", { scaleX: 0, transformOrigin: "left center" });
      const tl = gsap.timeline({ scrollTrigger: { trigger: ".lp-steps", start: "top 72%", once: true } });
      tl.to(".lp-track__fill", { scaleX: 1, duration: 0.5 * STEPS.length, ease: "none" }, 0);
      steps.forEach((step, i) => tl.to(step, { autoAlpha: 1, y: 0, scale: 1, duration: 0.6, ease: "back.out(1.4)" }, i * 0.5));
      ScrollTrigger.refresh();
    });
  }, { scope: root });

  return (
    <section ref={root} className="lp-control lp-fill" aria-labelledby="control-title">
      <div className="container">
        <div className="lp-section-head" data-reveal>
          <h2 id="control-title" className="lp-title">You decide what students see</h2>
          <p className="lp-lead">Nothing reaches a class until you approve it.</p>
        </div>
        <div className="lp-track" aria-hidden="true"><span className="lp-track__fill" /></div>
        <ol className="lp-steps">
          {STEPS.map((s) => (
            <li key={s.title} className={`lp-step kind-${s.kind}`}>
              <h3>{s.title}</h3>
              <p>{s.text}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
