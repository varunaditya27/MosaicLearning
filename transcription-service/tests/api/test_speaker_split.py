"""End to end through the API: a student's answer that Whisper merged with the teacher's reply keeps
its `student` label (fictional words; fake engine and diarizer, no real audio)."""

from __future__ import annotations

from app.engines.base import AsrOutput, RawSegment, Word
from app.pipeline.align import Turn
from tests.conftest import assert_valid, submit_body, wait_for


def _words(spec: str, start: int, step: int) -> list[Word]:
    return [Word(" " + t, start + i * step, start + (i + 1) * step) for i, t in enumerate(spec.split())]


class MergedAnswerEngine:
    """Teacher asks (0-2.4 s); the student answers (2.4-4.8 s) and Whisper runs the teacher's stretched
    "yes." (4.8-5.9 s) into the same sentence; the teacher goes on (5.9-8 s)."""

    name = "faster-whisper"

    def load(self) -> None:
        pass

    def transcribe(self, wav_path, language, duration_s, on_progress, cancel) -> AsrOutput:
        q = _words("what did you do then?", 0, 480)
        rest = _words("I checked the expiry date", 2400, 480) + [Word(" yes.", 4800, 5900)]
        rest += _words("Great example thank you.", 5900, 525)
        on_progress(1.0, "Transcribing 1 of 1 min")
        return AsrOutput([
            RawSegment(" what did you do then?", 0, 2400, 0.9, q),
            RawSegment(" I checked the expiry date yes. Great example thank you.", 2400, 8000, 0.9, rest),
        ], [language])


class TeacherStudentDiarizer:
    def load(self) -> None:
        pass

    def diarize(self, wav_path, cancel) -> list[Turn]:
        return [Turn(0, 2400, "SPEAKER_00"), Turn(2400, 4800, "SPEAKER_01"), Turn(4800, 8000, "SPEAKER_00")]


def test_merged_student_answer_keeps_student_label(make_client):
    client = make_client({"faster-whisper": MergedAnswerEngine, "pyannote": TeacherStudentDiarizer})
    job_id = client.post("/api/v1/transcribe", json=submit_body()).json()["job_id"]
    assert wait_for(client, job_id)["status"] == "completed"

    result = client.get(f"/api/v1/transcribe/{job_id}/result").json()
    assert_valid("transcript", result)
    segs = result["transcription"]["segments"]
    assert [(s["id"], s["text"], s["speaker"]) for s in segs] == [
        (1, "what did you do then?", "teacher"),
        (2, "I checked the expiry date", "student"),
        (3, "yes. Great example thank you.", "teacher"),
    ]
    assert (segs[1]["start_time_ms"], segs[1]["end_time_ms"]) == (2400, 4800)
    assert result["metadata"]["speakers_detected"] == 2
    assert result["transcription"]["full_text"] == (
        "what did you do then? I checked the expiry date yes. Great example thank you."
    )
