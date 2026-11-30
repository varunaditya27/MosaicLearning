"use client";

import { ProtectedLink } from "@/components/ui/ProtectedLink";
import { useEffect, useRef, useState } from "react";
import { Glyph } from "@/components/brand/Glyph";
import { Companion } from "@/components/companion/Companion";
import type { Mood } from "@/components/companion/types";
import { gsap, useGSAP } from "./gsap";
import { SAMPLES, SUBJECT_KEYS, type SubjectKey } from "./samples";
import { NotesTile, QuizTile, SlideTile } from "./Tiles";

const PICK_KIND: Record<SubjectKey, string> = { biology: "watch", chemistry: "practice", physics: "present", maths: "read" };
/** The same positions as the brand mark: wide yellow and narrow coral on top, narrow mint and wide blue below. */
type Tile = "notes" | "quiz" | "video" | "slides";
/** What Mira feels, and says, about the tile under the pointer. */
const REACT: Record<Tile | "none", { mood: Mood; say: string }> = {
  none: { mood: "hello", say: "" },
  video: { mood: "hello", say: "I stand beside it while it draws." },
  quiz: { mood: "curious", say: "Try one. I will not peek." },
  notes: { mood: "explaining", say: "Short notes, in your lecture's own order." },
  slides: { mood: "encouraging", say: "Slides you can teach from." },
};
const ENTER = [{ x: -380, y: -240, r: -26 }, { x: 380, y: -260, r: 22 }, { x: -340, y: 260, r: 20 }, { x: 380, y: 280, r: -24 }];
/** The tiles that drift behind the hero: where they start (percent of the section), their size and colour. Fixed, so the server and the browser agree. */
const BITS = [
  { x: 3, y: 10, s: 7, k: "read", o: 0.3 }, { x: 40, y: 5, s: 3.5, k: "practice", o: 0.28 }, { x: 92, y: 8, s: 9, k: "watch", o: 0.24 }, { x: 22, y: 78, s: 5, k: "present", o: 0.22 },
  { x: 7, y: 84, s: 3, k: "read", o: 0.3 }, { x: 62, y: 88, s: 6, k: "watch", o: 0.22 }, { x: 33, y: 42, s: 2.5, k: "practice", o: 0.2 }, { x: 52, y: 20, s: 2.2, k: "present", o: 0.26 },
  { x: 14, y: 50, s: 4, k: "watch", o: 0.18 }, { x: 78, y: 62, s: 2.8, k: "read", o: 0.3 }, { x: 47, y: 70, s: 3, k: "present", o: 0.2 }, { x: 88, y: 34, s: 3.4, k: "practice", o: 0.24 },
  { x: 28, y: 18, s: 2.6, k: "watch", o: 0.26 }, { x: 70, y: 12, s: 4.2, k: "read", o: 0.2 }, { x: 96, y: 76, s: 5, k: "present", o: 0.2 }, { x: 58, y: 52, s: 2, k: "read", o: 0.3 },
] as const;
const LINES = ["Your lecture,", "already made into", "a lesson."];

const greeting = () => {
  const h = new Date().getHours();
  return `${h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening"}. I am Mira.`;
};

/**
 * The hero is a small stage you can play with: the tiles fly in and land, lift when hovered and open full size on request, and Mira,
 * who stands on the right edge of the section, watches the pointer and comments on the tile it is over. Without motion it is the finished picture.
 */
