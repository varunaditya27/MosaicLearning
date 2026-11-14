import type { Schemas } from "@/lib/api/client";
import type { Kind } from "@/lib/copy";

/** The colour and name of each kind of material, as in the studio. */
export const FORMAT: Record<Schemas["Format"], { label: string; kind: Kind }> = {
  notes: { label: "Notes", kind: "read" },
  explanation: { label: "Explanation", kind: "read" },
  quiz: { label: "Quiz", kind: "practice" },
  slides: { label: "Slides", kind: "present" },
  answer: { label: "Answer", kind: "read" },
};

export const shortDate = (iso: string) => new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
