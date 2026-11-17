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
    "NotesDraft": {"title": "The Water Cycle", "sections": [
        {"heading": "Key terms", "body_md": "- **Evaporation**: liquid water turning into vapour\n- **Condensation**: vapour cooling into drops\n- **Precipitation**: water falling as rain, snow or hail"},
        {"heading": "Evaporation", "body_md": "- The Sun heats water in oceans and lakes\n- Water becomes invisible vapour and rises"},
        {"heading": "Condensation", "body_md": "- Vapour cools high in the sky\n- Tiny drops gather into clouds"},
        {"heading": "Remember", "body_md": "- The Sun drives the water cycle\n- Water changes form but is never used up\n- Rain, snow and hail are all precipitation"},
    ]},
    "ExplanationDraft": {"title": "The Water Cycle", "sections": [
        {"heading": "The big idea", "body_md": "Water never stays in one place. It travels between the sea, the sky and the land in a loop that has no start and no end, and this loop is the reason rivers keep flowing, clouds keep forming and rain keeps falling on every continent."},
        {"heading": "How water rises", "body_md": "The Sun warms the surface of oceans and lakes, so the water at the top gains energy and turns into invisible vapour. Because vapour is lighter than the air around it, it rises high above the ground."},
        {"heading": "How water comes back", "body_md": "High up it is cold, so the vapour loses energy and turns back into tiny drops that form clouds. When the drops grow heavy, they fall as rain, snow or hail, and the water flows back to the sea."},
        {"heading": "Think of it like this", "body_md": "> A pot of soup with a lid: steam rises, touches the cold lid and drips back down.\n\nThe comparison stops at size: the real cycle is powered by the Sun and spans the whole planet."},
        {"heading": "A worked example", "body_md": "1. A puddle sits in the sunshine.\n2. The Sun warms the water and it evaporates.\n3. The vapour rises and cools into a cloud.\n4. The cloud drops rain and the puddle fills again."},
        {"heading": "Common mistakes", "body_md": "- Clouds are not smoke: they are tiny drops of liquid water.\n- Water is not used up: it only changes form and place."},
        {"heading": "In one sentence", "body_md": "The Sun keeps water moving in a loop of evaporation, condensation and precipitation."},
    ]},
    "QuizDraft": {"questions": [
        {"type": "mcq", "prompt": "What starts evaporation?", "options": ["The Sun's heat", "The Moon", "Wind only"],
         "answer_index": 0, "answer_bool": False, "answer_text": "", "explanation": "Heat from the Sun turns water into vapour."},
        {"type": "true_false", "prompt": "Clouds form when vapour cools.", "options": [], "answer_index": -1,
         "answer_bool": True, "answer_text": "", "explanation": "Cooling vapour condenses into tiny drops."},
        {"type": "short_answer", "prompt": "Name one form of precipitation.", "options": [], "answer_index": -1,
         "answer_bool": False, "answer_text": "Rain", "explanation": "Rain, snow and hail are all precipitation."},
    ]},
    "SlidesDraft": {"deck_title": "The Water Cycle", "slides": [
        {"kind": "claim", "title": "Water never stops moving", "line": "By the end you can follow one drop of water all the way round.", "icon": "droplet"},
        {"kind": "terms", "title": "Four words run the whole loop", "terms": [
            {"term": "Evaporation", "meaning": "liquid turning into vapour"}, {"term": "Condensation", "meaning": "vapour turning into drops"},
            {"term": "Precipitation", "meaning": "water falling from clouds"}, {"term": "Collection", "meaning": "water gathering again"}]},
        {"kind": "flow", "title": "A drop travels in four steps", "steps": ["Evaporation", "Condensation", "Precipitation", "Collection"],
         "takeaway": "The Sun powers every step of the loop.",
         "facts": ["Oceans give most of the vapour", "Clouds are drops, not vapour", "Rain, snow and hail all count"], "watch_out": "Water is never used up, it only moves."},
        {"kind": "check", "title": "Check: the order", "question": "Which step comes straight after condensation?", "answer": "Precipitation: the drops grow heavy and fall."},
        {"kind": "compare", "title": "Liquid and vapour are one substance", "left_title": "Liquid water", "left_items": ["You can see it", "Flows downhill"],
         "right_title": "Water vapour", "right_items": ["Invisible", "Rises when warm"], "takeaway": "Only the state changes, never the water itself.",
         "facts": ["Both are H2O", "Vapour is lighter than air", "Boiling is fast evaporation"], "watch_out": "The white puff above a kettle is drops, not vapour."},
        {"kind": "diagram", "title": "Water waits in four places", "center": "Earth's water", "parts": ["Oceans", "Rivers", "Clouds", "Groundwater"],
         "takeaway": "Most of it rests in the oceans.", "facts": ["Oceans hold about 97% of it", "Groundwater can wait for years"], "watch_out": ""},
        {"kind": "example", "title": "A puddle dries in the sun", "given": ["A puddle holds 2 litres", "It loses 0.5 litres an hour"],
         "steps": ["Divide the water by the loss each hour", "2 litres / 0.5 litres per hour"], "result": "It is gone in 4 hours",
         "watch_out": "Check the units match before dividing."},
        {"kind": "timeline", "title": "One drop's day out", "events": [{"when": "Morning", "what": "Sun warms the sea"}, {"when": "Midday", "what": "Vapour rises and cools"},
         {"when": "Afternoon", "what": "A cloud forms"}, {"when": "Night", "what": "Rain falls on the hills"}], "takeaway": "The loop can take hours or thousands of years.",
         "facts": ["Cold air holds less vapour", "Hills push clouds upward"], "watch_out": ""},
        {"kind": "table", "title": "Three states of the same water", "columns": ["State", "Shape", "Example"],
         "rows": [["Solid", "Fixed", "Ice"], ["Liquid", "Takes the container", "Rain"], ["Gas", "Fills the space", "Vapour"]],
         "takeaway": "Heat moves water between the three states.", "watch_out": "Ice floats because it is less dense than liquid water."},
        {"kind": "formula", "title": "Rainfall is a depth of water", "formula": "depth = volume / area",
         "legend": [{"symbol": "depth", "meaning": "rain in mm"}, {"symbol": "volume", "meaning": "water in litres"}, {"symbol": "area", "meaning": "ground in square metres"}],
         "takeaway": "One litre on one square metre is 1 mm of rain.", "facts": ["Rain gauges measure depth", "Units must match"], "watch_out": "Do not mix litres with square centimetres."},
        {"kind": "check", "title": "Check: where is the water", "question": "Where does most of Earth's water wait?", "answer": "In the oceans."},
        {"kind": "claim", "title": "You can now explain the loop", "line": "Name each step, say what drives it, and say where the water waits.", "icon": "none"},
    ]},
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
