"use client";

import Image from "next/image";
import { useRef } from "react";
import { gsap, ScrollTrigger, useGSAP } from "./gsap";

const WHO = [
  { name: "Teachers", promise: "Prepare in minutes.", kind: "present", src: "/landing/product/screen-teacher.jpg",
    alt: "A teacher's review queue: a list of notes, quizzes and slides waiting for approval, each with a Review button",
    items: ["Notes and slides, with a printable PDF.", "A quiz with answers and reasons.", "Read each one, ask for changes, then share with a class."] },
  { name: "Students", promise: "Revise your way.", kind: "read", src: "/landing/product/screen-student.jpg",
    alt: "A student's quiz after checking: the right answers marked in green, each with a one-line reason",
    items: ["Quizzes that mark your answers and say why.", "Notes and slides in Hindi, Kannada, Telugu or Tamil.", "Questions answered from the textbook, with the pages to read."] },
] as const;

/** Both sides of the product in one scene: the teacher's panel arrives from the left and the student's from the right. */
export function Audiences() {
  const root = useRef<HTMLElement>(null);

  useGSAP(() => {
    gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", () => {
      gsap.from(".lp-role", {
        x: (i) => (i ? 90 : -90), autoAlpha: 0, duration: 0.9, ease: "power3.out", stagger: 0.12,
        scrollTrigger: { trigger: ".lp-who__grid", start: "top 78%", once: true },
      });
      ScrollTrigger.refresh();
    });
  }, { scope: root });

  return (
    <section ref={root} className="lp-who lp-fill" aria-labelledby="who-title">
      <div className="container">
        <h2 id="who-title" className="visually-hidden">For teachers and for students</h2>
        <div className="lp-who__grid">
          {WHO.map((w) => (
            <article key={w.name} className={`lp-role kind-${w.kind}`}>
              <p className="lp-role__name lp-title">{w.name}</p>
              <h3>{w.promise}</h3>
              <ul>{w.items.map((item) => <li key={item}>{item}</li>)}</ul>
              <figure className="lp-role__shot">
                <Image src={w.src} alt={w.alt} width={1052} height={690} unoptimized loading="lazy" />
              </figure>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
