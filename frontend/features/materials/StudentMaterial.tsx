"use client";

import Link from "next/link";
import { Companion } from "@/components/companion/Companion";
import { Glyph } from "@/components/brand/Glyph";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Loading } from "@/components/ui/Loading";
import { Notice } from "@/components/ui/Notice";
import { Reader } from "@/features/studio/Reader";
import { useAsync } from "@/hooks/useAsync";
import { useDocumentTitle } from "@/hooks/useDocumentTitle";
import { backend, call } from "@/lib/api/client";
import { portalMessage } from "@/lib/copy";
import { toMaterial } from "./adapt";

export function StudentMaterial({ contentId }: { contentId: string }) {
  const item = useAsync(() => call(backend.GET("/api/v1/content/{content_id}", { params: { path: { content_id: contentId } } })));
  useDocumentTitle(item.data?.content.title);

  if (item.error) {
    return (
      <main id="main" className="container page">
        <EmptyState art="missing" mood="oops" kind="read" role="alert" title="We could not open this material"
          actions={<>{item.error.code !== "not_found" && <Button onClick={item.reload}>Try again</Button>}<Link className="btn btn--secondary" href="/student">Back to my classes</Link></>}>
          {portalMessage(item.error, { not_found: "This material is no longer shared with you." })}
        </EmptyState>
      </main>
    );
  }
  if (!item.data) return <main id="main" className="container page"><Loading /></main>;

  const material = toMaterial(item.data.version.material);
  // Material a student made for themselves is theirs alone: no class, so quiz tries are not saved.
  const own = item.data.content.origin === "self_generated";
  return (
    <main id="main" className="container page">
      <div className="page-head">
        <div>
          <p className="meta">{own ? <Link href="/student/learn">Learn</Link> : <Link href="/student">My classes</Link>} / {item.data.content.title}</p>
          <h1>{item.data.content.title}</h1>
          {own && <div className="lib-facts"><span className="chip chip--plain"><Glyph name="info" /> Made by AI, not checked by a teacher</span></div>}
        </div>
        <Companion mood={item.data.version.material.format === "quiz" ? "encouraging" : "explaining"} className="page-head__companion" />
      </div>
      {material ? <Reader material={material} mode={own ? "own" : "published"} contentId={own ? undefined : contentId} /> : <Notice message="This kind of material cannot be shown yet." alert={false} />}
    </main>
  );
}
