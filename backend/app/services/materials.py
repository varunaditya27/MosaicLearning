from __future__ import annotations

TEXT_FORMATS = ("explanation", "notes", "quiz", "slides")


def clean(material: dict) -> dict:
    """The stored material. A slides PDF link points at the generation service's temporary files, so it is dropped."""
    if material["format"] == "slides":
        material["body"].pop("pdf_url", None)
    return material


def title_of(material: dict) -> str | None:
    body = material["body"]
    return body.get("deck_title") or body.get("title")
