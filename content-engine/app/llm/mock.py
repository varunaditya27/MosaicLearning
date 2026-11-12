from __future__ import annotations

import json
from typing import Any

from app.errors import AppError
from app.llm.base import BadOutput, LLMClient, Retry

_SECTIONS = [
    {"heading": "Evaporation", "body_md": "The Sun heats water in oceans and lakes. It turns into invisible water vapour and rises."},
    {"heading": "Condensation", "body_md": "High in the sky the vapour cools and turns back into tiny drops that form clouds."},
    {"heading": "Precipitation", "body_md": "When the drops grow heavy they fall as rain, snow or hail."},
]

_REPLIES: dict[str, Any] = {
    "TextDraft": {"title": "The Water Cycle", "sections": _SECTIONS},
    "QuizDraft": {"questions": [
        {"type": "mcq", "prompt": "What starts evaporation?", "options": ["The Sun's heat", "The Moon", "Wind only"],
         "answer_index": 0, "answer_bool": False, "answer_text": "", "explanation": "Heat from the Sun turns water into vapour."},
        {"type": "true_false", "prompt": "Clouds form when vapour cools.", "options": [], "answer_index": -1,
         "answer_bool": True, "answer_text": "", "explanation": "Cooling vapour condenses into tiny drops."},
        {"type": "short_answer", "prompt": "Name one form of precipitation.", "options": [], "answer_index": -1,
         "answer_bool": False, "answer_text": "Rain", "explanation": "Rain, snow and hail are all precipitation."},
    ]},
    "SlidesDraft": {"deck_title": "The Water Cycle", "slides": [
        {"title": f"Step {i}: {name}", "key_points": [f"{name} is part of the cycle", "Water keeps moving, it is never used up"],
         "explanation": f"{name} is one stage in the journey of water between sea, sky and land.",
         "example": "A puddle that dries in the sun is evaporation at work." if i % 3 == 1 else "",
         "question": f"What happens during {name.lower()}?" if i % 3 != 0 else "",
         "answer": f"{name} is a stage of the water cycle." if i % 3 != 0 else ""}
        for i, name in enumerate(["Evaporation", "Condensation", "Precipitation", "Collection", "Transpiration",
                                  "Clouds", "Rain", "Rivers", "Groundwater", "The Sun", "Seas", "Summary"], start=1)]},
    "ScenePlan": {"title": "The Water Cycle", "scenes": [
        {"heading": "Water on the move", "narration": "Water on Earth is always moving. This journey is called the water cycle.",
         "kind": "bullets", "items": ["Water moves between sea, sky and land", "The same water is used again and again"],
         "equation": "", "left_title": "", "left_items": [], "right_title": "", "right_items": []},
        {"heading": "Three steps", "narration": "First the Sun makes water rise as vapour. Then it cools into clouds. Finally it falls as rain.",
         "kind": "flow", "items": ["Evaporation", "Condensation", "Precipitation"],
         "equation": "", "left_title": "", "left_items": [], "right_title": "", "right_items": []},
        {"heading": "Energy from the Sun", "narration": "The energy that lifts the water comes from the Sun.",
         "kind": "equation", "items": ["Heat in, vapour out"], "equation": "H_2O(l) \\to H_2O(g)",
         "left_title": "", "left_items": [], "right_title": "", "right_items": []},
        {"heading": "Liquid or vapour", "narration": "Liquid water and water vapour are the same substance in different states.",
         "kind": "compare", "items": [], "equation": "", "left_title": "Liquid", "left_items": ["You can see it", "Flows downhill"],
         "right_title": "Vapour", "right_items": ["Invisible", "Rises when warm"]},
    ]},
    "Digest": {"points": ["Water moves between sea, sky and land", "The sun makes water rise as vapour",
                          "Vapour cools into clouds", "Water falls again as rain"]},
    "ReviewDraft": {"scores": {"curriculum_alignment": 0.9, "factual_accuracy": 0.95, "completeness": 0.85,
                               "age_appropriateness": 0.9, "clarity": 0.9, "language_quality": 0.9}, "issues": []},
}


class MockClient(LLMClient):
    """Offline stand-in that returns fixed, schema-valid water-cycle content. For development and demos."""

    def __init__(self) -> None:
        super().__init__(max_retries=0)

    async def _complete(self, system: str, prompt: str, schema: dict[str, Any], name: str) -> str:
        return json.dumps(_REPLIES[name])

    def _classify(self, exc: Exception) -> Retry | AppError | BadOutput | None:
        return None
