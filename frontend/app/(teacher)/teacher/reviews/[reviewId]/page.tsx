import type { Metadata } from "next";
import { ReviewDetail } from "@/features/review/ReviewDetail";

export const metadata: Metadata = { title: "Review" };

export default async function Page({ params }: { params: Promise<{ reviewId: string }> }) {
  const { reviewId } = await params;
  return <ReviewDetail reviewId={reviewId} />;
}
