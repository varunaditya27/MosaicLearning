import { useEffect, useRef, type RefObject } from "react";
import type { Mood } from "../../types";
import { MOUTH, POSES, type MouthName } from "./poses";

type Gsap = typeof import("gsap").gsap;
type Timeline = ReturnType<Gsap["timeline"]>;

const part = (name: string) => `[data-part="${name}"]`;
const PIVOTED = ["figure", "body", "turn", "head-sway", "head", "lock", "lanyard", "brow-l", "brow-r", "arm-l", "fore-l", "hand-l", "arm-r", "fore-r", "hand-r", "eye"];
const CONFETTI = ["read", "practice", "present", "watch"];
const SVG_NS = "http://www.w3.org/2000/svg";

/** GSAP is loaded the first time a mascot appears, not with the page. MorphSVG is what lets one mouth blend into another. */
const load = () =>
  Promise.all([import("gsap"), import("gsap/MorphSVGPlugin")]).then(([{ gsap }, { MorphSVGPlugin }]) => {
    gsap.registerPlugin(MorphSVGPlugin);
    return gsap;
  });

function createMotion(gsap: Gsap, svg: SVGSVGElement, follow: boolean) {
  let moodTimeline: Timeline | null = null;
  let current: Mood = "idle";
  let stopFollowing = () => {};
  const clearConfetti = () => svg.querySelectorAll(".companion-confetti").forEach((el) => el.remove());

  const ctx = gsap.context(() => {
    // Every moving part turns about its own joint, which is the origin of its group.
    gsap.set(PIVOTED.map(part).join(), { svgOrigin: "0 0" });

    // The calm layer that never stops: breathing, a small sway, the lanyard swinging, the lock bobbing, blinking, glancing about.
    gsap.to(part("body"), { scaleY: 1.025, duration: 1.4, yoyo: true, repeat: -1, ease: "sine.inOut" });
    gsap.to(part("head-sway"), { rotation: 1.8, duration: 1.9, yoyo: true, repeat: -1, ease: "sine.inOut" });
    gsap.to(part("lanyard"), { rotation: 3, duration: 1.5, yoyo: true, repeat: -1, ease: "sine.inOut" });
    gsap.to(part("lock"), { rotation: 5, duration: 1.1, yoyo: true, repeat: -1, ease: "sine.inOut" });
    const blink = () => {
      const twice = Math.random() < 0.25;
      gsap.to(part("eye"), { scaleY: 0.08, duration: 0.07, yoyo: true, repeat: twice ? 3 : 1, ease: "none" });
      gsap.delayedCall(2.4 + Math.random() * 3.4, blink);
    };
    gsap.delayedCall(1.6, blink);
    // Now and then the eyes wander and come back, so Mira never stares.
    const glance = () => {
      if (current === "idle" && !follow) {
        const x = (Math.random() - 0.5) * 7, y = (Math.random() - 0.6) * 4;
        gsap.timeline().to(part("pupil"), { x, y, duration: 0.2, ease: "power3.out" }).to(part("pupil"), { x: 0, y: 0, duration: 0.3, ease: "power2.inOut" }, "+=0.9");
      }
      gsap.delayedCall(3 + Math.random() * 4, glance);
    };
    gsap.delayedCall(3.2, glance);

    // The eyes and then the head follow the pointer, which makes her feel like she is watching the page with you.
    if (follow) {
      const eyesX = gsap.quickTo(part("gaze"), "x", { duration: 0.35, ease: "power3" });
      const eyesY = gsap.quickTo(part("gaze"), "y", { duration: 0.35, ease: "power3" });
      const turn = gsap.quickTo(part("turn"), "rotation", { duration: 0.8, ease: "power3" });
      const clamp = (v: number) => Math.max(-1, Math.min(1, v));
      const look = (e: PointerEvent) => {
        const box = svg.getBoundingClientRect();
        const dx = clamp((e.clientX - (box.left + box.width / 2)) / (window.innerWidth * 0.3));
        const dy = clamp((e.clientY - (box.top + box.height * 0.35)) / (window.innerHeight * 0.3));
        eyesX(dx * 4.4); eyesY(dy * 3); turn(dx * 4);
      };
      window.addEventListener("pointermove", look, { passive: true });
      stopFollowing = () => window.removeEventListener("pointermove", look);
    }
  }, svg);

  /** One mood: settle into its pose, then play its one-off gesture. A new mood replaces the old one in mid-motion. */
  function go(mood: Mood, entering = false) {
    ctx.add(() => {
      moodTimeline?.kill();
      clearConfetti();
      current = mood;
      const pose = POSES[mood];
      const tl = gsap.timeline();
      moodTimeline = tl;
      const to = (name: string, vars: gsap.TweenVars, at = 0) => tl.to(part(name), vars, at);
      const mouth = (name: MouthName, at: number, duration = 0.12) => to("mouth-shape", { morphSVG: { shape: MOUTH[name] }, duration, ease: "none" }, at);
      const nod = (at: number, by = 4) => { to("head", { y: by, duration: 0.1, ease: "power2.out" }, at); to("head", { y: 0, duration: 0.25 }, at + 0.1); };

      to("arm-l", { rotation: pose.armL, duration: 0.6, ease: "back.out(1.6)" });
      to("fore-l", { rotation: pose.elbowL, duration: 0.6, ease: "back.out(1.6)" }, 0.03);
      to("arm-r", { rotation: pose.armR, duration: 0.6, ease: "back.out(1.6)" });
      to("fore-r", { rotation: pose.elbowR, duration: 0.6, ease: "back.out(1.6)" }, 0.03);
      to("hand-l", { rotation: pose.handL, duration: 0.5, ease: "back.out(1.8)" }, 0.06);
      to("hand-r", { rotation: pose.handR, duration: 0.5, ease: "back.out(1.8)" }, 0.06);
      to("head", { rotation: pose.tilt, duration: 0.5, ease: "power2.out" });
      to("brow-l", { rotation: -pose.browL, duration: 0.3 });
      to("brow-r", { rotation: pose.browR, duration: 0.3 });
      to("pupil", { x: pose.look[0], y: pose.look[1], duration: 0.25, ease: "power3.out" });
      to("eye", { scale: pose.eyes === "wide" ? 1.12 : 1, duration: 0.2 });
      to("eyes-open", { opacity: pose.eyes === "happy" ? 0 : 1, duration: 0.12 });
      to("eyes-happy", { opacity: pose.eyes === "happy" ? 1 : 0, duration: 0.12 });
      mouth(pose.mouth, 0, 0.2);

      if (entering) {
        tl.from(part("figure"), { scaleX: 1.12, scaleY: 0.86, duration: 0.8, ease: "elastic.out(1,0.4)" }, 0);
        tl.from(part("lock"), { rotation: -20, duration: 1.1, ease: "elastic.out(1,0.3)" }, 0.1);
      }

      if (mood === "hello") {
        to("fore-l", { rotation: 42, duration: 0.26, yoyo: true, repeat: 5, ease: "sine.inOut" }, 0.6);
        to("hand-l", { rotation: 22, duration: 0.13, yoyo: true, repeat: 11, ease: "sine.inOut" }, 0.6);
        to("head", { rotation: 5, duration: 0.4, ease: "power2.out" }, 0.5);
        to("head", { rotation: 0, duration: 0.6 }, 2.2);
        to("arm-l", { rotation: 0, duration: 0.6, ease: "power2.inOut" }, 2.5);
        to("fore-l", { rotation: 0, duration: 0.6, ease: "power2.inOut" }, 2.5);
        to("hand-l", { rotation: 0, duration: 0.4 }, 2.5);
      } else if (mood === "curious") {
        to("lock", { rotation: 14, duration: 0.3, yoyo: true, repeat: 3 }, 0.2);
        to("pupil", { x: 4, y: -3, duration: 0.2 }, 0.9);
        to("pupil", { x: -3, y: -2, duration: 0.2 }, 1.6);
      } else if (mood === "thinking") {
        to("pupil", { x: 5, y: -3, duration: 0.2 }, 1.2);
        to("pupil", { x: -5, y: -4, duration: 0.2 }, 2.6);
        to("fore-r", { rotation: pose.elbowR + 8, duration: 0.5, yoyo: true, repeat: 5, ease: "sine.inOut" }, 0.8);
      } else if (mood === "explaining") {
        const talk: MouthName[] = ["small", "wide", "teeth", "round", "small", "oo", "wide", "small", "teeth", "wide", "small"];
        talk.forEach((name, i) => mouth(name, 0.5 + i * 0.24));
        mouth("smile", 0.5 + talk.length * 0.24, 0.2);
        [0.74, 1.46, 2.2].forEach((at, i) => nod(at, i % 2 ? 3 : 5));
        to("fore-l", { rotation: pose.elbowL - 22, duration: 0.4, yoyo: true, repeat: 5, ease: "sine.inOut" }, 0.6);
        to("hand-l", { rotation: pose.handL + 14, duration: 0.4, yoyo: true, repeat: 5, ease: "sine.inOut" }, 0.7);
        to("fore-r", { rotation: pose.elbowR + 14, duration: 0.5, yoyo: true, repeat: 4, ease: "sine.inOut" }, 1.0);
      } else if (mood === "encouraging") {
        nod(0.5, 4);
        nod(1.0, 3);
      } else if (mood === "oops") {
        to("figure", { x: 4, duration: 0.07, yoyo: true, repeat: 5, ease: "none" }, 0.1);
        to("figure", { x: 0, duration: 0.1 }, 0.6);
        to("lock", { rotation: -30, duration: 0.3 }, 0.1);
        to("lock", { rotation: 0, duration: 1, ease: "elastic.out(1,0.3)" }, 0.9);
      } else if (mood === "unsure") {
        to("head", { rotation: pose.tilt + 5, duration: 0.5, yoyo: true, repeat: 1, ease: "sine.inOut" }, 0.6);
      } else if (mood === "celebrating") {
        to("figure", { scaleX: 1.1, scaleY: 0.88, duration: 0.22, ease: "power2.in" }, 0.05);
        to("figure", { scaleX: 0.94, scaleY: 1.09, y: -34, duration: 0.3, ease: "power2.out" }, 0.27);
        to("figure", { scaleX: 1.08, scaleY: 0.9, y: 0, duration: 0.26, ease: "power2.in" }, 0.57);
        to("figure", { scaleX: 1, scaleY: 1, duration: 0.7, ease: "elastic.out(1,0.35)" }, 0.83);
        to("lock", { rotation: -26, duration: 0.22 }, 0.27);
        to("lock", { rotation: 0, duration: 1, ease: "elastic.out(1,0.3)" }, 0.65);
        to("lanyard", { rotation: 14, duration: 0.25, ease: "back.out(3)" }, 0.27);
        to("lanyard", { rotation: 0, duration: 0.7, ease: "elastic.out(1,0.4)" }, 0.55);
        to("fore-l", { rotation: pose.elbowL + 20, duration: 0.2, yoyo: true, repeat: 5 }, 0.4);
        to("fore-r", { rotation: pose.elbowR - 20, duration: 0.2, yoyo: true, repeat: 5 }, 0.4);
        for (let n = 0; n < 14; n++) {
          const piece = document.createElementNS(SVG_NS, "rect");
          const size = 7 + (n % 3) * 3, x0 = 160 + (n - 7) * 5, start = 0.27 + (n % 4) * 0.03;
          piece.setAttribute("class", "companion-confetti");
          piece.setAttribute("width", String(size));
          piece.setAttribute("height", String(size));
          piece.setAttribute("rx", "2.5");
          piece.setAttribute("fill", `var(--kind-${CONFETTI[n % 4]})`);
          svg.appendChild(piece);
          gsap.set(piece, { x: x0, y: 10, opacity: 0 });
          tl.to(piece, { opacity: 1, duration: 0.05 }, start)
            .to(piece, { x: x0 + (n - 6.5) * 9, duration: 1.2, ease: "power1.out" }, start)
            .to(piece, { y: -60 - (n % 5) * 14, duration: 0.4, ease: "power2.out" }, start)
            .to(piece, { y: 300, duration: 0.9, ease: "power2.in" }, start + 0.4)
            .to(piece, { rotation: (n % 2 ? 1 : -1) * (240 + n * 20), duration: 1.3, ease: "none" }, start)
            .to(piece, { opacity: 0, duration: 0.25 }, start + 1.1);
        }
        tl.call(clearConfetti, [], 2.2);
      }
    });
  }

  /** A little hop and a laugh when someone clicks Mira. */
  function hop() {
    ctx.add(() => {
      const tl = gsap.timeline();
      tl.to(part("figure"), { scaleX: 1.08, scaleY: 0.92, duration: 0.1, ease: "power2.in" })
        .to(part("figure"), { scaleX: 0.95, scaleY: 1.06, y: -16, duration: 0.18, ease: "power2.out" })
        .to(part("figure"), { scaleX: 1.05, scaleY: 0.95, y: 0, duration: 0.16, ease: "power2.in" })
        .to(part("figure"), { scaleX: 1, scaleY: 1, duration: 0.5, ease: "elastic.out(1,0.4)" });
      tl.to(part("mouth-shape"), { morphSVG: { shape: MOUTH.wide }, duration: 0.1, ease: "none" }, 0)
        .to(part("mouth-shape"), { morphSVG: { shape: MOUTH[POSES[current].mouth] }, duration: 0.2 }, 0.7);
    });
  }

  return { go, hop, dispose: () => { stopFollowing(); moodTimeline?.kill(); clearConfetti(); ctx.revert(); } };
}

/** Starts Mira's motion once the drawing is on the page, follows the requested mood, and stops cleanly when it leaves. */
export function useMiraMotion(root: RefObject<SVGSVGElement | null>, mood: Mood, animate: boolean, follow = false): () => void {
  const motion = useRef<ReturnType<typeof createMotion> | null>(null);
  const wanted = useRef(mood);

  useEffect(() => {
    wanted.current = mood;
    motion.current?.go(mood);
  }, [mood]);

  useEffect(() => {
    const svg = root.current;
    if (!animate || !svg) return;
    let stopped = false;
    void load().then((gsap) => {
      if (stopped) return;
      motion.current = createMotion(gsap, svg, follow);
      motion.current.go(wanted.current, true);
    });
    return () => {
      stopped = true;
      motion.current?.dispose();
      motion.current = null;
    };
  }, [root, animate, follow]);

  return () => motion.current?.hop();
}
