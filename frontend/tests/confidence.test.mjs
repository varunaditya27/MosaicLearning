import assert from "node:assert/strict";
import { test } from "node:test";
import { confidenceBins } from "../features/lectures/confidence.mjs";

test("confidence bins handle empty, short and longer recordings", () => {
  assert.deepEqual(confidenceBins([]), []);
  const short = [{ start_time_ms: 0, end_time_ms: 1000, confidence: 0.8, speaker: "teacher" }];
  assert.equal(confidenceBins(short)[0].teacherShare, 1);
  const long = Array.from({ length: 13 }, (_, index) => ({
    start_time_ms: index * 1000, end_time_ms: (index + 1) * 1000, confidence: 0.5,
  }));
  const bins = confidenceBins(long);
  assert.equal(bins.length, 12);
  assert.equal(bins.reduce((sum, bin) => sum + bin.count, 0), 13);
  assert.ok(bins.filter((bin) => bin.count).every((bin) => bin.confidence === 0.5));
});
