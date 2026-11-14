import Link from "next/link";
import { Audiences } from "@/features/landing/Audiences";
import { Chapter } from "@/features/landing/Chapter";
import { Closing } from "@/features/landing/Closing";
import { Footer } from "@/features/landing/Footer";
import { Hero } from "@/features/landing/Hero";
import { Reel } from "@/features/landing/Reel";
import { RevealOnScroll } from "@/features/landing/RevealOnScroll";
import { Subjects } from "@/features/landing/Subjects";
import { Trust } from "@/features/landing/Trust";
import { Masthead } from "@/components/layout/Masthead";

export default function Page() {
  return (
    <>
      <Masthead>
        <nav className="masthead-nav" aria-label="Account"><Link href="/login">Sign in</Link></nav>
        <Link className="btn btn--primary btn--small" href="/studio">Try it now</Link>
      </Masthead>
      <main>
        <Hero />
        <Chapter />
        <Reel />
        <Subjects />
        <Audiences />
        <Trust />
        <Closing />
      </main>
      <Footer />
      <RevealOnScroll />
    </>
  );
}
