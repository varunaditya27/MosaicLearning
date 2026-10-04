# FIXTURES

Shared example payloads. Consumers build their own test doubles from these, so everyone shares one set of
example data. **All data is fictional**: concept slugs, chapter names and page ranges are illustrative, not
real NCERT references. Every JSON fixture here validates against its schema.

- `ai/*.ndjson` are stream recordings, one `StageEvent` per line: success, retry then success, a declined
  answer, and an in-stream rate-limit error.
- `backend/job.stream.sse.txt` is a sample of the Backend SSE format (not JSON).

## Coverage

Validation: every JSON fixture is checked against its schema, every `.ndjson` line against
`schemas/stage-event.json`, and list responses item by item. (The checks were run with a throwaway script;
there is no CI, so re-run them when a fixture or schema changes.)

Covered: each endpoint family of all three services has at least one request and one response fixture,
including quiz/slides/notes results, a failed review after 5 attempts, a lecture revision, an ungrounded
lecture, a declined answer and `allow_ungrounded`, and the problem responses 400, 401, 403, 404, 409,
`idempotency_conflict`, 413, 415, 429-style `rate_limited` and 503.

Not covered: none known. If a consumer needs a case that is missing, add it in a contract PR.
