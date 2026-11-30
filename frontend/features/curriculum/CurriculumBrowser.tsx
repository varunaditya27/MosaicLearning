"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { Glyph } from "@/components/brand/Glyph";
import { Button } from "@/components/ui/Button";
import { MakeMaterial } from "./MakeMaterial";
import { TextbookViewer } from "@/features/textbook/TextbookViewer";
import { EmptyState } from "@/components/ui/EmptyState";
import { Failed } from "@/components/ui/Failed";
import { Loading } from "@/components/ui/Loading";
import { useAsync } from "@/hooks/useAsync";
import { backend, call, type Schemas } from "@/lib/api/client";
import { asApiError, type ApiError } from "@/lib/api/engine";
import { portalMessage, type Kind } from "@/lib/copy";

export type Concept = Schemas["concept"];
const KINDS: Kind[] = ["read", "practice", "present", "watch"];
const SUBJECT = "science";

/** The curriculum as the textbooks teach it: pick a class, open a chapter, choose a concept to see what it builds on. */
export function CurriculumBrowser({ startGrade, startConcept, language = "en", onAsk }: {
  startGrade?: number; startConcept?: string; language?: Schemas["Language"]; onAsk?: (concept: Concept) => void;
}) {
  const subjects = useAsync(() => call(backend.GET("/api/v1/curriculum/subjects", {})));
  const grades = subjects.data?.items.find((s) => s.id === SUBJECT)?.grades ?? [];
  const [grade, setGrade] = useState<number | null>(null);
  const shown = grade ?? (startGrade && grades.includes(startGrade) ? startGrade : grades[0]);
  const [conceptId, setConceptId] = useState<string | null>(startConcept ?? null);
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<{ concept: Concept; score: number }[] | null>(null);
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState<ApiError | null>(null);

  async function search(event: FormEvent) {
    event.preventDefault();
    setSearchError(null);
    if (!query.trim()) return setHits(null);
    setSearching(true);
    try {
      const found = await call(backend.GET("/api/v1/curriculum/search", { params: { query: { q: query.trim(), subject: SUBJECT, limit: 8 } } }));
      setHits(found.items);
    } catch (e) {
      setSearchError(asApiError(e));
    } finally {
      setSearching(false);
    }
  }

  if (subjects.error) {
    return (
      <EmptyState art="broken" kind="read" role="alert" title="The textbook chapters did not load" actions={<Button onClick={subjects.reload}>Try again</Button>}>
        {portalMessage(subjects.error)}
      </EmptyState>
    );
  }
  if (!subjects.data) return <Loading />;
  if (!shown) {
    return <EmptyState art="missing" kind="read" title="No chapters yet">The science textbooks have not been loaded into Mosaic yet.</EmptyState>;
  }

  return (
    <div className="curr">
      <div className="curr__bar">
        <div className="tabs-pill" role="group" aria-label="Class">
          {grades.map((g) => (
            <button key={g} type="button" aria-pressed={g === shown} onClick={() => { setGrade(g); setHits(null); }}>Class {g}</button>
          ))}
        </div>
        <form className="curr__search" role="search" onSubmit={(e) => void search(e)}>
          <label className="visually-hidden" htmlFor="curr-q">Search for a topic</label>
          <Glyph name="search" className="curr__search-glyph" />
          <input id="curr-q" type="search" maxLength={500} value={query} onChange={(e) => setQuery(e.target.value)}
            placeholder="Search a topic in English, हिंदी, ಕನ್ನಡ, తెలుగు or தமிழ்" />
          <Button type="submit" small busy={searching}>{searching ? "Searching…" : "Search"}</Button>
        </form>
      </div>
      {searchError && <p className="field-error" role="alert">{portalMessage(searchError)}</p>}

      <div className="curr__body">
        {hits ? <SearchHits hits={hits} onPick={setConceptId} onClear={() => { setHits(null); setQuery(""); }} />
          : <Chapters key={shown} grade={shown} selected={conceptId} onPick={setConceptId} />}
        <ConceptPanel conceptId={conceptId} onPick={setConceptId} onAsk={onAsk} language={language} />
      </div>
    </div>
  );
}

function SearchHits({ hits, onPick, onClear }: { hits: { concept: Concept }[]; onPick: (id: string) => void; onClear: () => void }) {
  return (
    <section className="panel" aria-labelledby="hits-title">
      <div className="curr__head">
        <h2 id="hits-title">Topics that match</h2>
        <Button small onClick={onClear}>Back to chapters</Button>
      </div>
      {hits.length === 0 ? <p className="meta">Nothing in classes 6 to 10 matches that. Try other words, or browse the chapters.</p> : (
        <ul className="curr__chips">
          {hits.map(({ concept }) => (
            <li key={concept.id}><button type="button" className="curr__concept" onClick={() => onPick(concept.id)}>
              {concept.name} <span className="meta">Class {concept.grade}</span>
            </button></li>
          ))}
        </ul>
      )}
    </section>
  );
}

