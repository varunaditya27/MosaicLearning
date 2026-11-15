"use client";

import Image from "next/image";
import { useRef } from "react";
import { gsap, ScrollTrigger, useGSAP } from "./gsap";

const SCENES = [
  { subject: "Biology", name: "The animal cell", src: "cell", alt: "An animal cell with its membrane, nucleus and mitochondria labelled", size: "half" },
  { subject: "Chemistry", name: "Burning hydrogen", src: "reaction", alt: "A balanced equation for burning hydrogen, with each substance named", size: "half" },
  { subject: "Physics", name: "A simple circuit", src: "circuit", alt: "A simple circuit with a battery and a bulb, current flowing around it", size: "" },
  { subject: "Maths", name: "A parabola", src: "graph", alt: "A parabola with two marked points and their coordinates", size: "" },
  { subject: "Chemistry", name: "Inside a carbon atom", src: "atom", alt: "A carbon atom with six protons, six neutrons and six electrons", size: "" },
  { subject: "Biology", name: "A Punnett square cross", src: "genes", alt: "A Punnett square for a Tt by Tt cross, giving three tall to one short", size: "" },
  { subject: "Physics", name: "A convex lens", src: "rays", alt: "Parallel light rays bending through a convex lens to meet at the focus", size: "" },
  { subject: "Maths", name: "A cylinder", src: "solid", alt: "A cylinder with its radius and height marked and the volume formula beside it", size: "" },
  { subject: "Maths", name: "Two coin tosses", src: "tree", alt: "A probability tree for two coin tosses, each outcome one quarter", size: "half" },
  { subject: "Physics", name: "A transverse wave", src: "wave", alt: "A transverse wave with its crest, trough and amplitude marked", size: "half" },
] as const;

/** Ten of the 27 kinds of picture the engine draws, each from a ready-made design. */
export function Subjects() {
  const root = useRef<HTMLElement>(null);

  useGSAP(() => {
    gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", () => {
      gsap.set(".lp-scene", { autoAlpha: 0, y: 40, scale: 0.96 });
      ScrollTrigger.batch(".lp-scene", {
        start: "top 88%",
        once: true,
        onEnter: (batch) => gsap.to(batch, { autoAlpha: 1, y: 0, scale: 1, duration: 0.7, ease: "power3.out", stagger: 0.08, overwrite: true }),
      });
    });
  }, { scope: root });

  return (
    <section ref={root} className="lp-subjects" aria-labelledby="subjects-title">
      <div className="container">
        <div className="lp-subjects__head" data-reveal>
          <h2 id="subjects-title" className="lp-title">Pictures drawn for the idea</h2>
          <p className="lp-lead">27 kinds of pictures, each made from a ready-made design, so a cell or a circuit comes out clean every time.</p>
        </div>
        <div className="lp-gallery">
          {SCENES.map((s) => (
            <figure key={s.src} className={`lp-scene${s.size ? ` lp-scene--${s.size}` : ""}`}>
              <Image src={`/landing/scenes/${s.src}.jpg`} alt={s.alt} width={1280} height={720} unoptimized loading="lazy" />
              <figcaption><span className="lp-scene__subject">{s.subject}</span> {s.name}</figcaption>
            </figure>
          ))}
        </div>
      </div>
    </section>
  );
}
