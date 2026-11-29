"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Offline } from "@/components/ui/Offline";
import { PortalHeader } from "./PortalHeader";
import { homeFor, useSession, type Ended } from "./session";

/** Where a signed-out person goes: why they were signed out, or the page to come back to after signing in. */
export function signInAddress(ended: Ended): string {
  if (ended === "one" || ended === "all") return `/login?signedout=${ended === "all" ? "all" : "1"}`;
  const here = window.location.pathname + window.location.search;
  return `/login?next=${encodeURIComponent(here)}${ended === "expired" ? "&expired=1" : ""}`;
}

/** Keeps a page for one role: signed-out visitors go to sign-in, the other role goes to its own home. */
export function Gate({ role, children }: { role: "teacher" | "student"; children: ReactNode }) {
  const { user, status, ended, recheck } = useSession();
  const router = useRouter();

  useEffect(() => {
    if (status === "signed-out") router.replace(signInAddress(ended));
    else if (user && user.role !== role) router.replace(homeFor(user.role));
  }, [status, user, ended, role, router]);

  if (status === "unreachable") {
    return (
      <main id="main" className="container page">
        <EmptyState art="broken" kind="read" role="alert" title="Mosaic cannot be reached" actions={<Button onClick={recheck}>Try again</Button>}>
          Check your internet connection, then try again.
        </EmptyState>
      </main>
    );
  }
  if (!user || user.role !== role) {
    return (
      <main id="main" className="container page" aria-busy="true" aria-label="Loading">
        <div className="skeleton" />
      </main>
    );
  }
  return <><PortalHeader /><Offline />{children}</>;
}
