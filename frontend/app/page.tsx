import Link from "next/link";
import { Audiences } from "@/components/landing/Audiences";
import { Chapter } from "@/components/landing/Chapter";
import { Closing } from "@/components/landing/Closing";
import { Footer } from "@/components/landing/Footer";
import { Hero } from "@/components/landing/Hero";
import { Reel } from "@/components/landing/Reel";
import { RevealOnScroll } from "@/components/landing/RevealOnScroll";
import { Subjects } from "@/components/landing/Subjects";
import { Trust } from "@/components/landing/Trust";
import { Masthead } from "@/components/layout/Masthead";

export default function Page() {
  return (
    <>
      <Masthead>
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
