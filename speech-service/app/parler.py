"""Indic Parler-TTS. torch and parler_tts are imported here only, so the rest of the service and its tests need neither."""
from __future__ import annotations

import gc

import numpy as np

from app.text import DESCRIPTION


class ParlerModel:
    def __init__(self, repo: str) -> None:
        import torch
        from parler_tts import ParlerTTSForConditionalGeneration
        from transformers import AutoTokenizer

        self._torch = torch
        self._device = "cuda:0" if torch.cuda.is_available() else "cpu"
        # Half precision on the graphics card (2.4 GB); the processor is slow in it, so it keeps full precision.
        dtype = torch.bfloat16 if self._device.startswith("cuda") else torch.float32
        self._model = ParlerTTSForConditionalGeneration.from_pretrained(repo, torch_dtype=dtype).to(self._device)
        self._tok = AutoTokenizer.from_pretrained(repo)
        self._description_tok = AutoTokenizer.from_pretrained(self._model.config.text_encoder._name_or_path)
        self.rate: int = self._model.config.sampling_rate

    def sentence(self, speaker: str, text: str) -> np.ndarray:
        torch = self._torch
        description = self._description_tok(DESCRIPTION.format(speaker=speaker), return_tensors="pt").to(self._device)
        prompt = self._tok(text, return_tensors="pt").to(self._device)
        torch.manual_seed(0)  # the same voice for every sentence of a video
        with torch.no_grad():
            audio = self._model.generate(input_ids=description.input_ids, attention_mask=description.attention_mask,
                                         prompt_input_ids=prompt.input_ids, prompt_attention_mask=prompt.attention_mask)
        return audio.float().cpu().numpy().squeeze()

    def close(self) -> None:
        del self._model
        gc.collect()
        if self._device.startswith("cuda"):
            self._torch.cuda.empty_cache()
