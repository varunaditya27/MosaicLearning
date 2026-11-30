import type { Schemas } from "@/lib/api/client";
import type { Material } from "@/lib/api/engine";

/**
 * The backend's material (contracts/schemas/generated-content.json) as the Reader draws it. The shapes match, because
 * the contract's text, quiz and slides bodies are what the studio generates; only the type differs.
 * Returns null for `answer`, which is a chat reply and not a reading material.
 */
export function toMaterial(m: Schemas["material"]): Material | null {
  const base = { output_language: m.output_language, grounded: m.grounded, review: m.review, citations: m.citations };
  switch (m.format) {
    case "explanation":
    case "notes":
      return { ...base, format: m.format, body: m.body as Schemas["text_body"] };
    case "quiz":
      return { ...base, format: "quiz", body: m.body as Schemas["quiz_body"] };
    case "slides":
      return { ...base, format: "slides", body: m.body as Schemas["slides_body"] };
    default:
      return null;
  }
}
