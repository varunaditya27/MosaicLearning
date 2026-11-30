import type { Metadata } from "next";
import { StudentMaterial } from "@/features/materials/StudentMaterial";

export const metadata: Metadata = { title: "Your study material" };

/** Material the student made for themselves lives under Learn, where they made it. */
export default async function Page({ params }: { params: Promise<{ contentId: string }> }) {
  const { contentId } = await params;
  return <StudentMaterial contentId={contentId} />;
}
