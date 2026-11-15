import type { CSSProperties } from "react";
import { LANGUAGES } from "./languages";

const KINDS = ["watch", "practice", "present", "read"] as const;

/** The same short lecture, written by the engine in four Indian languages. The words are the engine's own. */
export function Languages() {
  return (
    <section className="lp-languages" aria-labelledby="languages-title">
      <div className="container">
        <div className="lp-languages__head" data-reveal>
          <h2 id="languages-title" className="lp-title">The same lecture, in your language</h2>
          <p className="lp-lead">Notes, quizzes and slides in Hindi, Kannada, Telugu and Tamil. Videos are in English for now.</p>
        </div>
        <div className="lp-languages__grid">
          {LANGUAGES.map((l, i) => (
            <article key={l.code} className={`lp-language kind-${KINDS[i]}`} lang={l.code} data-reveal style={{ "--i": i } as CSSProperties}>
              <p className="lp-language__native">{l.native} <span className="lp-language__name" lang="en">{l.english}</span></p>
              <h3>{l.title}</h3>
              <p className="lp-language__heading">{l.heading}</p>
              <p>{l.line}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
