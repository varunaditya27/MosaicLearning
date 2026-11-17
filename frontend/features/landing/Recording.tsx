import type { CSSProperties } from "react";

/** How sure the computer was, over a made-up 24 minute lecture. The product draws the same kind of chart from a real recording. */
const SURE = [94, 96, 90, 62, 48, 84, 95, 91, 72, 97, 94, 92, 88, 93];

export function Recording() {
  return (
    <section className="lp-rec" aria-labelledby="rec-title">
      <div className="container lp-split">
        <div className="lp-split__copy" data-reveal>
          <h2 id="rec-title" className="lp-title">Start from a recording</h2>
          <p className="lp-lead">Upload the audio, or paste the text you already have. Nothing is made until you say so.</p>
          <ul className="lp-facts">
            <li>Audio up to 90 minutes, in English or an Indian language.</li>
            <li>A chart shows where the computer was less sure, so you know what to read twice.</li>
            <li>Fix any word, then press Generate.</li>
            <li>Delete the audio and the text whenever you like.</li>
          </ul>
        </div>
        <figure className="lp-card kind-watch" data-reveal style={{ "--i": 1 } as CSSProperties}>
          <p className="lp-card__title">Lecture recording</p>
          <p className="lp-card__note">How sure the computer was, over time</p>
          <div className="lp-bars" role="img" aria-label="A chart of how sure the computer was across a lecture. Most of it is high, with one low stretch near the middle.">
            {SURE.map((v, i) => <span key={i} className={v < 75 ? "is-low" : undefined} style={{ height: `${v}%` }} />)}
          </div>
          <p className="lp-card__text">Plants make their food in the chloroplasts. <mark>The sunlight is captured by the</mark> green pigment called chlorophyll.</p>
          <figcaption className="lp-card__note">Example, not a real lecture.</figcaption>
        </figure>
      </div>
    </section>
  );
}
