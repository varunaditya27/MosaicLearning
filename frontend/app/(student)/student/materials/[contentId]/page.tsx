import type { Metadata } from "next";
import { StudentMaterial } from "@/features/materials/StudentMaterial";

export const metadata: Metadata = { title: "Material" };

export default async function Page({ params }: { params: Promise<{ contentId: string }> }) {
  const { contentId } = await params;
  return <StudentMaterial contentId={contentId} />;
}
