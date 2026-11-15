"use client";

import { useState } from "react";
import type { QuizQuestion } from "@/lib/api/engine";
import { Glyph } from "@/components/brand/Glyph";
import { Companion } from "@/components/companion/Companion";
import { Button } from "@/components/ui/Button";
import { shortDate } from "@/features/materials/format";
import { useAsync } from "@/hooks/useAsync";
import { backend, call, CSRF } from "@/lib/api/client";

type Mode = "answering" | "checked" | "revealed";

const isScored = (q: QuizQuestion) => q.type !== "short_answer";
/** A multiple-choice answer is the option index; a true/false answer is 1 for true and 0 for false. */
const correctPick = (q: QuizQuestion) => (q.type === "mcq" ? q.answer_index : q.type === "true_false" ? Number(q.answer) : -1);
const choicesOf = (q: QuizQuestion) => (q.type === "mcq" ? q.options : q.type === "true_false" ? ["False", "True"] : []);

/**
 * The quiz as a student sees it: pick answers, check them, see the score. "Show answers" is for a teacher reading ahead.
 * With a `contentId` (a student's copy) each check is saved, and the student's earlier tries are listed.
 */
export function Quiz({ questions, contentId }: { questions: QuizQuestion[]; contentId?: string }) {
  const [picks, setPicks] = useState<Record<number, number>>({});
  const [typed, setTyped] = useState<Record<number, string>>({});
  const [mode, setMode] = useState<Mode>("answering");
  const [saved, setSaved] = useState<"idle" | "saving" | "saved" | "failed">("idle");
  const tries = useAsync(() => contentId
    ? call(backend.GET("/api/v1/content/{content_id}/quiz-attempts", { params: { path: { content_id: contentId } } }))
    : Promise.resolve({ items: [], next_cursor: null }));

  const scored = questions.filter(isScored);
  const right = questions.filter((q, i) => isScored(q) && picks[i] === correctPick(q)).length;
  const done = mode !== "answering";

  function restart() {
    setPicks({});
    setTyped({});
    setMode("answering");
    setSaved("idle");
  }

  async function check() {
    setMode("checked");
    if (!contentId) return;
    const answers = questions.flatMap<{ question_index: number; pick?: number; typed?: string }>((q, i) => {
      if (!isScored(q)) return typed[i]?.trim() ? [{ question_index: i, typed: typed[i].trim() }] : [];
      return picks[i] === undefined ? [] : [{ question_index: i, pick: picks[i] }];
    });
    if (answers.length === 0) return;
    setSaved("saving");
    try {
      await call(backend.POST("/api/v1/content/{content_id}/quiz-attempts", { params: { path: { content_id: contentId }, header: CSRF }, body: { answers } }));
      setSaved("saved");
      tries.reload();
    } catch {
      setSaved("failed");
    }
  }

  return (
    <div className="quiz">
      <ol className="questions">
        {questions.map((q, i) => (
          <li key={i} className="block quiz-q">
            <p className="question">{q.prompt}</p>
            {q.type === "short_answer" ? (
              <>
                <label className="visually-hidden" htmlFor={`quiz-${i}`}>Your answer</label>
                <textarea id={`quiz-${i}`} rows={2} maxLength={1000} value={typed[i] ?? ""} disabled={done}
                  placeholder="Write your answer, then compare it with the sample answer."
                  onChange={(e) => setTyped({ ...typed, [i]: e.target.value })} />
                {done && <p className="quiz-model"><strong>Sample answer:</strong> {q.answer}</p>}
              </>
            ) : (
              <fieldset className="quiz-options" disabled={done}>
                <legend className="visually-hidden">{q.prompt}</legend>
                {choicesOf(q).map((label, j) => {
                  const state = !done ? "" : j === correctPick(q) ? " is-correct" : picks[i] === j ? " is-wrong" : "";
                  return (
                    <label key={j} className={`quiz-option${state}`}>
                      <input type="radio" name={`quiz-${i}`} checked={picks[i] === j}
                        onChange={() => setPicks({ ...picks, [i]: j })} />
                      <span className="quiz-letter" aria-hidden="true">{q.type === "mcq" ? String.fromCharCode(65 + j) : label[0]}</span>
                      <span>{label}</span>
                      {state === " is-correct" && <span className="quiz-mark"><Glyph name="check" /> Correct answer</span>}
                      {state === " is-wrong" && <span className="quiz-mark"><Glyph name="cross" /> Your answer</span>}
                    </label>
                  );
                })}
              </fieldset>
            )}
            {done && <p className="quiz-explain meta">{q.explanation}</p>}
          </li>
        ))}
      </ol>

      <div className="quiz-bar">
        {mode === "checked" && contentId && scored.length > 0 && (
          <Companion mood={right / scored.length >= 0.7 ? "celebrating" : "encouraging"} className="quiz-bar__companion" />
        )}
        {mode === "checked" && scored.length > 0 && (
          <p className="quiz-score" role="status">
            You got <strong className="num">{right}</strong> of <strong className="num">{scored.length}</strong> right.
          </p>
        )}
        {mode === "answering" ? (
          <>
            <Button variant="kind" disabled={Object.keys(picks).length === 0 && scored.length > 0} onClick={() => void check()}>
              Check answers
            </Button>
            <Button variant="secondary" onClick={() => setMode("revealed")}>Show answers</Button>
          </>
        ) : (
          <Button variant="secondary" onClick={restart}>Try again</Button>
        )}
      </div>

      {contentId && (
        <div className="quiz-saved">
          <p className="meta">Your answers and scores are saved, and your teacher can see them.</p>
          {saved === "saved" && <p className="meta" role="status">Saved.</p>}
          {saved === "failed" && <p className="field-error" role="alert">We could not save this try. Your score above is still right.</p>}
          {(tries.data?.items.length ?? 0) > 0 && (
            <details>
              <summary>Your earlier tries</summary>
              <ul className="quiz-tries">
                {tries.data!.items.map((t) => (
                  <li key={t.id}><strong className="num">{t.score}</strong> of <span className="num">{t.total}</span> right <span className="meta">· {shortDate(t.created_at)}</span></li>
                ))}
              </ul>
            </details>
          )}
        </div>
      )}
    </div>
  );
}
