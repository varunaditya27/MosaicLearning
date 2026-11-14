import type { Metadata } from "next";
import { LectureLibrary } from "@/features/lectures/LectureLibrary";

export const metadata: Metadata = { title: "Lectures" };

export default function Page() {
  return <LectureLibrary />;
}