export function Hero() {
  const [subject, setSubject] = useState<SubjectKey>("physics");
  const [over, setOver] = useState<Tile | "none">("none");
  const [open, setOpen] = useState<Tile | null>(null);
  const sample = SAMPLES[subject];
  const root = useRef<HTMLElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const backdrop = useRef<HTMLCanvasElement>(null);
  const reduced = useRef(false);

  useEffect(() => {
    reduced.current = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced.current) video.current?.pause();
  }, []);

  /** The padding around the narrow video is a tiny copy of its own picture, painted a few times a second and smoothed by scaling it up. A live blur filter on a second video costs half the frame rate. */
  useEffect(() => {
    const canvas = backdrop.current, film = video.current, ctx = canvas?.getContext("2d");
    if (!canvas || !film || !ctx) return;
    const paint = () => { if (film.readyState >= 2) ctx.drawImage(film, 0, 0, canvas.width, canvas.height); };
    const timer = window.setInterval(paint, 120);
    film.addEventListener("loadeddata", paint);
    return () => { window.clearInterval(timer); film.removeEventListener("loadeddata", paint); };
  }, []);

  useEffect(() => {
    if (!open) return;
    const close = (e: KeyboardEvent) => e.key === "Escape" && setOpen(null);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [open]);

  /** Enlarging a tile moves it to the middle of the board and scales it up; closing puts it back. */
  useEffect(() => {
    const board = root.current?.querySelector<HTMLElement>(".lp-board");
    if (!board) return;
    const dur = reduced.current ? 0 : 0.7;
    board.querySelectorAll<HTMLElement>(".lp-board__item").forEach((item) => {
      const mine = item.dataset.tile === open;
      if (open && mine) {
        const b = board.getBoundingClientRect(), r = item.getBoundingClientRect();
        const w = r.width / (gsap.getProperty(item, "scale") as number), h = r.height / (gsap.getProperty(item, "scale") as number);
        const s = Math.min(1.9, (b.width * 1.02) / w, (b.height * 1.06) / h);
        const dx = b.left + b.width / 2 - (r.left + r.width / 2) + (gsap.getProperty(item, "x") as number);
        const dy = b.top + b.height / 2 - (r.top + r.height / 2) + (gsap.getProperty(item, "y") as number);
        gsap.to(item, { x: dx, y: dy, scale: s, zIndex: 6, duration: dur, ease: "power3.inOut", overwrite: "auto" });
      } else {
        gsap.to(item, { x: 0, y: 0, scale: 1, zIndex: 1, duration: dur, ease: "power3.inOut", autoAlpha: open ? 0.18 : 1, overwrite: "auto" });
      }
    });
  }, [open]);

  useGSAP(() => {
    const mm = gsap.matchMedia();
    const q = gsap.utils.selector(root);

    mm.add("(prefers-reduced-motion: no-preference)", () => {
      const items = q(".lp-board__item");
      const chars = q(".lp-ch");
      gsap.from(chars, { yPercent: 120, rotation: 8, duration: 0.9, ease: "power4.out", stagger: { each: 0.03, ease: "power2.in" } });
      gsap.from(".lp-hero__fade", { y: 18, autoAlpha: 0, duration: 0.7, ease: "power3.out", stagger: 0.09, delay: 0.6 });
      const intro = gsap.timeline();
      items.forEach((el, i) => intro.from(el, { x: ENTER[i].x, y: ENTER[i].y, rotation: ENTER[i].r, scale: 0.25, autoAlpha: 0, duration: 1.15, ease: "back.out(1.2)" }, 0.3 + i * 0.13));
      intro.from(".lp-board__open", { scale: 0, autoAlpha: 0, duration: 0.5, ease: "back.out(2)", stagger: 0.08 }, 1.5)
        .from(".lp-source", { x: -30, autoAlpha: 0, duration: 0.6, ease: "power3.out" }, 0.25)
        .from(".lp-hero__mira", { y: 110, autoAlpha: 0, duration: 0.9, ease: "back.out(1.6)" }, 1.3);
    });

    // The background is alive: each tile drifts on its own slow loop, one pops now and then, and they are nudged aside by the pointer.
    mm.add("(prefers-reduced-motion: no-preference)", () => {
      const wraps = q(".lp-hero__bit-wrap") as HTMLElement[];
      const bits = q(".lp-hero__bit") as HTMLElement[];
      const drift = gsap.timeline();
      bits.forEach((bit, i) => {
        drift.to(bit, {
          x: () => gsap.utils.random(-140, 140), y: () => gsap.utils.random(-110, 110), rotation: () => gsap.utils.random(-60, 60),
          duration: gsap.utils.random(7, 13), ease: "sine.inOut", repeat: -1, yoyo: true, repeatRefresh: true,
        }, 0);
        drift.to(bit, { scale: gsap.utils.random(0.8, 1.25), duration: gsap.utils.random(3, 6), ease: "sine.inOut", repeat: -1, yoyo: true }, 0);
        if (i % 4 === 0) drift.to(bit, { rotation: "+=360", duration: gsap.utils.random(30, 50), ease: "none", repeat: -1 }, 0);
      });
      const watch = new IntersectionObserver(([e]) => drift.paused(!e.isIntersecting));
      watch.observe(root.current!);
      const pop = gsap.delayedCall(2.4, function again() {
        if (!drift.paused()) { const bit = gsap.utils.random(bits); gsap.fromTo(bit, { scale: 1 }, { scale: 1.6, duration: 0.5, yoyo: true, repeat: 1, ease: "elastic.out(1,0.4)", overwrite: false }); }
        pop.restart(true);
      });
      const push = wraps.map((w) => ({ x: gsap.quickTo(w, "x", { duration: 0.9, ease: "power3" }), y: gsap.quickTo(w, "y", { duration: 0.9, ease: "power3" }) }));
      let centres: { x: number; y: number }[] = [], measured = 0;
      const move = (e: PointerEvent) => {
        if (performance.now() - measured > 800) { centres = wraps.map((w) => { const b = w.getBoundingClientRect(); return { x: b.left + b.width / 2 - (gsap.getProperty(w, "x") as number), y: b.top + b.height / 2 - (gsap.getProperty(w, "y") as number) }; }); measured = performance.now(); }
        wraps.forEach((_, i) => {
          const dx = centres[i].x - e.clientX, dy = centres[i].y - e.clientY, d = Math.hypot(dx, dy), k = Math.max(0, 1 - d / 180);
          push[i].x(k ? (dx / d) * k * 70 : 0); push[i].y(k ? (dy / d) * k * 70 : 0);
        });
      };
      if (window.matchMedia("(pointer: fine)").matches) window.addEventListener("pointermove", move, { passive: true });
      return () => { watch.disconnect(); pop.kill(); drift.kill(); window.removeEventListener("pointermove", move); };
    });

    // The headline is playful: its letters spring up and tilt as the pointer passes, like keys being pressed.
    mm.add("(prefers-reduced-motion: no-preference) and (pointer: fine) and (min-width: 60.01rem)", () => {
      const chars = q(".lp-ch") as HTMLElement[];
      const copy = root.current!.querySelector<HTMLElement>(".lp-display")!;
      const lift = chars.map((c) => ({ y: gsap.quickTo(c, "y", { duration: 0.35, ease: "power3" }), r: gsap.quickTo(c, "rotation", { duration: 0.45, ease: "power3" }), k: 0 }));
      let centres: { x: number; y: number }[] = [], measured = 0;
      const measure = () => {
        centres = chars.map((c) => { const b = c.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 - (gsap.getProperty(c, "y") as number) }; });
        measured = performance.now();
      };
      const move = (e: PointerEvent) => {
        if (performance.now() - measured > 600) measure(); // one batch of measurements per burst, not one per letter per move
        chars.forEach((_, i) => {
          const k = Math.max(0, 1 - Math.hypot(e.clientX - centres[i].x, e.clientY - centres[i].y) / 150);
          if (Math.abs(k - lift[i].k) < 0.02) return;
          lift[i].k = k; lift[i].y(-k * 16); lift[i].r(k * (i % 2 ? 6 : -6));
        });
      };
      const leave = () => lift.forEach((l) => { l.k = 0; l.y(0); l.r(0); });
      copy.addEventListener("pointermove", move);
      copy.addEventListener("pointerleave", leave);
      return () => { copy.removeEventListener("pointermove", move); copy.removeEventListener("pointerleave", leave); };
    });
  }, { scope: root });

  const toggle = (t: Tile) => setOpen((cur) => (cur === t ? null : t));
  const label: Record<Tile, string> = { video: "the video", quiz: "the quiz", notes: "the notes", slides: "the slides" };
  const expand = (t: Tile) => (
    <button type="button" className="lp-board__open" aria-pressed={open === t} aria-label={open === t ? `Close ${label[t]}` : `Enlarge ${label[t]}`} onClick={() => toggle(t)}>
      <span aria-hidden="true">{open === t ? "×" : "+"}</span>
    </button>
  );
  const tileProps = (t: Tile) => ({ "data-tile": t, "data-open": open === t, onPointerEnter: () => setOver(t), onFocus: () => setOver(t) });
  const say = open ? REACT[open].say : over !== "none" ? REACT[over].say : greeting();
  const mood = open ? REACT[open].mood : REACT[over].mood;

  return (
    <section ref={root} className="lp-hero" aria-labelledby="hero-title" onPointerLeave={() => setOver("none")}>
      <div className="lp-hero__bg" aria-hidden="true">
        <i className="lp-hero__glow lp-hero__glow--a" /><i className="lp-hero__glow lp-hero__glow--b" /><i className="lp-hero__glow lp-hero__glow--c" />
        {BITS.map((b, i) => (
          <span key={i} className="lp-hero__bit-wrap" style={{ left: `${b.x}%`, top: `${b.y}%`, width: `${b.s}rem`, height: `${b.s}rem` }}>
            <i className={`lp-hero__bit kind-${b.k}`} style={{ opacity: b.o }} />
          </span>
        ))}
      </div>
      <div className="container lp-hero__grid">
        <div className="lp-hero__copy">
          <h1 id="hero-title" className="lp-display" aria-label="Your lecture, already made into a lesson.">
            {LINES.map((line) => (
              <span key={line} className="lp-line" aria-hidden="true">
                <span className="lp-hero__line">{line.split(" ").map((word, w) => (
                  <span key={w} className="lp-word">{word.split("").map((ch, i) => <span key={i} className="lp-ch">{ch}</span>)}</span>
                ))}</span>
              </span>
            ))}
          </h1>
          <p className="lp-lead lp-hero__fade">Get notes, a quiz, slides and a narrated video, each checked before anyone sees it.</p>
          <div className="actions lp-hero__fade">
            <ProtectedLink className="btn btn--primary btn--large" href="/studio">Try it now</ProtectedLink>
            <a className="lp-link" href="#story">See how it works</a>
          </div>
        </div>

        <div className="lp-hero__stage">
          <div className="lp-source">
            <span className="lp-source__chip"><span className="lp-wavelet" aria-hidden="true"><i /><i /><i /><i /><i /></span>Your lecture</span>
            <Glyph name="arrow" className="lp-source__arrow" />
          </div>
          <div className="lp-board" onClick={(e) => { if (open && e.target === e.currentTarget) setOpen(null); }}>
            <div className="lp-board__item lp-board__item--notes" {...tileProps("notes")}>
              <div className="lp-board__tilt"><NotesTile notes={sample.notes} limit={open === "notes" ? undefined : 2} /></div>
              {expand("notes")}
            </div>
            <div className="lp-board__item lp-board__item--quiz" {...tileProps("quiz")}>
              <div className="lp-board__tilt"><QuizTile key={subject} quiz={sample.quiz} /></div>
              {expand("quiz")}
            </div>
            <div className="lp-board__item lp-board__item--video" {...tileProps("video")}>
              <div className="lp-board__tilt">
                <article className="tile kind-watch" aria-label="Video">
                  <h3 className="tile__label">Video</h3>
                  <div className="tile__body tile__scene lp-board__video">
                    <canvas ref={backdrop} className="lp-board__backdrop" width={24} height={32} aria-hidden="true" />
                    <video ref={video} className="lp-board__film" muted loop playsInline autoPlay preload="metadata" poster="/landing/reel-poster.jpg" aria-label="A narrated lesson being drawn one part at a time">
                      <source src="/landing/reel.mp4" type="video/mp4" />
                    </video>
                  </div>
                </article>
              </div>
              {expand("video")}
            </div>
            <div className="lp-board__item lp-board__item--slides" {...tileProps("slides")}>
              <div className="lp-board__tilt"><SlideTile slide={sample.slide} compact /></div>
              {expand("slides")}
            </div>
          </div>
          <div className="lp-hero__foot">
            <fieldset className="lp-picker">
              <legend className="lp-picker__legend">Subject</legend>
              {SUBJECT_KEYS.map((key) => (
                <label key={key} className={`lp-pick kind-${PICK_KIND[key]}`}>
                  <input type="radio" name="subject" value={key} checked={subject === key} onChange={() => setSubject(key)} />
                  <span>{SAMPLES[key].label}</span>
                </label>
              ))}
            </fieldset>
          </div>
        </div>
        <div className="lp-hero__mira">
          <p className="lp-hero__say" role="status" key={say} suppressHydrationWarning>{say}</p>
          <Companion mood={mood} follow className="lp-hero__companion" />
        </div>
      </div>
          </section>
  );
}
