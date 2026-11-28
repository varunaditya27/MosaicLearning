import type { Metadata, Viewport } from "next";
import { Caveat, Figtree, Lexend, Noto_Sans_Devanagari, Noto_Sans_Kannada, Noto_Sans_Tamil, Noto_Sans_Telugu } from "next/font/google";
import "./globals.css";

const lexend = Lexend({ subsets: ["latin"], variable: "--font-lexend", display: "swap" });
const figtree = Figtree({ subsets: ["latin"], variable: "--font-figtree", display: "swap" });
const caveat = Caveat({ subsets: ["latin"], variable: "--font-caveat", display: "swap", weight: "600" });
// Letters for the four Indian languages of generated material. Not preloaded: the browser fetches one only when a page uses its script.
const hindi = Noto_Sans_Devanagari({ subsets: ["devanagari"], variable: "--font-hindi", display: "swap", preload: false });
const kannada = Noto_Sans_Kannada({ subsets: ["kannada"], variable: "--font-kannada", display: "swap", preload: false });
const telugu = Noto_Sans_Telugu({ subsets: ["telugu"], variable: "--font-telugu", display: "swap", preload: false });
const tamil = Noto_Sans_Tamil({ subsets: ["tamil"], variable: "--font-tamil", display: "swap", preload: false });

export const metadata: Metadata = {
  title: { default: "Mosaic Learning", template: "%s | Mosaic Learning" },
  description: "Turn a lecture into notes, a quiz, slides and videos, and let students ask questions about their textbook in five languages.",
};

export const viewport: Viewport = { colorScheme: "light", themeColor: "#fbfbf5" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${lexend.variable} ${figtree.variable} ${caveat.variable} ${hindi.variable} ${kannada.variable} ${telugu.variable} ${tamil.variable}`}>
      <body>
        <a className="skip-link" href="#main">Skip to content</a>
        {children}
      </body>
    </html>
  );
}
