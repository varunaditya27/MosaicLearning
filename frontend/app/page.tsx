import Link from "next/link";
import { ProtectedLink } from "@/components/ui/ProtectedLink";
import { Audiences } from "@/features/landing/Audiences";
import { Closing } from "@/features/landing/Closing";
import { Control } from "@/features/landing/Control";
import { Footer } from "@/features/landing/Footer";
import { Hero } from "@/features/landing/Hero";
import { Languages } from "@/features/landing/Languages";
import { Recording } from "@/features/landing/Recording";
import { Reel } from "@/features/landing/Reel";
import { RevealOnScroll } from "@/features/landing/RevealOnScroll";
import { Share } from "@/features/landing/Share";
import { Story } from "@/features/landing/Story";
import { Subjects } from "@/features/landing/Subjects";
import { Trust } from "@/features/landing/Trust";
import { Masthead } from "@/components/layout/Masthead";

export default function Page() {
  return (
    <>
      <Masthead>
        <nav className="masthead-nav" aria-label="Account"><Link href="/login">Sign in</Link></nav>
        <ProtectedLink className="btn btn--primary btn--small" href="/studio">Try it now</ProtectedLink>
      </Masthead>
      <main id="main">
        <Hero />
        <Recording />
        <Story />
        <Reel />
        <Subjects />
        <Languages />
        <Trust />
        <Control />
        <Share />
        <Audiences />
        <Closing />
      </main>
      <Footer />
      <RevealOnScroll />
    </>
  );
}
