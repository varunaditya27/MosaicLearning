"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { Companion } from "@/components/companion/Companion";
import { gsap, useGSAP } from "./gsap";
import { SAMPLES, SUBJECT_KEYS, type SubjectKey } from "./samples";
import { NotesTile, QuizTile, SlideTile, VideoTile } from "./Tiles";

const PICK_KIND: Record<SubjectKey, string> = { biology: "watch", chemistry: "practice", physics: "present", maths: "read" };
const TABS = [
  { key: "notes", label: "Notes", kind: "read" },
  { key: "quiz", label: "Quiz", kind: "practice" },
  { key: "video", label: "Video", kind: "watch" },
  { key: "slides", label: "Slides", kind: "present" },
] as const;
type TabKey = (typeof TABS)[number]["key"];
const CYCLE_MS = 6500;

/** One large stage shows one of the four outputs at a time. It turns by itself until the visitor touches it. */
export function Hero() {
  const [subject, setSubject] = useState<SubjectKey>("physics");
  const [tab, setTab] = useState<TabKey>("notes");
  const [touched, setTouched] = useState(false);
  const [paused, setPaused] = useState(false);
  const sample = SAMPLES[subject];
  const root = useRef<HTMLElement>(null);

  useEffect(() => {
    if (touched || paused || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const id = setInterval(() => setTab((t) => TABS[(TABS.findIndex((x) => x.key === t) + 1) % TABS.length].key), CYCLE_MS);
    return () => clearInterval(id);
  }, [touched, paused]);

  function choose(key: TabKey) {
    setTouched(true);
    setTab(key);
  }

  function arrows(event: KeyboardEvent<HTMLDivElement>) {
    const step = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (!step) return;
    event.preventDefault();
    const next = TABS[(TABS.findIndex((x) => x.key === tab) + step + TABS.length) % TABS.length].key;
    choose(next);
    document.getElementById(`stage-tab-${next}`)?.focus();
  }

  useGSAP(() => {
    gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", () => {
      gsap.from(".lp-hero__line", { yPercent: 115, duration: 0.95, ease: "power4.out", stagger: 0.14 });
      gsap.from(".lp-hero__fade", { y: 18, autoAlpha: 0, duration: 0.7, ease: "power3.out", stagger: 0.09, delay: 0.35 });
      gsap.from(".lp-stage", { y: 40, autoAlpha: 0, duration: 0.85, ease: "power3.out", delay: 0.3 });
    });
  }, { scope: root });

  return (
    <section ref={root} className="lp-hero" aria-labelledby="hero-title">
      <div className="container lp-hero__grid">
        <div className="lp-hero__copy">
          <h1 id="hero-title" className="lp-display">
            <span className="lp-line"><span className="lp-hero__line">Your lecture,</span></span>
            <span className="lp-line"><span className="lp-hero__line">already made into</span></span>
            <span className="lp-line"><span className="lp-hero__line">a lesson.</span></span>
          </h1>
          <p className="lp-lead lp-hero__fade">Get notes, a quiz, slides and a narrated video, each checked before anyone sees it.</p>
          <div className="lp-hero__cta lp-hero__fade">
            <div className="actions">
              <Link className="btn btn--primary btn--large" href="/studio">Try it now</Link>
              <a className="lp-link" href="#story">See how it works</a>
            </div>
            <Companion mood="hello" className="lp-hero__companion" />
          </div>
        </div>

        <div className="lp-stage" onPointerEnter={() => setPaused(true)} onPointerLeave={() => setPaused(false)} onFocus={() => setPaused(true)} onBlur={() => setPaused(false)}>
          <div className="lp-tabs" role="tablist" aria-label="Kinds of material" onKeyDown={arrows}>
            {TABS.map((t) => (
              <button key={t.key} id={`stage-tab-${t.key}`} type="button" role="tab" aria-selected={tab === t.key} aria-controls="stage-panel"
                tabIndex={tab === t.key ? 0 : -1} className={`lp-tab kind-${t.kind}`} onClick={() => choose(t.key)}>{t.label}</button>
            ))}
          </div>
          <div id="stage-panel" role="tabpanel" aria-labelledby={`stage-tab-${tab}`} className="lp-stage__panel" key={tab}>
            {tab === "notes" && <NotesTile notes={sample.notes} />}
            {tab === "quiz" && <QuizTile key={subject} quiz={sample.quiz} />}
            {tab === "video" && <VideoTile scene={sample.scene} />}
            {tab === "slides" && <SlideTile slide={sample.slide} />}
          </div>
          <fieldset className="lp-picker">
            <legend className="lp-picker__legend">Real output for</legend>
            {SUBJECT_KEYS.map((key) => (
              <label key={key} className={`lp-pick kind-${PICK_KIND[key]}`}>
                <input type="radio" name="subject" value={key} checked={subject === key} onChange={() => { setSubject(key); setTouched(true); }} />
                <span>{SAMPLES[key].label}</span>
              </label>
            ))}
          </fieldset>
        </div>
      </div>
    </section>
  );
}
