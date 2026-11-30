"""The multilingual embedding model. Ingestion and search must use the same model and the same instructions, so both
go through this module."""

from __future__ import annotations

import logging
import threading

import torch
from sentence_transformers import SentenceTransformer

# Qwen3-Embedding takes a one-sentence English task for queries and none for documents (model card).
PASSAGE_TASK = "Given a student's question, in any language, retrieve the textbook passages that answer it"
CONCEPT_TASK = "Given a student's question or a lecture excerpt, in any language, retrieve the curriculum concepts it is about"


log = logging.getLogger(__name__)


class Embedder:
    def __init__(self, model_name: str) -> None:
        def load(cuda: bool) -> SentenceTransformer:
            return SentenceTransformer(
                model_name,
                device="cuda" if cuda else "cpu",
                model_kwargs={"dtype": torch.float16} if cuda else {},
                tokenizer_kwargs={"padding_side": "left"},
            )

        try:
            self.model = load(torch.cuda.is_available())
        except torch.OutOfMemoryError:
            # The card is shared with the speech models; slower on the processor beats not starting.
            log.warning("graphics card full, loading the embedding model on the processor")
            torch.cuda.empty_cache()
            self.model = load(False)
        # One model shared by every request thread; the GPU runs one batch at a time anyway.
        self.lock = threading.Lock()

    def documents(self, texts: list[str]) -> list[list[float]]:
        with self.lock:
            return self.model.encode(texts, batch_size=16, normalize_embeddings=True).tolist()

    def query(self, text: str, task: str) -> list[float]:
        with self.lock:
            return self.model.encode([text], prompt=f"Instruct: {task}\nQuery:", normalize_embeddings=True)[0].tolist()
