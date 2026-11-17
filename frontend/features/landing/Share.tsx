import type { CSSProperties } from "react";

/** Invented class and students, to show the layout. */
const TRIES = [
  { name: "Student A", score: "5 of 5", tries: 1 },
  { name: "Student B", score: "3 of 5", tries: 2 },
  { name: "Student C", score: "4 of 5", tries: 1 },
  { name: "Student D", score: "2 of 5", tries: 3 },
];

export function Share() {
  return (
    <section className="lp-share" aria-labelledby="share-title">
      <div className="container lp-split lp-split--flip">
        <figure className="lp-card kind-present" data-reveal>
          <p className="lp-card__title">Grade 7 Science</p>
          <p className="lp-card__note">Class code</p>
          <p className="lp-code" aria-label="A, B, C, 2, 3, 4">ABC234</p>
          <table className="lp-tries">
            <caption className="lp-card__note">Quiz: three states of matter</caption>
            <thead><tr><th scope="col">Student</th><th scope="col">Best score</th><th scope="col">Tries</th></tr></thead>
            <tbody>{TRIES.map((t) => <tr key={t.name}><th scope="row">{t.name}</th><td>{t.score}</td><td>{t.tries}</td></tr>)}</tbody>
          </table>
          <figcaption className="lp-card__note">Example class, not real students.</figcaption>
        </figure>
        <div className="lp-split__copy" data-reveal style={{ "--i": 1 } as CSSProperties}>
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
