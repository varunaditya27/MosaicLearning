"""When the graphics card is full the models load on the processor instead of stopping the service."""

import pytest
import torch

from app.retrieval import embedding, translate


class FakeEmbedding:
    devices: list[str] = []

    def __init__(self, name, device, **kwargs):
        self.devices.append(device)
        if device == "cuda":
            raise torch.OutOfMemoryError("CUDA out of memory")


def test_the_embedder_falls_back_to_the_processor(monkeypatch):
    FakeEmbedding.devices = []
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "empty_cache", lambda: None)
    monkeypatch.setattr(embedding, "SentenceTransformer", FakeEmbedding)
    embedding.Embedder("any")
    assert FakeEmbedding.devices == ["cuda", "cpu"]


class FakeModel:
    def __init__(self):
        self.device = None

    def to(self, device):
        self.device = device
        if device == "cuda":
            raise torch.OutOfMemoryError("CUDA out of memory")
        return self

    def eval(self):
        return self


def test_the_translator_falls_back_to_the_processor(monkeypatch):
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "empty_cache", lambda: None)
    monkeypatch.setattr(translate.AutoTokenizer, "from_pretrained", lambda *a, **k: object())
    monkeypatch.setattr(translate.AutoModelForSeq2SeqLM, "from_pretrained", lambda *a, **k: FakeModel())
    monkeypatch.setattr(translate, "IndicProcessor", lambda **k: object())
    translator = translate.Translator("any", "rev")
    assert translator.device == "cpu"
