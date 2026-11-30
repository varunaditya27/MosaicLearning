"""Study material from a lecture transcript (contracts/openapi/ai-service.yaml, /generate/lecture-materials).

The curriculum step reads the transcript in pieces, matches each piece to textbook concepts and keeps the concepts the
lecture returns to most; their passages ground the material. Then each requested format is written and reviewed like
material about one concept. A revision keeps the concepts of the version it revises, so the grounding stays the same.
"""

from __future__ import annotations

import asyncio
import json
from collections import defaultdict

from app.agents.material_agent import citations_of, write_reviewed
from app.generate.stream import Emit
from app.llm.gemini import Gemini
from app.prompts.material import lecture_prompt, lecture_system
from app.retrieval.interface import Retriever

PIECE_WORDS = 120  # about a minute of speech: one idea, usually
MAX_PIECES = 16  # a long lecture is sampled evenly, so matching stays quick
MAX_CONCEPTS = 6
PASSAGES_PER_CONCEPT = 3
# The writer sees this much of the transcript (about 15,000 words); the reviewer a shorter excerpt.
LECTURE_CHARS = 90_000
REVIEW_CHARS = 8_000


def pieces(text: str) -> list[str]:
    words = text.split()
    chunks = [" ".join(words[i:i + PIECE_WORDS]) for i in range(0, len(words), PIECE_WORDS)]
    if len(chunks) <= MAX_PIECES:
        return chunks
    step = len(chunks) / MAX_PIECES
    return [chunks[int(i * step)] for i in range(MAX_PIECES)]


class LectureAgent:
    def __init__(self, retriever: Retriever, llm: Gemini) -> None:
        self.retriever, self.llm = retriever, llm

    async def _concepts(self, transcript: str, grade: int, subject: str) -> list[dict]:
        results = await asyncio.gather(*(self.retriever.find_concepts(p, grade, subject, 5) for p in pieces(transcript)))
        totals: dict[str, float] = defaultdict(float)
        found: dict[str, dict] = {}
        for matches in results:
            for m in matches:
                totals[m.concept.id] += m.score
                found[m.concept.id] = m.concept.model_dump()
        best = sorted(totals, key=totals.get, reverse=True)[:MAX_CONCEPTS]
        return [found[cid] for cid in best]

    async def _known(self, concept_ids: list[str], grade: int) -> list[dict]:
        contexts = await asyncio.gather(*(self.retriever.curriculum_context(cid, grade) for cid in concept_ids))
        return [c.concept.model_dump() for c in contexts]

    async def run(self, body: dict, emit: Emit) -> dict:
        transcript, grade, language = body["transcript_text"], body["grade"], body["output_language"]
        revision = body.get("revision")
        emit({"event": "curriculum.started"})
        if revision and revision.get("concept_ids"):
            concepts = await self._known(revision["concept_ids"], grade)
        else:
            concepts = await self._concepts(transcript, grade, body["subject"])
        found = await asyncio.gather(*(
            self.retriever.passages(f"{c['name']}: {c.get('definition') or ''}", [c["id"]], language, PASSAGES_PER_CONCEPT)
            for c in concepts))
        passages, seen = [], set()
        for group in found:
            for p in group:
                if p.chunk_id not in seen:
                    seen.add(p.chunk_id)
                    passages.append(p.model_dump())
        emit({"event": "curriculum.done"})

        lecture = transcript[:LECTURE_CHARS]
        sources = passages + [{"text": "What the teacher said in the lecture:\n" + transcript[:REVIEW_CHARS]}]
        previous = json.dumps(revision["previous_body"], ensure_ascii=False) if revision else None
        materials = []
        for index, fmt in enumerate(body["formats"]):
            draft, checked, attempts = await write_reviewed(
                self.llm, fmt, grade, language, 5, emit, f"{fmt} from a grade {grade} lecture",
                lambda feedback: lecture_prompt(lecture, concepts, passages, previous, feedback),
                sources, [revision["feedback"]] if revision else [], index=index,
                system_prompt=lecture_system(fmt, grade, language, 5))
            materials.append({
                "format": fmt, "output_language": language, "grounded": bool(passages),
                "concept_ids": [c["id"] for c in concepts] if passages else [],
                "citations": citations_of(passages), "review": checked.block(attempts), "body": draft,
            })
        return {"materials": materials}
