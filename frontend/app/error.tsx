"use client";

import { Masthead } from "@/components/layout/Masthead";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";

export default function Error({ reset }: { error: Error; reset: () => void }) {
  return (
    <>
      <Masthead />
      <main id="main" className="container page">
        <EmptyState art="broken" kind="practice" level={1} role="alert" title="Something went wrong" actions={<Button variant="kind" onClick={reset}>Try again</Button>}>
          This page hit a problem. Nothing was lost. Try again, and if it keeps happening, reload the page.
        </EmptyState>
      </main>
    </>
  );
}
