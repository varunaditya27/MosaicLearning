import type { Metadata } from "next";
import { StudentLearn } from "@/features/curriculum/StudentLearn";

export const metadata: Metadata = { title: "Learn" };

export default function Page() {
  return <StudentLearn />;
}
