"""The multilingual embedding model. Ingestion and search must use the same model and the same instructions, so both
go through this module."""

from __future__ import annotations

import threading

import torch
from sentence_transformers import SentenceTransformer

# Qwen3-Embedding takes a one-sentence English task for queries and none for documents (model card).
PASSAGE_TASK = "Given a student's question, in any language, retrieve the textbook passages that answer it"
CONCEPT_TASK = "Given a student's question or a lecture excerpt, in any language, retrieve the curriculum concepts it is about"


class Embedder:
    def __init__(self, model_name: str) -> None:
        cuda = torch.cuda.is_available()
        self.model = SentenceTransformer(
            model_name,
            device="cuda" if cuda else "cpu",
            model_kwargs={"dtype": torch.float16} if cuda else {},
            processor_kwargs={"padding_side": "left"},
        )
        # One model shared by every request thread; the GPU runs one batch at a time anyway.
        self.lock = threading.Lock()

    def documents(self, texts: list[str]) -> list[list[float]]:
        with self.lock:
            return self.model.encode(texts, batch_size=16, normalize_embeddings=True).tolist()

    def query(self, text: str, task: str) -> list[float]:
        with self.lock:
            return self.model.encode([text], prompt=f"Instruct: {task}\nQuery:", normalize_embeddings=True)[0].tolist()
