import assert from "node:assert/strict";
import test from "node:test";
import { decideAccess } from "../lib/access.mjs";

const teacher = { role: "teacher" };
const student = { role: "student" };

test("studio requests are refused without a teacher, and allowed for one", () => {
  for (const path of ["/api/v1/jobs", "/api/v1/jobs/abc", "/api/v1/jobs/abc/files/slides.pdf", "/api/v1/lectures/lec1/transcript", "/api/v1/health"]) {
    assert.deepEqual(decideAccess(path, null), { action: "deny", status: 401, code: "unauthenticated" }, path);
    assert.deepEqual(decideAccess(path, student), { action: "deny", status: 403, code: "forbidden" }, path);
    assert.deepEqual(decideAccess(path, teacher), { action: "allow" }, path);
  }
});

test("a lookalike path is not mistaken for a studio path", () => {
  assert.deepEqual(decideAccess("/api/v1/jobsite", null), { action: "allow" });
  assert.deepEqual(decideAccess("/studios", null), { action: "allow" });
});

test("teacher pages send visitors to sign in and remember where they were going", () => {
  for (const path of ["/studio", "/lectures", "/teacher", "/teacher/reviews/rev_1"]) {
    assert.deepEqual(decideAccess(path, null), { action: "redirect", to: `/login?next=${encodeURIComponent(path)}` });
    assert.deepEqual(decideAccess(path, student), { action: "redirect", to: "/student" });
    assert.deepEqual(decideAccess(path, teacher), { action: "allow" });
  }
});

test("student pages are for students", () => {
  assert.deepEqual(decideAccess("/student/classes/cls_1", null), { action: "redirect", to: "/login?next=%2Fstudent%2Fclasses%2Fcls_1" });
  assert.deepEqual(decideAccess("/student", teacher), { action: "redirect", to: "/teacher" });
  assert.deepEqual(decideAccess("/student", student), { action: "allow" });
});

test("everything else stays open: the landing page, sign-in and the backend's own routes", () => {
  for (const path of ["/", "/login", "/register", "/api/v1/auth/login", "/api/v1/classes", "/api/v1/teacher/reviews"]) {
    assert.deepEqual(decideAccess(path, null), { action: "allow" }, path);
  }
});

test("the backend's own jobs pass through for anyone; the backend checks the owner", () => {
  for (const path of ["/api/v1/jobs/job_01ABC/stream", "/api/v1/jobs/job_01ABC/cancel", "/api/v1/jobs/job_01ABC/status"]) {
    assert.deepEqual(decideAccess(path, student), { action: "allow" }, path);
  }
  assert.deepEqual(decideAccess("/api/v1/jobs/notajob", student), { action: "deny", status: 403, code: "forbidden" });
});
