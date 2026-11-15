import Link from "next/link";
import { Masthead } from "@/components/layout/Masthead";

export default function NotFound() {
  return (
    <>
      <Masthead />
      <main id="main" className="container page">
        <section className="lib-empty kind-read">
          <h1>That page does not exist</h1>
          <p>The link may be old or mistyped.</p>
          <Link className="btn btn--primary" href="/studio">Go to the studio</Link>
        </section>
      </main>
    </>
  );
}
