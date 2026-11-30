"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import type { PDFDocumentProxy, RenderTask } from "pdfjs-dist";
import { Glyph, type GlyphName } from "@/components/brand/Glyph";
import { Button } from "@/components/ui/Button";

const ZOOMS = [0.5, 0.75, 1, 1.25, 1.5, 2, 3];
// Pages this far outside the view are drawn early, so scrolling does not show blank paper.
const DRAW_AHEAD = "900px 0px";

type Props = {
  url: string;
  title: string;
  subtitle?: string;
  /** 1-based PDF page to open on. */
  startPage?: number;
  /** PDF pages to mark, such as the pages an answer cites. */
  marked?: number[];
  markLabel?: string;
  /** How a page is called on screen; defaults to its place in the file. */
  pageLabel?: (page: number) => string;
  /** Turns what the reader types into the page box back into a PDF page, the inverse of pageLabel. */
  pageFromLabel?: (typed: number) => number;
  downloadName: string;
  /** The tile beside the title: a textbook by default. */
  icon?: GlyphName;
  onClose: () => void;
};

async function openPdf(url: string): Promise<PDFDocumentProxy> {
  const pdfjs = await import("pdfjs-dist");
  pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/build/pdf.worker.min.mjs", import.meta.url).toString();
  return pdfjs.getDocument({ url }).promise;
}

/**
 * A PDF in a full-screen dialog: pages drawn as they come into view, a page box, zoom, find, and download. Fit-to-width
 * is zoom 1, so a page fills the reading column on any screen.
 */
