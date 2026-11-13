"use client";

import { useState } from "react";
import { api, errorMessage, type Lecture, type Segment, type Transcript } from "@/lib/api";
import { percent, timestamp } from "@/lib/format";
import { Alert, Badge, Button, Card, cx, inputClass, Spinner } from "../ui";

const SPEAKER_TONE = { teacher: "accent", student: "blue", background: "neutral" } as const;

function SegmentRow({ s, noisy }: { s: Segment; noisy?: "low" | "medium" | "high" }) {
  return (
    <li className="grid grid-cols-[52px_1fr] gap-3 px-5 py-3 sm:grid-cols-[52px_84px_1fr]">
      <span className="pt-0.5 font-mono text-xs tabular-nums text-muted">{timestamp(s.start_time_ms)}</span>
      <span className="hidden pt-0.5 sm:block">
        {s.speaker ? <Badge tone={SPEAKER_TONE[s.speaker]}>{s.speaker}</Badge> : <span className="text-xs text-muted">—</span>}
      </span>
      <p className={cx("col-span-2 text-sm leading-relaxed sm:col-span-1", noisy && "decoration-amber-500/70 decoration-wavy underline-offset-4", noisy === "high" && "underline")}>
        {s.speaker && <span className="mr-2 sm:hidden"><Badge tone={SPEAKER_TONE[s.speaker]}>{s.speaker}</Badge></span>}
        {s.text}
        {noisy && <span className="ml-2 align-middle"><Badge tone="amber">{noisy} noise</Badge></span>}
      </p>
    </li>
  );
}

export function TranscriptPanel({ lecture, transcript, onSaved, editable }: {
  lecture: Lecture; transcript: Transcript | undefined; onSaved: (t: Transcript) => void; editable: boolean;
}) {
  const [tab, setTab] = useState<"segments" | "text">("segments");
  const [draft, setDraft] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!transcript) {
    return <Card title="Transcript"><div className="flex items-center justify-center gap-2 py-12 text-sm text-muted"><Spinner />Loading transcript</div></Card>;
  }

  const original = transcript.original;
  const segments = original?.transcription.segments ?? [];
  const noisy = new Map(original?.metadata.noisy_segments?.map((n) => [n.segment_id, n.severity]) ?? []);
  const showSegments = tab === "segments" && segments.length > 0 && !lecture.transcript_edited;

  const save = async () => {
    if (draft == null) return;
    setSaving(true);
    setError(null);
    try {
      onSaved(await api.putTranscript(lecture.id, draft));
      setDraft(null);
      setTab("text");
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card
      title={<span className="flex items-center gap-2">Transcript {lecture.transcript_edited && <Badge tone="accent">Edited</Badge>}</span>}
      action={
        draft == null ? (
          <div className="flex items-center gap-1">
            {segments.length > 0 && !lecture.transcript_edited && (
              <div className="mr-2 flex rounded-lg bg-surface-2 p-0.5 text-xs">
                {(["segments", "text"] as const).map((t) => (
                  <button key={t} onClick={() => setTab(t)} aria-pressed={tab === t}
                    className={cx("rounded-md px-2.5 py-1 font-medium capitalize", tab === t ? "bg-surface text-ink shadow-sm" : "text-muted")}>
                    {t}
                  </button>
                ))}
              </div>
            )}
            {editable && <Button variant="secondary" className="px-2.5 py-1.5 text-xs" onClick={() => setDraft(transcript.effective_text)}>Edit text</Button>}
          </div>
        ) : null
      }
    >
      {original && (
        <div className="grid grid-cols-3 divide-x divide-line border-b border-line text-center">
          <div className="px-3 py-3"><p className="text-xs text-muted">Quality</p><p className="text-sm font-semibold capitalize">{original.metadata.quality_flag}</p></div>
          <div className="px-3 py-3"><p className="text-xs text-muted">Confidence</p><p className="text-sm font-semibold tabular-nums">{percent(original.metadata.overall_confidence)}</p></div>
          <div className="px-3 py-3"><p className="text-xs text-muted">Speakers</p><p className="text-sm font-semibold tabular-nums">{original.metadata.speakers_detected ?? "—"}</p></div>
        </div>
      )}

      {original?.metadata.quality_flag === "poor" && draft == null && (
        <div className="px-5 pt-4">
          <Alert title="Low transcription quality">Read through the text and fix mistakes before generating; errors here carry into every material.</Alert>
        </div>
      )}

      {draft != null ? (
        <div className="space-y-3 p-5">
          <textarea className={cx(inputClass, "min-h-[320px] font-[inherit] leading-relaxed")} value={draft}
            onChange={(e) => setDraft(e.target.value)} aria-label="Transcript text" />
          <p className="text-xs text-muted">The original transcript is kept. Generation uses your edited text. {draft.length.toLocaleString()} characters.</p>
          {error && <Alert tone="red" title="Could not save">{error}</Alert>}
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => { setDraft(null); setError(null); }}>Cancel</Button>
            <Button onClick={save} disabled={saving || !draft.trim()}>{saving ? <><Spinner />Saving</> : "Save transcript"}</Button>
          </div>
        </div>
      ) : showSegments ? (
        <>
          <ul className="max-h-[520px] divide-y divide-line overflow-y-auto">
            {segments.map((s) => <SegmentRow key={s.id} s={s} noisy={noisy.get(s.id)} />)}
          </ul>
          <p className="border-t border-line px-5 py-2.5 text-xs text-muted">
            Speaker labels are a heuristic hint (the most talkative speaker is labelled teacher), not certain. They are not sent to generation.
          </p>
        </>
      ) : (
        <div className="max-h-[520px] overflow-y-auto whitespace-pre-wrap px-5 py-4 text-sm leading-relaxed">{transcript.effective_text}</div>
      )}
    </Card>
  );
}
