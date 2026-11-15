"use client";

import { Masthead } from "@/components/layout/Masthead";
import { Button } from "@/components/ui/Button";

export default function Error({ reset }: { error: Error; reset: () => void }) {
  return (
    <>
      <Masthead />
      <main id="main" className="container page">
        <section className="lib-empty kind-practice" role="alert">
          <h1>Something went wrong</h1>
          <p>This page hit a problem. Nothing was lost. Try again, and if it keeps happening, reload the page.</p>
          <Button variant="kind" onClick={reset}>Try again</Button>
        </section>
      </main>
    </>
  );
}
