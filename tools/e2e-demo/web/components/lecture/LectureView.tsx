"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, errorMessage, problemMessage, type Lecture, type Materials, type Transcript } from "@/lib/api";
import { duration, percent } from "@/lib/format";
import { usePoll } from "@/hooks/usePoll";
import { IconButton, PageHeader } from "../PageHeader";
import { Alert, Button, Card, cx, inputClass, ProgressBar, Spinner } from "../ui";
import { MaterialsViewer } from "../materials/MaterialsViewer";
import { GenerateCard } from "./GeneratePanel";
import { Hero } from "./Hero";
import { OverviewTab } from "./OverviewTab";
import { TranscriptChart } from "./TranscriptChart";
import { TranscriptPanel } from "./TranscriptPanel";

type Tab = "overview" | "transcript" | "materials";
const moving = (l?: Lecture) => !l || l.status === "transcribing" || l.status === "generating";
const PREVIEW_CHARS = 420;

function PasteFallback({ lecture, onSaved }: { lecture: Lecture; onSaved: () => void }) {
  const [text, setText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      await api.putTranscript(lecture.id, text);
      onSaved();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Card title="Paste a transcript instead">
      <div className="space-y-3 px-6 pb-6 pt-2">
        <textarea className={`${inputClass} min-h-[200px]`} value={text} onChange={(e) => setText(e.target.value)}
          placeholder="Paste the lecture text here to continue without automatic transcription." aria-label="Transcript text" />
        {error && <Alert tone="red" title="Could not save">{error}</Alert>}
        <div className="flex justify-end"><Button onClick={save} disabled={busy || !text.trim()}>{busy ? <><Spinner />Saving</> : "Use this transcript"}</Button></div>
      </div>
    </Card>
  );
}

function Stat({ value, label }: { value: string; label: string }) {
  return (
    <div>
      <p className="text-[19px] font-semibold tabular-nums">{value}</p>
      <p className="text-sm text-muted">{label}</p>
    </div>
  );
}

