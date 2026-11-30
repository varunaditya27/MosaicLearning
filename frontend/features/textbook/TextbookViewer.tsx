"use client";

import { useCallback } from "react";
import { PdfViewer } from "@/components/ui/PdfViewer";
import { Failed } from "@/components/ui/Failed";
import { useAsync } from "@/hooks/useAsync";
import { backend, call } from "@/lib/api/client";

/** "141-142" and "145" become [141, 142, 145]: the printed pages a citation names. */
export const printedPages = (ranges: string[]) => ranges.flatMap((r) => {
  const [a, b] = r.split(/[-–]/).map((n) => parseInt(n, 10));
  return Number.isNaN(a) ? [] : Array.from({ length: Number.isNaN(b) ? 1 : b - a + 1 }, (_, i) => a + i);
});

/**
 * A textbook chapter open in the PDF viewer, at a printed page. Citations use the numbers printed in the book; the
 * chapter's PDF starts at `first_page`, so printed page N is PDF page N - first_page + 1.
 */
export function TextbookViewer({ sourceId, title, chapter, pages = [], onClose }: {
  sourceId: string; title: string; chapter?: string; pages?: string[]; onClose: () => void;
}) {
  const source = useAsync(() => call(backend.GET("/api/v1/curriculum/sources/{source_id}", { params: { path: { source_id: sourceId } } })));
  const first = source.data?.first_page ?? 1;
  const toPdf = useCallback((printed: number) => printed - first + 1, [first]);
  const label = useCallback((page: number) => `Page ${page + first - 1}`, [first]);
  const marked = printedPages(pages).map(toPdf);

  if (source.error) {
    return (
      <dialog open className="pdf pdf--small">
        <div className="pdf__state"><Failed error={source.error} retry={source.reload} messages={{ not_found: "This chapter's textbook file is not available." }}>
          <button type="button" className="btn btn--secondary btn--small" onClick={onClose}>Close</button>
        </Failed></div>
      </dialog>
    );
  }
  if (!source.data) return null;
  return (
    <PdfViewer url={`/api/v1/curriculum/sources/${sourceId}/pdf`} title={chapter ?? title} subtitle={chapter ? title : undefined}
      startPage={Math.max(1, marked[0] ?? 1)} marked={marked} markLabel="cited" pageLabel={label} pageFromLabel={toPdf}
      downloadName={`${sourceId}.pdf`} onClose={onClose} />
  );
}
