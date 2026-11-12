import type { Material, QuizQuestion, Review } from "@/lib/api";
import { CRITERIA, KIND } from "@/lib/copy";
import { Markdown } from "./Markdown";

function ReviewPanel({ review }: { review: Review }) {
  const tries = `${review.attempts} ${review.attempts === 1 ? "try" : "tries"}`;
  const issues = review.issues.length > 0 && (
    <ul className="issues">
      {review.issues.map((issue, i) => (
        <li key={i}><strong>{CRITERIA[issue.criterion]}.</strong> {issue.message}</li>
      ))}
    </ul>
  );
  return (
    <section className={`well review${review.passed ? "" : " review--flagged"}`} aria-label="Automatic check">
      <p className="review-line">
        {review.passed
          ? "Passed the automatic check."
          : `Did not pass the automatic check after ${tries}. Read it carefully before using it.`}
      </p>
      {!review.passed && issues}
      <details>
        <summary>{review.passed && review.issues.length > 0 ? "Notes and scores" : "Scores"}</summary>
        {review.passed && issues}
        <table className="scores">
          <thead><tr><th scope="col">Criterion</th><th scope="col" className="num">Score</th></tr></thead>
          <tbody>
            {(Object.keys(CRITERIA) as (keyof typeof CRITERIA)[]).map((c) => (
              <tr key={c}><th scope="row">{CRITERIA[c]}</th><td className="num agate">{review.scores[c].toFixed(2)}</td></tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}

function Answer({ q }: { q: QuizQuestion }) {
  if (q.type === "mcq") {
    return (
      <ol className="options" type="A">
        {q.options.map((o, i) => (
          <li key={i}>
            {o}
            {i === q.answer_index && <strong> (correct)</strong>}
          </li>
        ))}
      </ol>
    );
  }
  if (q.type === "true_false") return <p><strong className="correct">Answer: {q.answer ? "True" : "False"}.</strong></p>;
  return <p><strong className="correct">Model answer:</strong> {q.answer}</p>;
}

function Content({ m }: { m: Material }) {
  switch (m.format) {
    case "explanation":
    case "notes":
      return (
        <>
          <h2>{m.body.title}</h2>
          {m.body.sections.map((s, i) => (
            <section key={i} className="block">
              <h3>{s.heading}</h3>
              <Markdown>{s.body_md}</Markdown>
            </section>
          ))}
        </>
      );
    case "quiz":
      return (
        <>
          <h2>Quiz</h2>
          <ol className="questions">
            {m.body.questions.map((q, i) => (
              <li key={i} className="block">
                <p className="question">{q.prompt}</p>
                <Answer q={q} />
                <p className="meta">{q.explanation}</p>
              </li>
            ))}
          </ol>
        </>
      );
    case "slides":
      return (
        <>
          <h2>Slides</h2>
          <ol className="slides">
            {m.body.slides.map((s, i) => (
              <li key={i} className="block">
                <h3>{s.title}</h3>
                <ul>{s.bullets.map((b, j) => <li key={j}>{b}</li>)}</ul>
                {s.speaker_notes && <p className="meta">Speaker notes: {s.speaker_notes}</p>}
              </li>
            ))}
          </ol>
        </>
      );
    default:
      return (
        <>
          <h2>{m.body.title}</h2>
          <video className="video" key={m.body.video_url} controls preload="metadata" playsInline poster={m.body.poster_url} src={m.body.video_url}>
            Your browser cannot play this video. Use the download link below.
          </video>
          {m.format === "animation" && <p className="meta">This video has no sound. The narrated video has the voice.</p>}
          <p><a href={m.body.video_url} download>Download the MP4</a></p>
          <h3 className="script-head">{m.format === "narrated_video" ? "Narration script" : "Text shown on screen"}</h3>
          <ol className="script">
            {m.body.scenes.map((s, i) => (
              <li key={i}><strong>{s.heading}.</strong> {s.narration}</li>
            ))}
          </ol>
        </>
      );
  }
}

export function Reader({ material }: { material: Material }) {
  return (
    <div id="reader" role="tabpanel" aria-labelledby={`tab-${material.format}`} tabIndex={0} className={`reader kind-${KIND[material.format]}`}>
      <ReviewPanel review={material.review} />
      <div lang={material.output_language} className={`reader-body${material.format === "animation" || material.format === "narrated_video" ? " reader-body--wide" : ""}`}>
        <Content m={material} />
      </div>
      <p className="meta">AI-generated, not teacher-reviewed.</p>
    </div>
  );
}
