"use client";

import Image from "next/image";
import { useRef } from "react";
import { gsap, ScrollTrigger, useGSAP } from "./gsap";

/** `pick` marks the six shown one at a time on wide screens, one or two from each subject. Elsewhere all ten are listed. */
const SCENES = [
  { subject: "Biology", name: "The animal cell", src: "cell", alt: "An animal cell with its membrane, nucleus and mitochondria labelled", pick: true },
  { subject: "Chemistry", name: "Burning hydrogen", src: "reaction", alt: "A balanced equation for burning hydrogen, with each substance named", pick: true },
  { subject: "Physics", name: "A simple circuit", src: "circuit", alt: "A simple circuit with a battery and a bulb, current flowing around it", pick: true },
  { subject: "Maths", name: "A parabola", src: "graph", alt: "A parabola with two marked points and their coordinates", pick: true },
  { subject: "Chemistry", name: "Inside a carbon atom", src: "atom", alt: "A carbon atom with six protons, six neutrons and six electrons", pick: false },
  { subject: "Biology", name: "A Punnett square cross", src: "genes", alt: "A Punnett square for a Tt by Tt cross, giving three tall to one short", pick: true },
  { subject: "Physics", name: "A convex lens", src: "rays", alt: "Parallel light rays bending through a convex lens to meet at the focus", pick: false },
  { subject: "Maths", name: "A cylinder", src: "solid", alt: "A cylinder with its radius and height marked and the volume formula beside it", pick: false },
  { subject: "Maths", name: "Two coin tosses", src: "tree", alt: "A probability tree for two coin tosses, each outcome one quarter", pick: false },
  { subject: "Physics", name: "A transverse wave", src: "wave", alt: "A transverse wave with its crest, trough and amplitude marked", pick: true },
] as const;
const PICKS = SCENES.filter((s) => s.pick);

/** Six of the 27 kinds of picture the engine draws. On wide screens the page pins and brings them on one at a time. */
export function Subjects() {
  const root = useRef<HTMLElement>(null);

  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add("(min-width: 60.01rem) and (prefers-reduced-motion: no-preference)", () => {
      const q = gsap.utils.selector(root);
      const cards = q(".lp-scene.is-pick");
      const dots = q(".lp-gal__dot");
      const count = q(".lp-gal__count")[0];
      const name = q(".lp-gal__name")[0];
      const top = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--masthead-h")) * 16 || 64;
      let shown = -1;
      const show = (i: number) => {
        if (i === shown) return;
        shown = i;
        count.textContent = `${i + 1} / ${PICKS.length}`;
        name.textContent = `${PICKS[i].subject}: ${PICKS[i].name}`;
        dots.forEach((d, k) => d.classList.toggle("is-on", k <= i));
      };
      show(0);
      gsap.set(cards, { autoAlpha: 0, y: 70, scale: 0.9, rotate: (i) => (i % 2 ? 2.5 : -2.5) });
      gsap.set(cards[0], { autoAlpha: 1, y: 0, scale: 1, rotate: 0 });
      const tl = gsap.timeline({
        defaults: { ease: "none" },
        scrollTrigger: {
          trigger: q(".lp-gal__pin")[0], start: `top top+=${top}`, end: `+=${PICKS.length * 80}%`, pin: true, scrub: 0.7, anticipatePin: 1,
          onUpdate: (self) => show(Math.min(PICKS.length - 1, Math.floor(self.progress * PICKS.length))),
        },
      });
      cards.forEach((card, i) => {
        if (i > 0) {
          tl.to(cards[i - 1], { autoAlpha: 0, y: -60, scale: 1.05, rotate: i % 2 ? -2 : 2, duration: 0.6, ease: "power2.in" }, `step${i}`)
            .to(card, { autoAlpha: 1, y: 0, scale: 1, rotate: 0, duration: 0.8, ease: "power3.out" }, `step${i}+=0.15`);
        }
        tl.addLabel(`step${i + 1}`, ">+0.5");
      });
      document.fonts.ready.then(() => ScrollTrigger.refresh());
    });
    mm.add("(max-width: 60rem) and (prefers-reduced-motion: no-preference)", () => {
      gsap.set(".lp-scene", { autoAlpha: 0, y: 40, scale: 0.96 });
      ScrollTrigger.batch(".lp-scene", {
        start: "top 90%", once: true,
        onEnter: (batch) => gsap.to(batch, { autoAlpha: 1, y: 0, scale: 1, duration: 0.7, ease: "power3.out", stagger: 0.08, overwrite: true }),
      });
    });
  }, { scope: root });

  return (
    <section ref={root} className="lp-subjects" aria-labelledby="subjects-title">
      <div className="lp-gal__pin">
        <div className="container lp-gal__grid">
          <div className="lp-gal__copy" data-reveal>
            <h2 id="subjects-title" className="lp-title">Pictures drawn for the idea</h2>
            <p className="lp-lead">27 kinds of pictures, each made from a ready-made design, so a cell or a circuit comes out clean every time.</p>
            <p className="lp-gal__now" aria-hidden="true"><span className="lp-gal__count">1 / {PICKS.length}</span> <span className="lp-gal__name">{PICKS[0].subject}: {PICKS[0].name}</span></p>
            <ol className="lp-gal__dots" aria-hidden="true">{PICKS.map((p) => <li key={p.src} className="lp-gal__dot" />)}</ol>
          </div>
          <div className="lp-gallery">
            {SCENES.map((s) => (
              <figure key={s.src} className={`lp-scene${s.pick ? " is-pick" : " is-extra"}`}>
                <Image src={`/landing/scenes/${s.src}.jpg`} alt={s.alt} width={1280} height={720} unoptimized loading="lazy" />
                <figcaption><span className="lp-scene__subject">{s.subject}</span> {s.name}</figcaption>
              </figure>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
