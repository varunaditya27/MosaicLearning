"use client";

import { useCallback, useRef, useState } from "react";
import { Masthead } from "@/components/layout/Masthead";
import { AppNav } from "@/components/layout/AppNav";
import { LectureAudio } from "@/features/lectures/LectureAudio";
import { RequestForm } from "./RequestForm";
import { Edition } from "./Edition";
import { useJobRunner } from "./useJobRunner";
import { asApiError, saveLectureTranscript, type Format, type Lecture, type LectureTranscript } from "@/lib/api/engine";
import { errorMessage } from "@/lib/copy";
import { setLectureUrl } from "@/lib/url";

const DEFAULT_FORMATS: Format[] = ["notes", "quiz", "slides"];

/** The working tool: the request form on the left, the results on the right. */
export function Studio() {
  const [selected, setSelected] = useState<Format[]>(DEFAULT_FORMATS);
  const [lecture, setLecture] = useState<Lecture | null>(null);
  const [transcript, setTranscript] = useState("");
  const [savedText, setSavedText] = useState("");
  const [savingTranscript, setSavingTranscript] = useState(false);
  const [transcriptMessage, setTranscriptMessage] = useState<string | null>(null);
  const [lectureRefresh, setLectureRefresh] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [loadingLecture, setLoadingLecture] = useState(false);
  const edited = useRef(false);
  const run = useJobRunner();
  const busy = run.submitting || run.running;

  const ready = useCallback((item: Lecture, text: LectureTranscript) => {
    setLecture(item);
    if (!edited.current) setTranscript(text.effective_text);
    setSavedText(text.effective_text);
    setLoadingLecture(false);
  }, []);
  const updateLecture = useCallback((item: Lecture) => setLecture(item), []);

  function selectLecture(item: Lecture | null) {
    if (item?.id !== lecture?.id) run.reset();
    setLectureUrl(item?.id ?? null);
    edited.current = false;
    setLecture(item);
    setLoadingLecture(item !== null);
    setTranscript("");
    setSavedText("");
    setTranscriptMessage(null);
  }

  async function saveTranscript() {
    if (!lecture) return;
    setSavingTranscript(true);
    setTranscriptMessage(null);
    try {
      const result = await saveLectureTranscript(lecture.id, transcript);
      edited.current = false;
      setSavedText(result.effective_text);
      setTranscriptMessage("Transcript saved.");
      setLoadingLecture(true);
      setLectureRefresh((key) => key + 1);
    } catch (e) {
      setTranscriptMessage(errorMessage(asApiError(e)));
    } finally {
      setSavingTranscript(false);
    }
  }

  return (
    <>
      <Masthead byline="See how it all fits together."><AppNav /></Masthead>
      <main className="container layout">
        <section className="desk" aria-labelledby="desk-title">
          <h1 id="desk-title">Turn a lecture into study material</h1>
          <LectureAudio disabled={busy} canChange={() => !transcript.trim() || transcript === savedText ||
            window.confirm("Discard unsaved transcript changes?")} onSelect={selectLecture} onUpdate={updateLecture}
            onReady={ready} onViewJob={run.resume} refreshKey={lectureRefresh} onUploadingChange={setUploading} onLoadingChange={setLoadingLecture}
            currentJobId={run.lastLecture === lecture?.id ? run.job?.job_id ?? null : null} />
          <RequestForm
            health={run.health}
            busy={busy || uploading || loadingLecture || savingTranscript || lecture?.status === "transcribing"}
            selected={selected}
            onSelect={setSelected}
            onSubmit={(request) => { void run.start(request, lecture?.id ?? null).then((created) => {
              if (created && lecture) { edited.current = false; setSavedText(request.transcript_text); }
            }); }}
            serverError={run.submitError}
            transcript={transcript}
            onTranscriptChange={(text) => { edited.current = true; setTranscript(text); setTranscriptMessage(null); }}
            lectureSelected={lecture !== null}
            onSaveTranscript={() => void saveTranscript()}
            savingTranscript={savingTranscript}
            transcriptMessage={transcriptMessage}
          />
        </section>
        <Edition run={run} selected={selected} />
      </main>
    </>
  );
}
