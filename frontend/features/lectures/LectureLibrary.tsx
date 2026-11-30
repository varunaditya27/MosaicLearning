"use client";

import { Glyph } from "@/components/brand/Glyph";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { asApiError, type ApiError } from "@/lib/api/engine";
import { deleteLecture, listLectures, type Lecture } from "@/lib/api/lectures";
import { Button } from "@/components/ui/Button";
import { Notice } from "@/components/ui/Notice";
import { errorMessage, formatClock, LANGUAGES } from "@/lib/copy";
import { EmptyState } from "@/components/ui/EmptyState";
import { MakeFromLecture } from "./MakeFromLecture";

const REFRESH_MS = 4000;
const STATUS: Record<Lecture["status"], { label: string; kind: string }> = {
  transcribing: { label: "Turning it into text", kind: "kind-watch" },
  transcribed: { label: "Ready to read", kind: "kind-present" },
  failed: { label: "Needs attention", kind: "kind-practice" },
};
const QUALITY = { good: "Clear audio", fair: "Fair audio", poor: "Poor audio" } as const;

function Card({ lecture, index, onDeleted }: { lecture: Lecture; index: number; onDeleted: (id: string) => void }) {
  const [confirming, setConfirming] = useState(false);
  const [making, setMaking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const status = STATUS[lecture.status];
  const language = LANGUAGES.find((l) => l.id === lecture.language)?.label ?? lecture.language;

  async function remove() {
    setBusy(true);
    setError(null);
    try {
      await deleteLecture(lecture.id);
      onDeleted(lecture.id);
    } catch (e) {
      setError(asApiError(e));
      setBusy(false);
    }
  }

  return (
    <li className={`lib-card ${status.kind}`} style={{ "--i": index } as React.CSSProperties}>
      <div className="lib-facts">
        <span className={`chip${lecture.status === "transcribing" ? " chip--live" : ""}`}>{status.label}</span>
        <span className="chip chip--plain">{language}</span>
        {lecture.duration_seconds != null && <span className="chip chip--plain num">{formatClock(lecture.duration_seconds)}</span>}
        {lecture.quality_flag && <span className="chip chip--plain">{QUALITY[lecture.quality_flag]}</span>}
      </div>
      <h2>{lecture.title}</h2>
      <p className="meta">{new Date(lecture.created_at).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" })}</p>
      {lecture.status === "transcribing" && (
        <div className="lib-bar" role="progressbar" aria-label="Progress turning the lecture into text" aria-valuemin={0} aria-valuemax={100} aria-valuenow={lecture.progress ?? 0}>
          <span style={{ width: `${lecture.progress ?? 0}%` }} />
        </div>
      )}
      {lecture.status === "failed" && lecture.error && <p className="meta">{errorMessage(lecture.error)}</p>}
      {error && <p className="field-error" role="alert">{errorMessage(error)}</p>}
      {making && <MakeFromLecture lecture={lecture} onClose={() => setMaking(false)} />}
      <div className="actions">
        {confirming ? (
          <>
            <span className="meta">Delete this lecture?</span>
            <Button variant="primary" small busy={busy} onClick={() => void remove()}>{busy ? "Deleting…" : "Delete"}</Button>
            <Button small disabled={busy} onClick={() => setConfirming(false)}>Keep it</Button>
          </>
        ) : (
          <>
            {lecture.status === "transcribed" && <Link className="btn btn--kind btn--small" href={`/studio?lecture=${encodeURIComponent(lecture.id)}`}>Open in studio</Link>}
            {lecture.status === "transcribed" && <Button small onClick={() => setMaking(true)}>Make material for a class</Button>}
            <Button small onClick={() => setConfirming(true)}><Glyph name="trash" />Delete</Button>
          </>
        )}
      </div>
    </li>
  );
}

/** Every lecture as a card: its state, length and quality, with a way into the studio. */
export function LectureLibrary() {
  const [items, setItems] = useState<Lecture[] | null>(null);
  const [error, setError] = useState<ApiError | null>(null);

  const load = useCallback((signal?: AbortSignal) => {
    listLectures(signal).then(
      (r) => { setItems(r.items); setError(null); },
      (e) => { if (!(e instanceof DOMException && e.name === "AbortError")) setError(asApiError(e)); },
    );
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  const working = items?.some((l) => l.status === "transcribing") ?? false;
  useEffect(() => {
    if (!working) return;
    const timer = setInterval(() => load(), REFRESH_MS);
    return () => clearInterval(timer);
  }, [working, load]);

  return (
    <main id="main" className="container page">
      <div className="page-head">
        <div>
          <h1>Lectures</h1>
          <p>Your lectures, and what is happening with each one.</p>
        </div>
        <Link className="btn btn--primary" href="/studio"><Glyph name="plus" />New lecture</Link>
      </div>

      {error && (
        <Notice message={errorMessage(error)}>
          <Button onClick={() => load()}>Try again</Button>
        </Notice>
      )}

      {!error && items === null && (
        <div className="lib-grid" aria-busy="true" aria-label="Loading your lectures">
          {[0, 1, 2].map((i) => <div key={i} className="skeleton" />)}
        </div>
      )}

      {items && items.length === 0 && (
        <EmptyState art="listening" kind="present" title="No lectures yet" actions={<Link className="btn btn--kind" href="/studio"><Glyph name="upload" />Upload a lecture</Link>}>
          Upload a lecture in the studio. It shows up here while it is turned into text, and stays until you delete it.
        </EmptyState>
      )}

      {items && items.length > 0 && (
        <ul className="lib-grid">
          {items.map((l, i) => <Card key={l.id} lecture={l} index={i} onDeleted={(id) => setItems((cur) => cur && cur.filter((x) => x.id !== id))} />)}
        </ul>
      )}
    </main>
  );
}