export function LectureView({ id }: { id: string }) {
  const router = useRouter();
  const lecturePoll = usePoll((s) => api.getLecture(id, s), { active: moving });
  const lecture = lecturePoll.data;
  const hasText = lecture != null && lecture.status !== "transcribing" && lecture.status !== "failed";

  const [transcript, setTranscript] = useState<Transcript>();
  const [materials, setMaterials] = useState<Materials>();
  const [tab, setTab] = useState<Tab>("overview");
  const [materialIndex, setMaterialIndex] = useState(0);
  const [expanded, setExpanded] = useState(false);
  const [copied, setCopied] = useState(false);

  const status = lecture?.status;
  const editedFlag = lecture?.transcript_edited;
  useEffect(() => {
    if (!hasText) return;
    const ctrl = new AbortController();
    api.getTranscript(id, ctrl.signal).then(setTranscript).catch(() => {});
    return () => ctrl.abort();
  }, [id, hasText, editedFlag]);

  const jobId = lecture?.generation?.job_id;
  useEffect(() => {
    if (status !== "ready") return;
    const ctrl = new AbortController();
    api.getMaterials(id, ctrl.signal).then((m) => {
      setMaterials(m);
      setTab("materials");
    }).catch(() => {});
    return () => ctrl.abort();
  }, [id, status, jobId]);

  if (!lecture) {
    if (lecturePoll.error) {
      return (
        <div className="space-y-4">
          <Alert tone="red" title="Could not load this lecture">{errorMessage(lecturePoll.error)}</Alert>
          <Link href="/" className="text-sm font-medium text-accent">Back to lectures</Link>
        </div>
      );
    }
    return <div className="flex items-center justify-center gap-2 py-24 text-sm text-muted"><Spinner />Loading lecture</div>;
  }

  const onDelete = async () => {
    if (!confirm("Delete this lecture? The audio and transcript are removed from the demo.")) return;
    try {
      await api.deleteLecture(id);
      router.push("/");
    } catch { /* stays on the page */ }
  };
  const onCopyLink = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch { /* clipboard blocked */ }
  };
  const refresh = () => lecturePoll.refresh();
  const onStarted = (l: Lecture) => {
    lecturePoll.setData(l);
    lecturePoll.refresh();
  };

  const text = transcript?.effective_text ?? "";
  const segments = transcript?.original?.transcription.segments ?? [];
  const mats = lecture.status === "ready" ? materials?.materials ?? null : null;
  const tabs: { id: Tab; label: string }[] = [
    { id: "overview", label: "Overview" },
    { id: "transcript", label: "Transcript" },
    ...(mats ? [{ id: "materials" as Tab, label: "Materials" }] : []),
  ];

  return (
    <>
      <PageHeader
        crumbs={[{ label: "Workspace", href: "/" }, { label: "Lectures", href: "/" }, { label: lecture.title }]}
        actions={
          <>
            <Button variant="secondary" className="h-11 px-5 text-[15px]" onClick={onCopyLink}>
              <svg viewBox="0 0 24 24" className="size-[18px]" fill="currentColor" aria-hidden><path d="M14 5l7 7-7 7v-4c-5 0-8.5 1.6-11 5 1-5 4-10 11-11V5z" /></svg>
              {copied ? "Copied" : "Share"}
            </Button>
            <IconButton label="Delete lecture" onClick={onDelete}>
              <svg viewBox="0 0 24 24" className="size-5" fill="currentColor" aria-hidden><circle cx="12" cy="5" r="1.8" /><circle cx="12" cy="12" r="1.8" /><circle cx="12" cy="19" r="1.8" /></svg>
            </IconButton>
          </>
        }
      />

      <div className="grid items-start gap-8 xl:grid-cols-[minmax(0,1fr)_400px]">
        {/* Left column */}
        <div className="min-w-0 space-y-8">
          <Hero lecture={lecture} />

          {lecture.status === "transcribing" && (
            <Card title="Transcribing">
              <div className="space-y-3 px-6 pb-6 pt-2">
                <div className="flex items-center justify-between text-sm">
                  <span className="flex items-center gap-2"><Spinner className="text-accent" />{lecture.message ?? (lecture.transcription_status === "queued" || lecture.transcription_status === "submitting" ? "Waiting in the queue" : "Transcribing and detecting speakers")}</span>
                  <span className="tabular-nums text-muted">{lecture.progress}%</span>
                </div>
                <ProgressBar value={lecture.progress} />
                <p className="text-xs text-muted">Runs on CPU, so a long lecture can take a while. You can leave this page; it keeps going.</p>
              </div>
            </Card>
          )}

          {lecture.status === "failed" && (
            <div className="space-y-6">
              <Alert tone="red" title="Transcription failed">{lecture.error ? problemMessage(lecture.error) : "The transcription job did not finish."}</Alert>
              <PasteFallback lecture={lecture} onSaved={refresh} />
            </div>
          )}

          {hasText && (
            <>
              <section>
                <h2 className="mb-3 text-[19px] font-semibold">Transcript summary</h2>
                <p className="max-w-3xl whitespace-pre-wrap text-[16px] leading-[1.75] text-[#4b5466]">
                  {text ? (expanded || text.length <= PREVIEW_CHARS ? text : text.slice(0, PREVIEW_CHARS).trimEnd() + "… ") : "Loading…"}
                  {text.length > PREVIEW_CHARS && (
                    <button onClick={() => setExpanded((e) => !e)} className="ml-1 font-medium text-accent hover:underline">{expanded ? "Show less" : "Read more"}</button>
                  )}
                </p>
              </section>

              <div className="flex flex-wrap gap-2" role="tablist">
                {tabs.map((t) => (
                  <button key={t.id} role="tab" aria-selected={tab === t.id} onClick={() => setTab(t.id)}
                    className={cx("rounded-full px-6 py-2.5 text-[15px] font-medium transition", tab === t.id ? "bg-accent-soft text-accent-text" : "text-[#4b5466] hover:bg-surface-2")}>
                    {t.label}
                  </button>
                ))}
              </div>

              {tab === "overview" && <OverviewTab lecture={lecture} transcript={transcript} />}
              {tab === "transcript" && (
                <TranscriptPanel lecture={lecture} transcript={transcript} onSaved={(t) => { setTranscript(t); refresh(); }}
                  editable={lecture.status !== "generating"} />
              )}
              {tab === "materials" && mats && <MaterialsViewer key={materialIndex} materials={mats} initial={materialIndex} />}
            </>
          )}
        </div>

        {/* Right column */}
        <div className="space-y-6 xl:sticky xl:top-8">
          <Card title="Transcript overview" info="Recognition confidence across the lecture, in equal time slices. Hover a bar for details.">
            <div className="px-6 pb-5 pt-10"><TranscriptChart segments={segments} /></div>
            <div className="grid grid-cols-3 gap-2 border-t border-line px-6 py-5">
              <Stat value={duration(lecture.duration_seconds)} label="Duration" />
              <Stat value={percent(lecture.overall_confidence)} label="Confidence" />
              <Stat value={segments.length ? String(segments.length) : "—"} label="Segments" />
            </div>
          </Card>

          <div className="xl:-mx-3">
            <GenerateCard
              key={lecture.generation?.job_id ?? "first"}
              lecture={lecture}
              materials={mats}
              onStarted={onStarted}
              onOpenMaterial={(i) => { setMaterialIndex(i); setTab("materials"); }}
              onCopyLink={onCopyLink}
              onDelete={onDelete}
            />
          </div>
        </div>
      </div>
    </>
  );
}
