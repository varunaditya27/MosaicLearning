"""Questions in Hindi, Kannada, Telugu or Tamil are translated to English before they are embedded: measured on
data/eval, this finds the right chapter far more often than embedding them as they are, and it keeps off-topic
questions below the relevance threshold. The model is IndicTrans2 (AI4Bharat, MIT licence), run locally."""

from __future__ import annotations

import re
import threading

import torch
from IndicTransToolkit.processor import IndicProcessor
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

# One script per supported language, so the language is known even where the interface does not pass it.
SCRIPTS = {"hin_Deva": r"[ऀ-ॿ]", "kan_Knda": r"[ಀ-೿]", "tel_Telu": r"[ఀ-౿]", "tam_Taml": r"[஀-௿]"}
SENTENCES = re.compile(r"(?<=[.?!।|])\s+")
MAX_SENTENCES = 48  # a long lecture excerpt keeps its first 48 sentences; enough to tell what it is about


def script_of(text: str) -> str | None:
    """The IndicTrans2 code of the Indian script most of the letters are in, or None for English and other text."""
    counts = {code: len(re.findall(pattern, text)) for code, pattern in SCRIPTS.items()}
    code, n = max(counts.items(), key=lambda kv: kv[1])
    letters = len(re.findall(r"[^\W\d_]", text))
    return code if letters and n / letters > 0.3 else None


class Translator:
    def __init__(self, model_name: str, revision: str) -> None:
        # trust_remote_code runs the model's own Python code from its repository; pinning the revision fixes that code.
        self.tokenizer = AutoTokenizer.from_pretrained(model_name, revision=revision, trust_remote_code=True)

        def load(cuda: bool) -> None:
            self.device = "cuda" if cuda else "cpu"
            self.model = AutoModelForSeq2SeqLM.from_pretrained(
                model_name, revision=revision, trust_remote_code=True, dtype=torch.float16 if cuda else torch.float32,
            ).to(self.device).eval()

        try:
            load(torch.cuda.is_available())
        except torch.OutOfMemoryError:
            # The card is shared with the speech models; slower on the processor beats not starting.
            torch.cuda.empty_cache()
            load(False)
        self.processor = IndicProcessor(inference=True)
        self.lock = threading.Lock()

    def to_english(self, text: str) -> str:
        source = script_of(text)
        if source is None:
            return text
        sentences = [s for s in SENTENCES.split(text.strip()) if s][:MAX_SENTENCES]
        batch = self.processor.preprocess_batch(sentences, src_lang=source, tgt_lang="eng_Latn")
        with self.lock:
            inputs = self.tokenizer(batch, truncation=True, padding="longest", return_tensors="pt", return_attention_mask=True).to(self.device)
            with torch.no_grad():
                # use_cache=False: the model's code predates the cache objects of transformers 4.4x and fails with them.
                out = self.model.generate(**inputs, use_cache=False, min_length=0, max_length=256, num_beams=5)
            decoded = self.tokenizer.batch_decode(out, skip_special_tokens=True, clean_up_tokenization_spaces=True)
        return " ".join(self.processor.postprocess_batch(decoded, lang="eng_Latn"))
