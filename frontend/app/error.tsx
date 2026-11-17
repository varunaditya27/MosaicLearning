"use client";

import { SessionProvider } from "@/features/auth/session";
import { Masthead } from "@/components/layout/Masthead";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";

export default function Error({ reset }: { error: Error; reset: () => void }) {
  return (
    <SessionProvider>
      <Masthead />
      <main id="main" className="container page">
        <EmptyState art="broken" mood="oops" kind="practice" level={1} role="alert" title="Something went wrong" actions={<Button variant="kind" onClick={reset}>Try again</Button>}>
          This page hit a problem. Nothing was lost. Try again, and if it keeps happening, reload the page.
        </EmptyState>
      </main>
    </SessionProvider>
  );
}
