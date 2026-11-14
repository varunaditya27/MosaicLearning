import type { Metadata } from "next";
import { ReviewQueue } from "@/features/review/ReviewQueue";

export const metadata: Metadata = { title: "Reviews" };

export default function Page() {
  return <ReviewQueue />;
}
