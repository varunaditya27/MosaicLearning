"use client";

import { useState } from "react";
import { Glyph } from "@/components/brand/Glyph";
import { PdfViewer } from "@/components/ui/PdfViewer";
import { Sources } from "@/features/textbook/Sources";
import type { Material, Review } from "@/lib/api/engine";
import { CRITERIA, KIND } from "@/lib/copy";
import { Markdown } from "@/components/ui/Markdown";
import { Button } from "@/components/ui/Button";
import { Quiz } from "./Quiz";
import { SlideDeck } from "./SlideDeck";

/** A slide deck's PDF: read it here in the viewer, or keep a copy. */
function DeckPdf({ url, title }: { url: string; title: string }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="actions">
      <Button variant="kind" small onClick={() => setOpen(true)}><Glyph name="page" />Open as PDF</Button>
      <a className="btn btn--secondary btn--small" href={url} download={`${title}.pdf`}><Glyph name="download" />Download</a>
      {open && <PdfViewer url={url} title={title} subtitle="Slides" pageLabel={(n) => `Page ${n}`} downloadName={`${title}.pdf`} icon="slides" onClose={() => setOpen(false)} />}
    </div>
  );
}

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
    <section className={`well review${review.passed ? "" : " review--flagged"}`} aria-label="Quick check">
      <p className="review-line">
        <Glyph name={review.passed ? "check" : "alert"} />
        {review.passed
          ? "Passed our quick check."
          : `This did not pass our quick check after ${tries}, so it may contain mistakes. Read it carefully before you use it.`}
      </p>
      {!review.passed && issues}
      <details>
        <summary>{review.passed && review.issues.length > 0 ? "Notes and scores" : "How it was checked"}</summary>
        {review.passed && issues}
        <table className="scores">
          <thead><tr><th scope="col">What we checked</th><th scope="col" className="num">Score (0 to 1)</th></tr></thead>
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

function Content({ m, contentId }: { m: Material; contentId?: string }) {
  switch (m.format) {
    case "explanation":
    case "notes":
      return (
        <>
          <h2>{m.body.title}</h2>
          <div className={`text text--${m.format}`}>
            {m.body.sections.map((s, i) => (
              <section key={i} className="block">
                <h3>{s.heading}</h3>
                <Markdown>{s.body_md}</Markdown>
              </section>
            ))}
          </div>
        </>
      );
    case "quiz":
      return (
        <>
          <h2>Quiz</h2>
          <Quiz key={m.body.questions[0]?.prompt} questions={m.body.questions} contentId={contentId} />
        </>
      );
    case "slides":
      return (
        <>
          <h2>{m.body.deck_title}</h2>
          {m.body.pdf_url && <DeckPdf url={m.body.pdf_url} title={m.body.deck_title} />}
          <SlideDeck slides={m.body.slides} language={m.output_language} />
        </>
      );
    default:
      return (
        <>
          <h2>{m.body.title}</h2>
          <video className="video" key={m.body.video_url} controls preload="metadata" playsInline poster={m.body.poster_url} src={m.body.video_url}>
            Your browser cannot play this video. Use the download link below.
          </video>
          {m.format === "animation" && <p className="meta">This video has no sound. Choose &ldquo;Video with voice&rdquo; to hear a narrator.</p>}
          <p><a className="btn btn--secondary" href={m.body.video_url} download><Glyph name="download" />Download the video</a></p>
          <h3 className="script-head">{m.format === "narrated_video" ? "What the narrator says" : "Words shown on screen"}</h3>
          <ol className="script">
            {m.body.scenes.map((s, i) => (
              <li key={i}><strong>{s.heading}.</strong> {s.narration}</li>
            ))}
          </ol>
        </>
      );
  }
}

export type ReaderMode = "studio" | "review" | "published" | "own";

const NOTE: Record<ReaderMode, string> = {
  studio: "Made by AI. Not yet checked by a teacher.",
  review: "Made by AI. Your students cannot see it until you approve it.",
  published: "Approved by your teacher.",
  own: "Made by AI for you, from your textbook. Not checked by a teacher.",
};

/** `studio` is a tab panel of the results board. `review`, `published` and `own` stand alone; students do not see the quick check's scores. */
export function Reader({ material, mode = "studio", contentId }: { material: Material; mode?: ReaderMode; contentId?: string }) {
  const panel = mode === "studio"
    ? { id: "reader", role: "tabpanel", "aria-labelledby": `tab-${material.format}` }
    : { role: "region", "aria-label": "Material" };
  return (
    <div {...panel} tabIndex={0} className={`reader kind-${KIND[material.format]}`}>
      {(mode === "studio" || mode === "review") && <ReviewPanel review={material.review} />}
      {mode === "own" && !material.review.passed && (
        <p className="bubble__warn" role="note"><Glyph name="alert" /> The quick check found possible mistakes. Compare it with your textbook.</p>
      )}
      <div lang={material.output_language} className={`reader-body${["animation", "narrated_video", "slides", "notes"].includes(material.format) ? " reader-body--wide" : ""}`}>
        <Content m={material} contentId={contentId} />
      </div>
      {material.grounded && material.citations && material.citations.length > 0 && (
        <div className="reader-sources no-print"><Sources citations={material.citations} label="Written from your textbook" /></div>
      )}
      <div className="actions reader-actions no-print">
        {!["animation", "narrated_video"].includes(material.format) && (
          <Button variant="secondary" small onClick={() => window.print()}><Glyph name="print" />Print or save as PDF</Button>
        )}
        <p className="meta">{NOTE[mode]}</p>
      </div>
    </div>
  );
}
