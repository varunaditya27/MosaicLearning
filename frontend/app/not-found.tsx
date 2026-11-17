import Link from "next/link";
import { SessionProvider } from "@/features/auth/session";
import { Masthead } from "@/components/layout/Masthead";
import { EmptyState } from "@/components/ui/EmptyState";

export default function NotFound() {
  return (
    <SessionProvider>
      <Masthead />
      <main id="main" className="container page">
        <EmptyState art="missing" mood="unsure" kind="read" level={1} title="That page does not exist" actions={<Link className="btn btn--primary" href="/">Go to the home page</Link>}>
          The link may be old or mistyped.
        </EmptyState>
      </main>
    </SessionProvider>
  );
}