export function PdfViewer({ url, title, subtitle, startPage = 1, marked = [], markLabel = "Marked", pageLabel = String,
  pageFromLabel = (n) => n, downloadName, icon = "book", onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const scroller = useRef<HTMLDivElement>(null);
  const pages = useRef<(HTMLDivElement | null)[]>([]);
  const [doc, setDoc] = useState<PDFDocumentProxy | null>(null);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [ratio, setRatio] = useState(1.414); // height / width of the first page, for the placeholders
  const [width, setWidth] = useState(0);
  const [zoom, setZoom] = useState(1);
  const [current, setCurrent] = useState(startPage);
  const [typed, setTyped] = useState<string | null>(null);
  const [finding, setFinding] = useState<{ query: string; hits: number[] | null } | null>(null);
  const texts = useRef<Map<number, string>>(new Map());

  // Callers pass a new onClose on each render; keeping it in a ref opens the dialog once, not on every parent render.
  const closeRef = useRef(onClose);
  useEffect(() => { closeRef.current = onClose; });
  useEffect(() => {
    const d = dialog.current;
    d?.showModal();
    // showModal focuses the first control (the page box); the pages should have it, so arrow keys turn them.
    scroller.current?.focus({ preventScroll: true });
    const closed = () => closeRef.current();
    d?.addEventListener("close", closed);
    return () => { d?.removeEventListener("close", closed); if (d?.open) d.close(); };
  }, []);

  useEffect(() => {
    let live = true;
    let loaded: PDFDocumentProxy | null = null;
    openPdf(url).then(async (pdf) => {
      loaded = pdf;
      const first = (await pdf.getPage(1)).getViewport({ scale: 1 });
      if (!live) return;
      setRatio(first.height / first.width);
      setDoc(pdf);
    }, () => live && setFailed(true));
    return () => { live = false; void loaded?.loadingTask.destroy(); };
  }, [url, attempt]);

  // The reading column's width sets the fit-to-width scale.
  useEffect(() => {
    const el = scroller.current;
    if (!el) return;
    const measure = () => setWidth(Math.min(el.clientWidth - 32, 1100));
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const goTo = useCallback((page: number, smooth = true) => {
    pages.current[page - 1]?.scrollIntoView({ block: "start", behavior: smooth ? "smooth" : "auto" });
  }, []);

  // Open on the start page once the placeholders have their size.
  const opened = useRef(false);
  useEffect(() => {
    if (doc && width && !opened.current) {
      opened.current = true;
      requestAnimationFrame(() => goTo(startPage, false));
    }
  }, [doc, width, startPage, goTo]);

  // The page that fills most of the view is the current one.
  useEffect(() => {
    if (!doc) return;
    const seen = new Map<number, number>();
    const observer = new IntersectionObserver((entries) => {
      for (const e of entries) seen.set(Number((e.target as HTMLElement).dataset.page), e.intersectionRatio);
      const best = [...seen.entries()].sort((a, b) => b[1] - a[1])[0];
      if (best && best[1] > 0) setCurrent(best[0]);
    }, { root: scroller.current, threshold: [0, 0.25, 0.5, 0.75, 1] });
    pages.current.forEach((p) => p && observer.observe(p));
    return () => observer.disconnect();
  }, [doc, width, zoom]);

  // Zooming keeps the reader on the page they were reading.
  const currentRef = useRef(current);
  useEffect(() => { currentRef.current = current; }, [current]);
  useEffect(() => {
    if (opened.current) requestAnimationFrame(() => goTo(currentRef.current, false));
  }, [zoom, goTo]);

  const count = doc?.numPages ?? 0;
  const step = (by: number) => goTo(Math.min(count, Math.max(1, current + by)));
  const zoomBy = (by: number) => setZoom((z) => ZOOMS[Math.min(ZOOMS.length - 1, Math.max(0, ZOOMS.indexOf(z) + by))]);

  function onKey(e: React.KeyboardEvent) {
    if ((e.target as HTMLElement).tagName === "INPUT") return;
    if (e.key === "ArrowRight" || e.key === "PageDown") { e.preventDefault(); step(1); }
    else if (e.key === "ArrowLeft" || e.key === "PageUp") { e.preventDefault(); step(-1); }
    else if (e.key === "+" || e.key === "=") zoomBy(1);
    else if (e.key === "-") zoomBy(-1);
  }

  function jump(event: FormEvent) {
    event.preventDefault();
    const page = pageFromLabel(Number(typed));
    if (Number.isInteger(page) && page >= 1 && page <= count) goTo(page);
    setTyped(null);
  }

  async function find(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const query = String(new FormData(event.currentTarget).get("q")).trim().toLowerCase();
    if (!doc || !query) return setFinding(null);
    setFinding({ query, hits: null });
    const hits: number[] = [];
    for (let n = 1; n <= doc.numPages; n++) {
      if (!texts.current.has(n)) {
        const content = await (await doc.getPage(n)).getTextContent();
        texts.current.set(n, content.items.map((i) => ("str" in i ? i.str : "")).join(" ").toLowerCase());
      }
      if (texts.current.get(n)!.includes(query)) hits.push(n);
    }
    setFinding({ query, hits });
    if (hits.length) goTo(hits[0]);
  }

  const pageWidth = Math.round(width * zoom);
  return (
    <dialog ref={dialog} className="pdf" aria-label={title} onKeyDown={onKey}>
      <header className="pdf__bar">
        <div className="pdf__title">
          <span className={`glyph-tile glyph-tile--small kind-${icon === "slides" ? "present" : "read"}`} aria-hidden="true"><Glyph name={icon} /></span>
          <div>
            <h2>{title}</h2>
            {subtitle && <p className="meta">{subtitle}</p>}
          </div>
        </div>
        <div className="pdf__tools">
          <div className="pdf__group" role="group" aria-label="Pages">
            <button type="button" className="pdf__icon" onClick={() => step(-1)} disabled={current <= 1} aria-label="Previous page">
              <Glyph name="arrow" className="glyph--flip" />
            </button>
            <form className="pdf__page" onSubmit={jump}>
              <label className="visually-hidden" htmlFor="pdf-page">Go to page</label>
              <input id="pdf-page" inputMode="numeric" value={typed ?? pageLabel(current).replace(/\D+/g, "")}
                onChange={(e) => setTyped(e.target.value.replace(/\D/g, ""))} onBlur={() => setTyped(null)} />
              <span className="meta num">{count ? `of ${pageLabel(count).replace(/\D+/g, "")}` : ""}</span>
            </form>
            <button type="button" className="pdf__icon" onClick={() => step(1)} disabled={!count || current >= count} aria-label="Next page">
              <Glyph name="arrow" />
            </button>
          </div>
          <div className="pdf__group" role="group" aria-label="Zoom">
            <button type="button" className="pdf__icon" onClick={() => zoomBy(-1)} disabled={zoom === ZOOMS[0]} aria-label="Zoom out"><Glyph name="minus" /></button>
            <span className="pdf__zoom num" aria-live="polite">{Math.round(zoom * 100)}%</span>
            <button type="button" className="pdf__icon" onClick={() => zoomBy(1)} disabled={zoom === ZOOMS.at(-1)} aria-label="Zoom in"><Glyph name="plus" /></button>
            <button type="button" className="pdf__icon" onClick={() => setZoom(1)} disabled={zoom === 1} aria-label="Fit to width"><Glyph name="fit" /></button>
          </div>
          <form className="pdf__find" role="search" onSubmit={(e) => void find(e)}>
            <label className="visually-hidden" htmlFor="pdf-q">Find in this document</label>
            <Glyph name="search" />
            <input id="pdf-q" name="q" type="search" placeholder="Find" autoComplete="off" />
          </form>
          <a className="pdf__icon" href={url} download={downloadName} aria-label="Download"><Glyph name="download" /></a>
          <button type="button" className="pdf__icon pdf__close" onClick={() => dialog.current?.close()} aria-label="Close"><Glyph name="cross" /></button>
        </div>
      </header>

      {finding && (
        <div className="pdf__hits" role="status">
          {finding.hits === null ? <span className="meta">Searching…</span>
            : finding.hits.length === 0 ? <span className="meta">No page has &ldquo;{finding.query}&rdquo;.</span>
              : <>
                <span className="meta">&ldquo;{finding.query}&rdquo; is on</span>
                {finding.hits.map((n) => <button key={n} type="button" className="chip chip--plain" onClick={() => goTo(n)}>{pageLabel(n)}</button>)}
              </>}
          <button type="button" className="pdf__icon" onClick={() => setFinding(null)} aria-label="Clear the search"><Glyph name="cross" /></button>
        </div>
      )}

      {/* Focus starts on the pages, so arrow keys and the wheel read the document straight away. */}
      <div className="pdf__scroll" ref={scroller} tabIndex={0} aria-label="Pages">
        {failed ? (
          <div className="pdf__state" role="alert">
            <p>This document could not be opened.</p>
            <Button small onClick={() => { setFailed(false); setAttempt((n) => n + 1); }}>Try again</Button>
          </div>
        ) : !doc || !width ? (
          <div className="pdf__state" aria-busy="true"><div className="pdf__sheet skeleton" style={{ width: Math.max(width, 280), height: Math.max(width, 280) * ratio }} /></div>
        ) : (
          Array.from({ length: count }, (_, i) => i + 1).map((n) => (
            <div key={n} ref={(el) => { pages.current[n - 1] = el; }} data-page={n}
              className={`pdf__sheet${marked.includes(n) ? " pdf__sheet--marked" : ""}`} style={{ width: pageWidth, height: pageWidth * ratio }}>
              <PdfPage doc={doc} number={n} width={pageWidth} root={scroller} />
              <span className="pdf__label">{pageLabel(n)}{marked.includes(n) && <strong> · {markLabel}</strong>}</span>
            </div>
          ))
        )}
      </div>
    </dialog>
  );
}

/** One page, drawn when it comes near the view and redrawn at a new width; sharp on high-density screens. */
function PdfPage({ doc, number, width, root }: { doc: PDFDocumentProxy; number: number; width: number; root: React.RefObject<HTMLDivElement | null> }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [near, setNear] = useState(false);

  useEffect(() => {
    const el = canvas.current?.parentElement;
    if (!el) return;
    const observer = new IntersectionObserver(([e]) => e.isIntersecting && setNear(true), { root: root.current, rootMargin: DRAW_AHEAD });
    observer.observe(el);
    return () => observer.disconnect();
  }, [root]);

  useEffect(() => {
    if (!near || !width || !canvas.current) return;
    let task: RenderTask | null = null;
    let live = true;
    void doc.getPage(number).then((page) => {
      if (!live || !canvas.current) return;
      const base = page.getViewport({ scale: 1 });
      const dpr = window.devicePixelRatio || 1;
      const viewport = page.getViewport({ scale: (width / base.width) * dpr });
      canvas.current.width = Math.floor(viewport.width);
      canvas.current.height = Math.floor(viewport.height);
      task = page.render({ canvas: canvas.current, viewport });
      task.promise.catch(() => {}); // a newer width cancels an unfinished drawing
    });
    return () => { live = false; task?.cancel(); };
  }, [near, width, doc, number]);

  return <canvas ref={canvas} className="pdf__canvas" aria-label={`Page ${number}`} role="img" />;
}
