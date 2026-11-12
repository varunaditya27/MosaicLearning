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
        {"kind": "cycle", "heading": "The water cycle", "center": "Water cycle",
         "stages": ["Evaporation", "Condensation", "Precipitation", "Collection"], "icons": ["sun", "cloud", "cloud-rain", "droplet"],
         "narration": "Water on Earth never stops moving. Watch the four stages in order. The sun warms the sea, the vapour rises and cools into clouds, the clouds drop rain, and the rain flows back to where it started. Then the whole journey begins again, over and over, for ever."},
        {"kind": "diagram", "heading": "Where water waits", "center": "Earth", "center_icon": "world",
         "parts": ["Oceans", "Rivers", "Clouds", "Groundwater"], "icons": ["droplet", "droplet", "cloud", "mountain"],
         "narration": "Between those stages the water waits in different places, sometimes for a few days and sometimes for thousands of years. Most of it rests in the oceans. Some flows along rivers, some hangs in clouds as tiny drops, and some soaks deep into the ground."},
        {"kind": "chart", "heading": "An example of rainfall", "style": "bar", "labels": ["June", "July", "August", "September"],
         "values": [120.0, 210.0, 180.0, 90.0], "unit": "mm of rain",
         "narration": "Rain does not fall evenly through the year. In this made-up example, July is the wettest month and September the driest. A chart like this helps a farmer plan when to plant and when to water the crops, and it helps a city plan for floods."},
        {"kind": "equation", "heading": "Heat turns water into vapour", "equation": "H_2O(l) \\to H_2O(g)",
         "captions": ["Liquid water becomes vapour"],
         "narration": "Evaporation is a change of state. Heat from the sun gives water particles enough energy to leave the liquid and spread out as a gas that we cannot see. The formula says exactly that."},
        {"kind": "compare", "heading": "Liquid and vapour", "left_title": "Liquid", "left_items": ["You can see it", "Flows downhill"],
         "right_title": "Vapour", "right_items": ["Invisible", "Rises when warm"],
         "narration": "Liquid water and water vapour are the same substance in two different states. The liquid flows and can be seen. The vapour is a gas that rises when it is warm and turns back to liquid when it cools. You can see this on a cold window, where vapour from the air becomes tiny drops."},
        {"kind": "bullets", "heading": "Remember", "items": ["Water keeps moving", "The sun drives the cycle", "Nothing is used up"],
         "narration": "To recap, water moves in a never ending loop. The sun supplies the energy, and the water is never used up. It only changes its form and its place, again and again. Next time you see a cloud, a river or a puddle, remember that you are looking at one small part of the same great journey."},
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
