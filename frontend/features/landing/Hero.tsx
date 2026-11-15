"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { Companion } from "@/components/companion/Companion";
import { gsap, useGSAP } from "./gsap";
import { SAMPLES, SUBJECT_KEYS, type SubjectKey } from "./samples";
import { NotesTile, QuizTile, SlideTile, VideoTile } from "./Tiles";

const PICK_KIND: Record<SubjectKey, string> = { biology: "watch", chemistry: "practice", physics: "present", maths: "read" };

export function Hero() {
  const [subject, setSubject] = useState<SubjectKey>("biology");
  const sample = SAMPLES[subject];
  const root = useRef<HTMLElement>(null);
  const first = useRef(true);

  useGSAP(() => {
    gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", () => {
      gsap.from(".lp-hero__line", { yPercent: 115, duration: 0.95, ease: "power4.out", stagger: 0.14 });
      gsap.from(".lp-hero__fade", { y: 18, autoAlpha: 0, duration: 0.7, ease: "power3.out", stagger: 0.09, delay: 0.35 });
      gsap.from(".lp-tiles > .tile", {
        y: 46, autoAlpha: 0, scale: 0.92, rotate: (i) => [-3, 2.5, -2, 3][i], duration: 0.85, ease: "back.out(1.3)", stagger: 0.11, delay: 0.3,
      });
    });
  }, { scope: root });

  useGSAP(() => {
    if (first.current) { first.current = false; return; }
    gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", () => {
      gsap.fromTo(".lp-tiles .tile__body", { autoAlpha: 0, y: 16 }, { autoAlpha: 1, y: 0, duration: 0.45, ease: "power3.out", stagger: 0.07 });
    });
  }, { scope: root, dependencies: [subject] });

  return (
    <section ref={root} className="lp-hero" aria-labelledby="hero-title">
      <div className="container lp-hero__stack">
        <Companion mood="hello" className="lp-hero__companion" />
        <h1 id="hero-title" className="lp-display">
          <span className="lp-line"><span className="lp-hero__line">One lecture.</span></span>
          <span className="lp-line"><span className="lp-hero__line">Four ways to learn.</span></span>
        </h1>
        <div className="lp-hero__grid">
          <div className="lp-hero__copy">
            <p className="lp-lead lp-hero__fade">Notes, a quiz, slides and a narrated video from one lecture, checked before you see them.</p>
            <fieldset className="lp-picker lp-hero__fade">
              <legend className="lp-picker__legend">Pick a subject. Everything below is real output.</legend>
              {SUBJECT_KEYS.map((key) => (
                <label key={key} className={`lp-pick kind-${PICK_KIND[key]}`}>
                  <input type="radio" name="subject" value={key} checked={subject === key} onChange={() => setSubject(key)} />
                  <span>{SAMPLES[key].label}</span>
                </label>
              ))}
            </fieldset>
            <div className="actions lp-hero__fade">
              <Link className="btn btn--primary btn--large" href="/studio">Try it now</Link>
              <a className="btn btn--secondary btn--large" href="#story">See how it works</a>
            </div>
          </div>
          <div className="lp-tiles">
            <NotesTile notes={sample.notes} compact />
            <QuizTile key={subject} quiz={sample.quiz} />
            <VideoTile scene={sample.scene} compact />
            <SlideTile slide={sample.slide} compact />
          </div>
        </div>
      </div>
    </section>
  );
}
