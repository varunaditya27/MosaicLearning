import { Suspense } from "react";
import { LectureView } from "@/components/lecture/LectureView";

async function Lecture({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <LectureView id={id} />;
}

export default function LecturePage({ params }: PageProps<"/lectures/[id]">) {
  return (
    <Suspense fallback={<p className="py-24 text-center text-sm text-muted">Loading lecture</p>}>
      <Lecture params={params} />
    </Suspense>
  );
}
