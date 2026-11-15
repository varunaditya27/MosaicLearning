"use client";

import { Glyph } from "@/components/brand/Glyph";
import { shortDate } from "@/features/materials/format";
import { useAsync } from "@/hooks/useAsync";
import { backend, call } from "@/lib/api/client";
import type { QuizQuestion } from "@/lib/api/engine";
import { portalMessage } from "@/lib/copy";

const choiceOf = (q: QuizQuestion, pick: number | null) =>
  pick === null ? "" : q.type === "mcq" ? q.options[pick] : q.type === "true_false" ? (pick === 1 ? "True" : "False") : "";

/** What students answered, with their names. Students are told their teacher can see this. */
export function QuizAnswers({ contentId, versionId, questions }: { contentId: string; versionId: string; questions: QuizQuestion[] }) {
  const attempts = useAsync(() => call(backend.GET("/api/v1/teacher/materials/{content_id}/quiz-attempts", { params: { path: { content_id: contentId }, query: { limit: 100 } } })));

  if (attempts.error) return <p className="field-error" role="alert">{portalMessage(attempts.error)}</p>;
  if (!attempts.data) return <div className="skeleton" aria-busy="true" />;

  const items = attempts.data.items;
  const current = items.filter((a) => a.version_id === versionId);
  const total = current[0]?.total ?? 0;
  const buckets = Array.from({ length: total + 1 }, (_, score) => ({ score, count: current.filter((a) => a.score === score).length }));
  const tallest = Math.max(1, ...buckets.map((b) => b.count));
  const students = new Set(current.map((a) => a.student.id)).size;
  const average = current.length ? current.reduce((sum, a) => sum + a.score, 0) / current.length : 0;
  return (
    <section className="panel" aria-labelledby="answers-title">
      <h2 id="answers-title">Student answers</h2>
      {attempts.data.next_cursor && <p className="meta">Showing the latest {items.length} tries.</p>}
      {current.length > 0 && total > 0 && (
        <div className="score-chart">
          <p className="meta">{current.length} {current.length === 1 ? "try" : "tries"} by {students} {students === 1 ? "student" : "students"}. On average {average.toFixed(1)} of {total} right.</p>
          <div className="score-chart__bars" aria-hidden="true">
            {buckets.map((b) => (
              <div key={b.score} className="score-chart__col">
                <span className="num">{b.count}</span>
                <span className={`score-chart__bar${b.count === 0 ? " is-empty" : ""}`} style={{ height: `${(b.count / tallest) * 100}%` }} />
                <span className="score-chart__label">{b.score} of {total}</span>
              </div>
            ))}
          </div>
        </div>
      )}
      {items.length === 0 ? <p className="meta">No one has tried this quiz yet.</p> : (
        <ul className="attempts">
          {items.map((a) => {
            const sameVersion = a.version_id === versionId;
            return (
              <li key={a.id}>
                <details>
                  <summary>
                    <strong>{a.student.display_name}</strong>
                    <span><span className="num">{a.score}</span> of <span className="num">{a.total}</span> right</span>
                    <span className="meta">{shortDate(a.created_at)}</span>
                  </summary>
                  {!sameVersion ? <p className="meta">This try was on an earlier version of the quiz, so its questions are not shown here.</p> : (
                    <ol>
                      {a.answers.map((ans) => {
                        const q = questions[ans.question_index];
                        return (
                          <li key={ans.question_index}>
                            <p>{q.prompt}</p>
                            <p className="meta">
                              {ans.typed ?? choiceOf(q, ans.pick)}
                              {ans.correct === true && <span className="answer-mark answer-mark--right"><Glyph name="check" /> Correct</span>}
                              {ans.correct === false && <span className="answer-mark answer-mark--wrong"><Glyph name="cross" /> Not correct</span>}
                            </p>
                          </li>
                        );
                      })}
                    </ol>
                  )}
                </details>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
