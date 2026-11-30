"use client";

import Link from "next/link";
import { Glyph } from "@/components/brand/Glyph";
import { Button } from "@/components/ui/Button";
import { Markdown } from "@/components/ui/Markdown";
import { Sources } from "@/features/textbook/Sources";
import type { Schemas } from "@/lib/api/client";

type Material = Schemas["material"];
type AnswerBody = Schemas["answer_body"];

/** Concept ids are slugs such as ncert-cls7-science-leaves-as-food-factories: enough to show a readable name. */
export const conceptName = (id: string) => {
  const words = id.replace(/^ncert-cls\d+-[a-z]+-/, "").replace(/-ch\d+$/, "").replace(/-/g, " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
};

/**
 * One of Mira's replies. The sources sit apart from the answer, so they are seen and can be checked. Passage text never
 * reaches the browser; a source is a chapter and its pages.
 */
export function Answer({ material, onAskAnyway, conceptHref }: {
  material: Material; onAskAnyway?: () => void; conceptHref?: (id: string) => string;
}) {
  const body = material.body as AnswerBody;
  if (body.declined) {
    return (
      <div className="bubble bubble--mira bubble--declined">
        <p className="bubble__who">Mira <span className="tag">AI tutor</span></p>
        <p className="bubble__title">Your textbook doesn&apos;t cover this</p>
        <p>I answer only from your science textbook, so I won&apos;t guess.</p>
        {body.suggested_concept_ids.length > 0 && (
          <div className="stack">
            <span className="meta">These are close to it in your textbook</span>
            <ul className="curr__chips">
              {body.suggested_concept_ids.map((id) => (
                <li key={id}>{conceptHref
                  ? <Link className="curr__concept" href={conceptHref(id)}>{conceptName(id)}</Link>
                  : <span className="chip chip--plain">{conceptName(id)}</span>}</li>
              ))}
            </ul>
          </div>
        )}
        {onAskAnyway && <Button small onClick={onAskAnyway}>Answer from general knowledge</Button>}
      </div>
    );
  }
  const cited = material.grounded && material.citations.length > 0;
  return (
    <div className="bubble bubble--mira">
      <p className="bubble__who">Mira <span className="tag">AI tutor</span></p>
      {!material.review.passed && (
        <p className="bubble__warn" role="note"><Glyph name="alert" /> Mira is not sure this answer is right. Check it with your teacher.</p>
      )}
      <Markdown>{body.answer_md ?? ""}</Markdown>
      {cited ? (
        <Sources citations={material.citations} />
      ) : (
        <p className="sources sources--none"><Glyph name="info" /> Not from your textbook. Mira answered from general knowledge.</p>
      )}
    </div>
  );
}
