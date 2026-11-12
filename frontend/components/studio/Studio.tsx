"use client";

import { useState } from "react";
import { Masthead } from "@/components/layout/Masthead";
import { RequestForm } from "@/components/request/RequestForm";
import { Edition } from "@/components/results/Edition";
import { useJobRunner } from "@/hooks/useJobRunner";
import type { Format } from "@/lib/api";

const DEFAULT_FORMATS: Format[] = ["notes", "quiz", "slides"];

/** The working tool: the request form on the left, the results on the right. */
export function Studio() {
  const [selected, setSelected] = useState<Format[]>(DEFAULT_FORMATS);
  const run = useJobRunner();

  return (
    <>
      <Masthead byline="See how it all fits together." />
      <main className="container layout">
        <section className="desk" aria-labelledby="desk-title">
          <h1 id="desk-title">Turn a lecture into study material</h1>
          <RequestForm
            health={run.health}
            busy={run.submitting || run.running}
            selected={selected}
            onSelect={setSelected}
            onSubmit={run.start}
            serverError={run.submitError}
          />
        </section>
        <Edition run={run} selected={selected} />
      </main>
    </>
  );
}
