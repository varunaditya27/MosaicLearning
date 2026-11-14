import type { Metadata } from "next";
import { TeacherClass } from "@/features/classes/TeacherClass";

export const metadata: Metadata = { title: "Class" };

export default async function Page({ params }: { params: Promise<{ classId: string }> }) {
  const { classId } = await params;
  return <TeacherClass classId={classId} />;
}
