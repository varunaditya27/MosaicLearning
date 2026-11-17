import type { CSSProperties } from "react";

const STEPS = [
  { kind: "read", title: "A draft is made", text: "Notes, quiz, slides and video start as drafts. Students cannot see them." },
  { kind: "practice", title: "A second look", text: "An automatic check scores each draft. One that falls short is rewritten." },
  { kind: "watch", title: "You read it", text: "Open each piece from your review list." },
  { kind: "present", title: "Ask for changes", text: "Say what to fix. You get a new version and the old one is kept." },
  { kind: "read", title: "Approve and share", text: "Choose the classes. You can take it down again at any time." },
] as const;

export function Control() {
  return (
    <section className="lp-control" aria-labelledby="control-title">
      <div className="container">
        <div className="lp-section-head" data-reveal>
          <h2 id="control-title" className="lp-title">You decide what students see</h2>
          <p className="lp-lead">Nothing reaches a class until you approve it.</p>
        </div>
        <ol className="lp-steps">
          {STEPS.map((s, i) => (
            <li key={s.title} className={`lp-step kind-${s.kind}`} data-reveal style={{ "--i": i } as CSSProperties}>
              <h3>{s.title}</h3>
              <p>{s.text}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
