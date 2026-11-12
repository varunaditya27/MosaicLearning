import type { Metadata, Viewport } from "next";
import { Caveat, Figtree, Lexend } from "next/font/google";
import "./globals.css";

const lexend = Lexend({ subsets: ["latin"], variable: "--font-lexend", display: "swap" });
const figtree = Figtree({ subsets: ["latin"], variable: "--font-figtree", display: "swap" });
const caveat = Caveat({ subsets: ["latin"], variable: "--font-caveat", display: "swap", weight: "600" });

export const metadata: Metadata = {
  title: { default: "Mosaic Learning", template: "%s | Mosaic Learning" },
  description: "Turn a lecture transcript into notes, a quiz, slides and a narrated animation.",
};

export const viewport: Viewport = { colorScheme: "light" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${lexend.variable} ${figtree.variable} ${caveat.variable}`}>
      <body>{children}</body>
    </html>
  );
}
