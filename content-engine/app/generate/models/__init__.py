"""Schemas the LLM fills in (flat, all fields required) and converters to the contract bodies.

Contract bodies: contracts/schemas/generated-content.json ($defs text_body, quiz_body, slides_body).
The code lives in focused modules; this package re-exports the names the rest of the app uses.
"""
from app.generate.models.common import ICON_NAMES, LATEX_COMMANDS, check_latex
from app.generate.models.quiz import QuizDraft
from app.generate.models.review import CRITERIA, Digest, ReviewDraft
from app.generate.models.scenes.base import SceneBase, check_scene, coerce_scene
from app.generate.models.scenes.chemistry import MOLECULES
from app.generate.models.scenes.general import Bullets
from app.generate.models.scenes.maths import GRAPH_DOMAIN
from app.generate.models.scenes.plan import Scene, ScenePlan
from app.generate.models.slides import SlidesDraft
from app.generate.models.text import ExplanationDraft, NotesDraft, TextDraft

__all__ = ["CRITERIA", "ExplanationDraft", "GRAPH_DOMAIN", "ICON_NAMES", "LATEX_COMMANDS", "MOLECULES", "Bullets", "Digest", "NotesDraft", "QuizDraft", "ReviewDraft",
           "Scene", "SceneBase", "ScenePlan", "SlidesDraft", "TextDraft", "check_latex", "check_scene", "coerce_scene"]
