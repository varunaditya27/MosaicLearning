import type { Schemas } from "@/lib/api/client";
import type { Material } from "@/lib/api/engine";

/**
 * The backend's material (contracts/schemas/generated-content.json) in the shape the Reader draws.
 * Contract slides carry only a title, bullets and speaker notes; speaker notes are for the teacher and are not shown to students.
 * Returns null for `answer`, which is a chat reply and not a reading material.
 */
export function toMaterial(m: Schemas["material"], title: string): Material | null {
  const base = { output_language: m.output_language, grounded: m.grounded, review: m.review };
  switch (m.format) {
    case "explanation":
    case "notes":
      return { ...base, format: m.format, body: m.body as Schemas["text_body"] };
    case "quiz":
      return { ...base, format: "quiz", body: m.body as Schemas["quiz_body"] };
    case "slides": {
      const { slides } = m.body as Schemas["slides_body"];
      return { ...base, format: "slides", body: { deck_title: title, slides: slides.map((s) => ({ title: s.title, bullets: s.bullets, explanation: "", example: "", question: "", answer: "" })) } };
    }
    default:
      return null;
  }
}