function Chapters({ grade, selected, onPick }: { grade: number; selected: string | null; onPick: (id: string) => void }) {
  const tree = useAsync(() => call(backend.GET("/api/v1/curriculum/browse", { params: { query: { grade, subject: SUBJECT } } })));
  // Until the student opens a chapter, the one holding the selected concept is open (a link from a chat lands there).
  const [chosen, setChosen] = useState<string | null | undefined>(undefined);
  const holding = tree.data?.chapters.find((ch) => ch.topics.some((t) => t.concepts.some((c) => c.id === selected)))?.id ?? null;
  const open = chosen === undefined ? holding : chosen;
  const setOpen = setChosen;

  const [reading, setReading] = useState<{ id: string; name: string } | null>(null);

  if (tree.error) return <Failed error={tree.error} retry={tree.reload} />;
  if (!tree.data) return <Loading />;
  const count = (n: number, one: string) => `${n} ${one}${n === 1 ? "" : "s"}`;
  const ideas = (ch: (typeof tree.data.chapters)[number]) => ch.topics.reduce((n, t) => n + t.concepts.length, 0);
  const total = tree.data.chapters.reduce((n, ch) => n + ideas(ch), 0);
  return (
    <div className="curr__main">
      <p className="curr__summary"><strong>Class {grade}</strong> <span>{count(tree.data.chapters.length, "chapter")} · {count(total, "idea")}</span></p>
      <ol className="curr__chapters">
        {tree.data.chapters.map((ch, i) => (
          <li key={ch.id} className={`curr__chapter kind-${KINDS[i % 4]}`} data-open={open === ch.id}>
            <div className="curr__chapter-head">
              <button type="button" className="curr__chapter-title" aria-expanded={open === ch.id} onClick={() => setOpen(open === ch.id ? null : ch.id)}>
                <span className="curr__num num">{i + 1}</span>
                <span className="curr__chapter-name">{ch.name}</span>
                <span className="curr__chapter-meta">{count(ch.topics.length, "topic")} · {count(ideas(ch), "idea")}</span>
              </button>
              <button type="button" className="curr__read" onClick={() => setReading({ id: ch.id, name: ch.name })} aria-label={`Read chapter ${i + 1}, ${ch.name}`}>
                <Glyph name="book" /><span>Read</span>
              </button>
            </div>
            {open === ch.id && (
              <div className="curr__topics">
                {ch.topics.map((t) => (
                  <section key={t.id} className="curr__topic" aria-label={t.name}>
                    <h3>{t.name}</h3>
                    <ul className="curr__chips">
                      {t.concepts.map((c) => (
                        <li key={c.id}><button type="button" className="curr__concept" aria-pressed={selected === c.id} onClick={() => onPick(c.id)}>{c.name}</button></li>
                      ))}
                    </ul>
                  </section>
                ))}
              </div>
            )}
          </li>
        ))}
      </ol>
      {reading && <TextbookViewer sourceId={reading.id} title={`NCERT Science, Class ${grade}`} chapter={reading.name} onClose={() => setReading(null)} />}
    </div>
  );
}

function ConceptPanel({ conceptId, onPick, onAsk, language }: {
  conceptId: string | null; onPick: (id: string) => void; onAsk?: (c: Concept) => void; language: Schemas["Language"];
}) {
  if (!conceptId) {
    return (
      <aside className="curr__panel curr__panel--empty">
        <span className="glyph-tile kind-read" aria-hidden="true"><Glyph name="compass" /></span>
        <p>Open a chapter and pick an idea to see what it means and what to learn before it.</p>
      </aside>
    );
  }
  return <ConceptDetail key={conceptId} conceptId={conceptId} onPick={onPick} onAsk={onAsk} language={language} />;
}

function ConceptDetail({ conceptId, onPick, onAsk, language }: {
  conceptId: string; onPick: (id: string) => void; onAsk?: (c: Concept) => void; language: Schemas["Language"];
}) {
  const detail = useAsync(() => call(backend.GET("/api/v1/curriculum/concepts/{concept_id}", { params: { path: { concept_id: conceptId } } })));
  const [reading, setReading] = useState(false);
  const panel = useRef<HTMLElement>(null);
  // On a narrow screen the panel sits below the chapters, so picking an idea would change nothing the reader can see.
  useEffect(() => {
    if (window.matchMedia("(max-width: 60rem)").matches) panel.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, []);
  if (detail.error) {
    return <aside className="curr__panel" ref={panel}><Failed error={detail.error} retry={detail.reload} messages={{ not_found: "This idea is no longer in the curriculum. Pick another one." }} /></aside>;
  }
  if (!detail.data) return <aside className="curr__panel" ref={panel}><Loading /></aside>;
  const { concept, position, prerequisites, related_concepts } = detail.data;
  const links = (title: string, items: Concept[]) => items.length > 0 && (
    <div className="stack">
      <h3>{title}</h3>
      <ul className="curr__chips">
        {items.map((c) => <li key={c.id}><button type="button" className="curr__concept" onClick={() => onPick(c.id)}>{c.name}{c.grade !== concept.grade && <span className="meta"> Class {c.grade}</span>}</button></li>)}
      </ul>
    </div>
  );
  return (
    <aside className="curr__panel kind-read" aria-live="polite" ref={panel}>
      <p className="meta">Class {concept.grade} / {position.chapter.name} / {position.topic.name}</p>
      <h2>{concept.name}</h2>
      {concept.definition && <p>{concept.definition}</p>}
      {links("Learn these first", prerequisites)}
      {links("Related ideas", related_concepts)}
      <div className="actions">
        {onAsk && <Button variant="kind" onClick={() => onAsk(concept)}><Glyph name="chat" /> Ask Mira about this</Button>}
        <Button onClick={() => setReading(true)}><Glyph name="book" /> Read the chapter</Button>
      </div>
      {reading && (
        <TextbookViewer sourceId={position.chapter.id} title={`NCERT Science, Class ${concept.grade}`}
          chapter={position.chapter.name} onClose={() => setReading(false)} />
      )}
      <MakeMaterial key={concept.id} concept={concept} language={language} />
    </aside>
  );
}
