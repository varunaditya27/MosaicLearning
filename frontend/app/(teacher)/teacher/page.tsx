import type { Metadata } from "next";
import { TeacherClasses } from "@/features/classes/TeacherClasses";

export const metadata: Metadata = { title: "Classes" };

export default function Page() {
  return <TeacherClasses />;
}
