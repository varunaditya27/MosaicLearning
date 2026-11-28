/** @param {NonNullable<import('@/lib/api/lectures').LectureTranscript['original']>['transcription']['segments']} segments */
export function confidenceBins(segments, target = 12) {
  if (!segments.length) return [];
  if (segments.length <= target) return segments.map((s) => ({
    start: s.start_time_ms, end: s.end_time_ms, confidence: s.confidence, count: 1,
    teacherShare: s.speaker === "teacher" ? 1 : 0,
  }));
  const count = Math.min(target, segments.length);
  const width = Math.max(1, ...segments.map((s) => s.end_time_ms)) / count;
  return Array.from({ length: count }, (_, i) => {
    const start = i * width, end = (i + 1) * width;
    const selected = segments.filter((s) => s.start_time_ms >= start && (s.start_time_ms < end || (i === count - 1 && s.start_time_ms <= end)));
    const weight = selected.reduce((sum, s) => sum + Math.max(1, s.end_time_ms - s.start_time_ms), 0);
    return { start, end, count: selected.length,
      confidence: weight ? selected.reduce((sum, s) => sum + s.confidence * Math.max(1, s.end_time_ms - s.start_time_ms), 0) / weight : 0,
      teacherShare: selected.length ? selected.filter((s) => s.speaker === "teacher").length / selected.length : 0 };
  });
}
