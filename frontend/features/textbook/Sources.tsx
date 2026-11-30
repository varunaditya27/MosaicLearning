"use client";

import { useState } from "react";
import { Glyph } from "@/components/brand/Glyph";
import type { Citation } from "@/lib/api/engine";
import { TextbookViewer } from "./TextbookViewer";

type Chapter = { sourceId: string; title: string; chapter: string; pages: string[] };

/** One entry per chapter, with every page range used from it, in page order. */
export function byChapter(citations: Citation[]): Chapter[] {
  const chapters = new Map<string, Chapter>();
  for (const c of citations) {
    const entry = chapters.get(c.source_id) ?? { sourceId: c.source_id, title: c.title, chapter: c.chapter ?? c.title, pages: [] };
    if (c.page_range && !entry.pages.includes(c.page_range)) entry.pages.push(c.page_range);
    chapters.set(c.source_id, entry);
  }
  return [...chapters.values()].map((s) => ({ ...s, pages: s.pages.sort((a, b) => parseInt(a) - parseInt(b)) }));
}

/** "NCERT Science, Class 7" and "10. Life Processes in Plants" read as "Class 7" and "Chapter 10: Life Processes in Plants". */
const classOf = (title: string) => title.match(/Class \d+/)?.[0] ?? title;
export const chapterLabel = (chapter: string) => chapter.replace(/^(\d+)\.\s*/, "Chapter $1: ");

/**
 * The textbook pages something was written from. Each page opens the chapter at that page, with the cited pages marked,
 * so a reader can check the source themselves.
 */
export function Sources({ citations, label = "From your textbook" }: { citations: Citation[]; label?: string }) {
  const [open, setOpen] = useState<{ chapter: Chapter; page: string } | null>(null);
  const list = byChapter(citations);
  if (list.length === 0) return null;
  return (
    <div className="sources">
      <p className="sources__label"><Glyph name="book" /> {label}</p>
      <ul>
        {list.map((s) => (
          <li key={s.sourceId}>
            <span className="sources__chapter">{chapterLabel(s.chapter)}</span>
            <span className="meta">{classOf(s.title)}</span>
            {s.pages.length > 0 && (
              <span className="sources__pages">
                {s.pages.map((p) => (
                  <button key={p} type="button" className="sources__page" onClick={() => setOpen({ chapter: s, page: p })}
                    aria-label={`Open ${chapterLabel(s.chapter)} at page ${p}`}>
                    <Glyph name="page" /> p. {p}
                  </button>
                ))}
              </span>
            )}
          </li>
        ))}
      </ul>
      {open && (
        <TextbookViewer sourceId={open.chapter.sourceId} title={open.chapter.title} chapter={chapterLabel(open.chapter.chapter)}
          pages={[open.page, ...open.chapter.pages.filter((p) => p !== open.page)]} onClose={() => setOpen(null)} />
      )}
    </div>
  );
}
