"use client";

import { useState } from "react";
import type { QuizQuestion } from "@/lib/api/engine";
import { Button } from "@/components/ui/Button";

type Mode = "answering" | "checked" | "revealed";

const isScored = (q: QuizQuestion) => q.type !== "short_answer";
/** A multiple-choice answer is the option index; a true/false answer is 1 for true and 0 for false. */
const correctPick = (q: QuizQuestion) => (q.type === "mcq" ? q.answer_index : q.type === "true_false" ? Number(q.answer) : -1);
const choicesOf = (q: QuizQuestion) => (q.type === "mcq" ? q.options : q.type === "true_false" ? ["False", "True"] : []);

/** The quiz as a student sees it: pick answers, check them, see the score. "Show answers" is for a teacher reading ahead. */
export function Quiz({ questions }: { questions: QuizQuestion[] }) {
  const [picks, setPicks] = useState<Record<number, number>>({});
  const [typed, setTyped] = useState<Record<number, string>>({});
  const [mode, setMode] = useState<Mode>("answering");

  const scored = questions.filter(isScored);
  const right = questions.filter((q, i) => isScored(q) && picks[i] === correctPick(q)).length;
  const done = mode !== "answering";

  function restart() {
    setPicks({});
    setTyped({});
    setMode("answering");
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
                <textarea id={`quiz-${i}`} rows={2} value={typed[i] ?? ""} disabled={done}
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
                      {state === " is-correct" && <span className="quiz-mark">Correct answer</span>}
                      {state === " is-wrong" && <span className="quiz-mark">Your answer</span>}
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
        {mode === "checked" && scored.length > 0 && (
          <p className="quiz-score" role="status">
            You got <strong className="num">{right}</strong> of <strong className="num">{scored.length}</strong> right.
          </p>
        )}
        {mode === "answering" ? (
          <>
            <Button variant="kind" disabled={Object.keys(picks).length === 0 && scored.length > 0} onClick={() => setMode("checked")}>
              Check answers
            </Button>
            <Button variant="secondary" onClick={() => setMode("revealed")}>Show answers</Button>
          </>
        ) : (
          <Button variant="secondary" onClick={restart}>Try again</Button>
        )}
      </div>
    </div>
  );
}
