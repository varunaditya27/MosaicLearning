import type { ReactNode } from "react";
import type { Lecture, Speaker, Transcript } from "@/lib/api";
import { duration, percent } from "@/lib/format";
import { Avatar, Badge, Card } from "../ui";

function Row({ icon, children }: { icon: string; children: ReactNode }) {
  return (
    <li className="flex items-center gap-3 text-[15px]">
      <svg viewBox="0 0 24 24" className="size-[18px] shrink-0 text-[#9aa3b2]" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden>
        <path d={icon} strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      {children}
    </li>
  );
}

const ROLE: Record<Speaker | "unlabelled", { name: string; tone: "green" | "amber" | "blue" | "neutral"; note: string }> = {
  teacher: { name: "Teacher", tone: "green", note: "Most speaking time" },
  student: { name: "Students", tone: "amber", note: "Other speakers" },
  background: { name: "Background", tone: "blue", note: "Low-energy audio" },
  unlabelled: { name: "Unlabelled", tone: "neutral", note: "No speaker match" },
};

export function OverviewTab({ lecture, transcript }: { lecture: Lecture; transcript: Transcript | undefined }) {
  const original = transcript?.original;
  const segments = original?.transcription.segments ?? [];
  const words = (transcript?.effective_text ?? "").trim().split(/\s+/).filter(Boolean).length;

  const talk = new Map<Speaker | "unlabelled", { ms: number; count: number }>();
  for (const s of segments) {
    const key = s.speaker ?? "unlabelled";
    const cur = talk.get(key) ?? { ms: 0, count: 0 };
    talk.set(key, { ms: cur.ms + (s.end_time_ms - s.start_time_ms), count: cur.count + 1 });
  }
  const totalMs = [...talk.values()].reduce((a, b) => a + b.ms, 0) || 1;

  return (
    <Card>
      <div className="px-6 pb-6 pt-6 sm:px-8">
        <h3 className="mb-5 text-[19px] font-semibold">Details</h3>
        <ul className="grid gap-x-10 gap-y-4 sm:grid-cols-2">
          <Row icon="M4 6h16M4 12h16M4 18h10">{segments.length} segments · {words.toLocaleString()} words</Row>
          <Row icon="M12 7v5l3 2M12 21a9 9 0 100-18 9 9 0 000 18z">{duration(lecture.duration_seconds)} of audio</Row>
          <Row icon="M9 3h6v4H9zM5 7h14v14H5z">{original?.metadata.engine ?? lecture.engine ?? "default engine"} · {lecture.model} model</Row>
          <Row icon="M12 15a3 3 0 100-6 3 3 0 000 6zM3 12s3.5-7 9-7 9 7 9 7-3.5 7-9 7-9-7-9-7z">Quality {lecture.quality_flag ?? "—"}, {percent(lecture.overall_confidence)} confidence</Row>
          <Row icon="M17 20h5v-2a4 4 0 00-5-3.9M9 20H2v-2a4 4 0 014-4h3a4 4 0 014 4v2M9 10a3 3 0 100-6 3 3 0 000 6zm8 0a3 3 0 100-6">{(() => { const n = original?.metadata.speakers_detected; return n == null ? "Speaker detection off" : `${n} ${n === 1 ? "speaker" : "speakers"} detected`; })()}</Row>
          <Row icon="M4 20h4L19 9l-4-4L4 16v4z">{lecture.transcript_edited ? "Edited by you · original kept" : "Unedited transcript"}</Row>
        </ul>

        {talk.size > 0 && (
          <>
            <h3 className="mb-4 mt-9 flex items-center gap-2 text-[19px] font-semibold">Speakers</h3>
            <ul className="grid gap-x-10 gap-y-5 sm:grid-cols-2">
              {[...talk.entries()].sort((a, b) => b[1].ms - a[1].ms).map(([key, v]) => {
                const r = ROLE[key];
                return (
                  <li key={key} className="flex items-center gap-3">
                    <Avatar name={r.name} size={46} />
                    <div className="min-w-0">
                      <p className="flex items-center gap-2 text-[16px] font-medium">{r.name} <Badge tone={r.tone}>{Math.round((v.ms / totalMs) * 100)}%</Badge></p>
                      <p className="text-sm text-muted">{v.count} segments · {duration(v.ms / 1000)}</p>
                    </div>
                  </li>
                );
              })}
            </ul>
            <p className="mt-5 text-xs text-muted">Speaker labels are a heuristic hint (the most talkative speaker is labelled teacher), not certain. They are not sent to generation.</p>
          </>
        )}
      </div>
    </Card>
  );
}
