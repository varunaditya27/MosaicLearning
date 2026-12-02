<div align="center">

# Contract changelog

One line per contract change after the freeze.

</div>

One line per change after the freeze (`contracts-v1.0.0`), with the PR link. Format: `date - spec - change - PR`.

No entries yet: the contracts are still `1.0.0-draft`. Draft changes made before the freeze: the slides body now uses the studio's shape (P19), and `POST /teacher/submissions` was added (P20). Decision 3.15 (Gemini replaces Groq) changes no endpoint, field or error code, so it needs no contract change.

2026-11-15 - backend.yaml, generated-content.json - added `GET /content/{content_id}/pdf` and an optional `pdf_url` on the slides body (P22) - no PR (direct, requested by the project owner)
2026-11-15 - backend.yaml - `submitMaterials` no longer takes `source`; it is read from the job (P23) - no PR (direct, requested by the project owner)
2026-11-15 - backend.yaml - review status `draft`; `submitMaterials` is repeatable (200); added `sendSubmission` and `discardSubmission` (P24) - no PR (direct, requested by the project owner)
2026-11-15 - backend.yaml - added `saveQuizAttempt`, `listMyQuizAttempts` and `listClassQuizAttempts` (P25) - no PR (direct, requested by the project owner)
2026-11-17 - generated-content.json - added optional `layout` and `visual` on each slide of the slides body, later with timeline, table and terms layouts and facts and watch_out keys (P26) - no PR (direct, requested by the project owner)
2026-11-29 - backend.yaml - `TeacherConversation.student_label` replaced by `student_name`; class chats are shown to the teacher with the student's name (P27) - no PR (direct, requested by the project owner)
2026-11-29 - backend.yaml - optional `speakers_detected`, `generation_job_id` and `results_save_failed` on `Lecture`, optional `speaker_detection` on the lecture upload (P29) - no PR (direct, requested by the project owner)
2026-11-29 - backend.yaml - `logout` now ends every session of the person, not only the cookies in this browser; no field or code changes (P30) - no PR (direct, requested by the project owner)
2026-11-29 - backend.yaml - server-side sessions: one `mosaic_session` cookie, `refresh` and the `mosaic_refresh` cookie removed, `logoutAll` added, `login` can answer 401 and 429 `rate_limited` (P31) - no PR (direct, requested by the project owner)
2026-12-02 - backend.yaml, ai-service.yaml - `allow_ungrounded` defaults to true on `postMessage`; the AI service declines non-science questions and does not call an answer grounded unless its cited passages exist (P32) - no PR (direct, requested by the project owner)
2026-12-02 - ai-service.yaml - `health` reports `neo4j` and `chroma` and answers 503 `degraded` when one is down (P33) - no PR (direct, requested by the project owner)
