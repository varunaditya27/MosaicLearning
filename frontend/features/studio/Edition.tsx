"use client";

import { Glyph } from "@/components/brand/Glyph";
import type { Format } from "@/lib/api/engine";
import { errorMessage } from "@/lib/copy";
import { cancelledProblem, type JobRunner } from "./useJobRunner";
import { Board, GhostBoard } from "./Board";
import { Notice } from "@/components/ui/Notice";
import { Progress } from "./Progress";
import { Reader } from "./Reader";
import { SendToReview } from "./SendToReview";

/** The results column: the empty board, progress, any problem, and the finished material. */
export function Edition({ run, selected }: { run: JobRunner; selected: Format[] }) {
  const { job, pollError, running, current, materials } = run;
  return (
    <section className="edition" aria-labelledby="edition-title">
      <h2 id="edition-title">Results</h2>

      {!job && !pollError && (
        <>
          <GhostBoard formats={selected} />
          <p className="meta">Add your lecture text on the left, choose what you want, and press Create. Your material appears here.</p>
        </>
      )}

      {running && job && <Progress job={job} cancelling={run.cancelling} onCancel={run.cancel} />}

      {pollError && (
        <Notice message={errorMessage(pollError)}>
          {pollError.code !== "not_found" && (
            <button type="button" className="btn btn--secondary" onClick={run.checkAgain}>Check again</button>
          )}
          <button type="button" className="btn btn--secondary" onClick={run.reset}>Start over</button>
        </Notice>
      )}

      {!pollError && job?.status === "failed" && (
        <Notice message={job.error ? errorMessage(job.error) : "We could not finish this. Please try again."}>
          {job.error?.retryable && run.lastRequest && (
            <button type="button" className="btn btn--primary" disabled={run.submitting} onClick={() => void run.start(run.lastRequest!, run.lastLecture)}>
              Try again
            </button>
          )}
          <button type="button" className="btn btn--secondary" onClick={run.reset}>Start over</button>
        </Notice>
      )}

      {!pollError && job?.status === "cancelled" && (
        <Notice message={errorMessage(cancelledProblem)} alert={false}>
          <button type="button" className="btn btn--secondary" onClick={run.reset}>Start over</button>
        </Notice>
      )}

      {!pollError && current && (
        <>
          {job?.results_save_failed && <Notice message="We could not save these results with the lecture. Save or print what you need before you leave." />}
          <Board materials={materials} selected={current.format} onSelect={run.choose} />
          <Reader material={current} />
          {job?.request && <SendToReview key={job.job_id} jobId={job.job_id} />}
          <div className="actions edition-actions">
            {run.confirmDiscard ? (
              <>
                <span className="meta">Delete these results?</span>
                <button type="button" className="btn btn--primary" onClick={() => void run.discard()}>Delete</button>
                <button type="button" className="btn btn--secondary" onClick={() => run.setConfirmDiscard(false)}>Keep it</button>
              </>
            ) : (
              <>
                <button type="button" className="btn btn--secondary" onClick={() => run.setConfirmDiscard(true)}><Glyph name="trash" />Delete results</button>
                <button type="button" className="btn btn--secondary" onClick={run.reset}>Start over</button>
              </>
            )}
          </div>
        </>
      )}
    </section>
  );
}
