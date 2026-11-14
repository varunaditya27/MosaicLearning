import type { Metadata } from "next";
import { Masthead } from "@/components/layout/Masthead";
import { AppNav } from "@/components/layout/AppNav";
import { LectureLibrary } from "@/features/lectures/LectureLibrary";

export const metadata: Metadata = { title: "Lectures" };

export default function Page() {
  return (
    <>
      <Masthead><AppNav /></Masthead>
      <LectureLibrary />
    </>
  );
}
