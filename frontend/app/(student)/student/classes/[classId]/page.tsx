import type { Metadata } from "next";
import { StudentClass } from "@/features/classes/StudentClass";

export const metadata: Metadata = { title: "Class" };

export default async function Page({ params }: { params: Promise<{ classId: string }> }) {
  const { classId } = await params;
  return <StudentClass classId={classId} />;
}
