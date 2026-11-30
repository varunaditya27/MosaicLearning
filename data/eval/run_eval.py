"""Measure retrieval on data/eval/questions.json against the loaded ChromaDB, the way the service searches (Indian
languages translated to English first), with no relevance threshold: how often the right chapter is in the top 5 for
each language, and the top passage and concept scores of on-topic and off-topic questions, which is what the
thresholds in app/config.py are chosen from.

    docker compose run --rm ai-service python /data/eval/run_eval.py
"""

from __future__ import annotations

import json
from pathlib import Path
from statistics import median

import chromadb

from app.config import get_settings
from app.retrieval.embedding import CONCEPT_TASK, PASSAGE_TASK, Embedder
from app.retrieval.translate import Translator

K = 5
LANGS = ("en", "hi", "kn", "te", "ta")


def main() -> None:
    settings = get_settings()
    cases = json.loads((Path(__file__).parent / "questions.json").read_text())
    embedder = Embedder(settings.embedding_model)
    translator = Translator(settings.translation_model, settings.translation_revision)
    chroma = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
    passages, concepts = chroma.get_collection("passages"), chroma.get_collection("concepts")

    def top(text: str, collection=passages, task: str = PASSAGE_TASK) -> tuple[list[str], float]:
        vector = embedder.query(translator.to_english(text), task)
        found = collection.query(query_embeddings=[vector], n_results=K, include=["metadatas", "distances"])
        return [m["chapter_id"] for m in found["metadatas"][0]], 1 - found["distances"][0][0]

    def concept_score(text: str) -> float:
        return top(text, concepts, CONCEPT_TASK)[1]

    print(f"{'lang':<5}{'hit@1':>7}{'hit@5':>7}{'median top score':>18}")
    on_scores = []
    for lang in LANGS:
        hits1 = hits5 = 0
        scores = []
        for case in cases["on_topic"]:
            chapters, score = top(case[lang])
            hits1 += chapters[0] == case["chapter_id"]
            hits5 += case["chapter_id"] in chapters
            scores.append(score)
        on_scores += scores
        n = len(cases["on_topic"])
        print(f"{lang:<5}{hits1 / n:>7.0%}{hits5 / n:>7.0%}{median(scores):>18.3f}")

    off = [top(text)[1] for case in cases["off_topic"] for text in case.values()]
    print(f"\npassages, on-topic top scores: min {min(on_scores):.3f}, 10th percentile {sorted(on_scores)[len(on_scores) // 10]:.3f}")
    print(f"passages, off-topic top scores: max {max(off):.3f}, median {median(off):.3f}")
    on_c = sorted(concept_score(case[lang]) for case in cases["on_topic"] for lang in LANGS)
    off_c = [concept_score(text) for case in cases["off_topic"] for text in case.values()]
    print(f"concepts, on-topic top scores: min {on_c[0]:.3f}, 10th percentile {on_c[len(on_c) // 10]:.3f}")
    print(f"concepts, off-topic top scores: max {max(off_c):.3f}, median {median(off_c):.3f}")


if __name__ == "__main__":
    main()
