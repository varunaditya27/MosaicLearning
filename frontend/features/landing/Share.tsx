"use client";

import { useRef } from "react";
import { gsap, ScrollTrigger, useGSAP } from "./gsap";

/** Invented class and students, to show the layout. */
const TRIES = [
  { name: "Student A", score: "5 of 5", tries: 1 },
  { name: "Student B", score: "3 of 5", tries: 2 },
  { name: "Student C", score: "4 of 5", tries: 1 },
  { name: "Student D", score: "2 of 5", tries: 3 },
];
const CODE = "ABC234";

/** The class code is typed in a character at a time, then the quiz results arrive row by row. */
export function Share() {
  const root = useRef<HTMLElement>(null);

  useGSAP(() => {
    gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", () => {
      const q = gsap.utils.selector(root);
      gsap.set(q(".lp-code__c"), { autoAlpha: 0, y: 24 });
      gsap.set(q(".lp-tries tbody tr"), { autoAlpha: 0, x: -40 });
      gsap.set(q(".lp-share__copy > *"), { autoAlpha: 0, y: 24 });
      const tl = gsap.timeline({ scrollTrigger: { trigger: ".lp-share .lp-card", start: "top 70%", once: true } });
      tl.to(q(".lp-share__copy > *"), { autoAlpha: 1, y: 0, duration: 0.6, ease: "power3.out", stagger: 0.15 }, 0)
        .to(q(".lp-code__c"), { autoAlpha: 1, y: 0, duration: 0.35, ease: "back.out(2)", stagger: 0.14 }, 0.3)
        .to(q(".lp-tries tbody tr"), { autoAlpha: 1, x: 0, duration: 0.5, ease: "power3.out", stagger: 0.22 }, ">+0.1");
      ScrollTrigger.refresh();
    });
  }, { scope: root });

  return (
    <section ref={root} className="lp-share lp-fill" aria-labelledby="share-title">
      <div className="container lp-split lp-split--flip">
        <figure className="lp-card kind-present">
          <p className="lp-card__title">Grade 7 Science</p>
          <p className="lp-card__note">Class code</p>
          <p className="lp-code" aria-label="A, B, C, 2, 3, 4">{CODE.split("").map((c, i) => <span key={i} className="lp-code__c" aria-hidden="true">{c}</span>)}</p>
          <table className="lp-tries">
            <caption className="lp-card__note">Quiz: three states of matter</caption>
            <thead><tr><th scope="col">Student</th><th scope="col">Best score</th><th scope="col">Tries</th></tr></thead>
            <tbody>{TRIES.map((t) => <tr key={t.name}><th scope="row">{t.name}</th><td>{t.score}</td><td>{t.tries}</td></tr>)}</tbody>
          </table>
          <figcaption className="lp-card__note">Example class, not real students.</figcaption>
        </figure>
        <div className="lp-split__copy lp-share__copy">
          <h2 id="share-title" className="lp-title">One code to share. Results you can read.</h2>
          <p className="lp-lead">Give students a six-character code. They join, and what you approve appears in their class.</p>
          <ul className="lp-facts">
            <li>Replace the code at any time.</li>
            <li>Students see their own tries. You see each student&rsquo;s tries for your quizzes.</li>
            <li>Remove a student, or let them leave, whenever needed.</li>
          </ul>
        </div>
      </div>
    </section>
  );
}
