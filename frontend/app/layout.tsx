import type { Metadata } from "next";
import { Libre_Franklin, Spectral, Zilla_Slab } from "next/font/google";
import "./globals.css";

const zilla = Zilla_Slab({ weight: "700", subsets: ["latin"], variable: "--font-zilla-slab", display: "swap" });
const spectral = Spectral({ weight: ["400", "500"], style: ["normal", "italic"], subsets: ["latin"], variable: "--font-spectral", display: "swap" });
const franklin = Libre_Franklin({ weight: "500", subsets: ["latin"], variable: "--font-libre-franklin", display: "swap" });

export const metadata: Metadata = {
  title: "Mosaic",
  description: "Turn a lecture transcript into notes, a quiz, slides and a narrated animation.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${zilla.variable} ${spectral.variable} ${franklin.variable}`}>
      <body>{children}</body>
    </html>
  );
}
