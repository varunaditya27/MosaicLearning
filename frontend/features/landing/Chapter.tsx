import { Mosaic } from "./Mosaic";

const STEPS = [
  { title: "Paste the lecture", line: "Paste the text of any class, or upload a recording." },
  { title: "Choose what you need", line: "Notes, a quiz, slides, or a short video with or without a voice." },
  { title: "Study from checked material", line: "A second look checks every draft before it reaches you." },
];

/** The page's one scroll story: the lecture breaks into four tiles as you scroll. Without scroll-linked animation it is a plain list and a finished mosaic. */
export function Chapter() {
  return (
    <section className="lp-chapter" aria-labelledby="chapter-title">
      <div className="container lp-chapter__pin">
        <div className="lp-chapter__copy">
          <h2 id="chapter-title" className="lp-title" data-reveal>From lecture to study set</h2>
          <ol className="lp-steps">
            {STEPS.map((s, i) => (
              <li key={s.title}>
                <span className="lp-steps__n num">{i + 1}</span>
                <div>
                  <h3>{s.title}</h3>
                  <p>{s.line}</p>
                </div>
              </li>
            ))}
          </ol>
        </div>
        <div className="lp-stage">
          <div className="lp-paper" aria-hidden="true">
            <p className="lp-paper__who">Class 7, Science</p>
            <p>Put your hand on your chest. Can you feel something beating? That is your heart, and today we will learn how it works.</p>
            <p>The heart has four chambers. The two upper chambers are called atria. The two lower chambers are called ventricles.</p>
            <p>Valves work like one-way doors. When they close, they make the sound you hear as lub-dub.</p>
          </div>
          <Mosaic scrub />
        </div>
      </div>
    </section>
  );
}
