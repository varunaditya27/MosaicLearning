import { Markdown } from "@/components/ui/Markdown";
import { Button } from "@/components/ui/Button";
import type { Schemas } from "@/lib/api/client";

type Material = Schemas["material"];
type AnswerBody = Schemas["answer_body"];

/** Concept ids are slugs such as ncert-cls7-science-leaves-as-food-factories: enough to show a readable name. */
export const conceptName = (id: string) => {
  const words = id.replace(/^ncert-cls\d+-[a-z]+-/, "").replace(/-ch\d+$/, "").replace(/-/g, " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
};

/** One of Mira's replies. Passage text never reaches the browser; the sources are chapter and page references only. */
export function Answer({ material, onAskAnyway }: { material: Material; onAskAnyway?: () => void }) {
  const body = material.body as AnswerBody;
  if (body.declined) {
    return (
      <div className="bubble bubble--mira">
        <p>This is not in your textbook, so I would be guessing.</p>
        {body.suggested_concept_ids.length > 0 && (
          <div className="stack">
            <span className="meta">Close to it in your textbook</span>
            <ul className="curr__chips">{body.suggested_concept_ids.map((id) => <li key={id}><span className="chip chip--plain">{conceptName(id)}</span></li>)}</ul>
          </div>
        )}
        {onAskAnyway && <Button small onClick={onAskAnyway}>Ask anyway</Button>}
      </div>
    );
  }
  return (
    <div className="bubble bubble--mira">
      {!material.review.passed && <p className="bubble__warn" role="note">Mira is not sure about this one. Check it with your teacher.</p>}
      <Markdown>{body.answer_md ?? ""}</Markdown>
      <div className="bubble__foot">
        {material.grounded ? material.citations.map((c) => (
          <span key={c.chunk_id} className="chip chip--plain cite">{c.chapter ?? c.title}{c.page_range && `, p. ${c.page_range}`}</span>
        )) : <span className="chip chip--warn">Not from your textbook</span>}
        <span className="meta">AI answer</span>
      </div>
    </div>
  );
}
