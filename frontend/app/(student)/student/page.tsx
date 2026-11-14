import type { Metadata } from "next";
import { StudentClasses } from "@/features/classes/StudentClasses";

export const metadata: Metadata = { title: "My classes" };

export default function Page() {
  return <StudentClasses />;
}
