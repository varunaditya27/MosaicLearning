# CONTRACTS

The contract is the ground truth for every interaction between units. Prose docs explain the
*why*; the files in this folder define the *what*. If they disagree, the contract wins.

**Status:** drafts of all three OpenAPI specs, the five shared schemas and the retrieval interface exist
(`1.0.0-draft`), plus fixtures for every endpoint family. They validate (OpenAPI 3.1 validator, JSON Schema 2020-12,
fixtures against their schemas), and the project owner has accepted every decision and proposal in
`DECISIONS.md`. They are **not yet reviewed by each member or frozen**. Phase 0 ends when every consumer has
reviewed them and `contracts-v1.0.0` is tagged. Coverage gaps are listed in [`fixtures/README.md`](fixtures/README.md).

## Layout

```
contracts/
├── README.md                  # this file: rules and conventions
├── DECISIONS.md               # every decision behind the contract, with reasons
├── CHANGELOG.md               # one line per contract change after the freeze
├── openapi/
│   ├── backend.yaml           # Frontend -> Backend            (owner: Member A)
│   ├── ai-service.yaml        # Backend  -> AI service         (B: /generate/*, C: /curriculum/*)
│   └── transcription.yaml     # Backend  -> Transcription      (owner: Member D)
├── schemas/                   # shared JSON Schemas, referenced with $ref
├── fixtures/                  # realistic example payloads, one per endpoint and error case
└── retrieval-interface.md     # the B <-> C Python interface inside the AI service
```

## Process

1. The **provider** drafts its spec. Every **consumer** reviews it. Then it is frozen.
2. **Freeze** = end of Phase 0: all three specs, the shared schemas and the retrieval interface are
   reviewed by every consumer and tagged `contracts-v1.0.0`. Phase 0 ends when this is true, not
   on a date.
3. After the freeze, changes are **additive only** (new optional fields, new endpoints). A breaking
   change needs approval from every affected owner and a version bump.
4. A contract change goes in its own PR with a line in `CHANGELOG.md`.

## Enforcement

There are **no mock servers and no CI checks**. Conformance is each member's responsibility and is
checked in PR review:

- A service implements exactly its frozen spec: paths, schemas, status codes, enums.
- Every endpoint has a request schema, a response schema, **every** error response, and example
  payloads in `fixtures/`. No untyped `object` / `any` placeholders.
- Consumers write their own test doubles from `fixtures/`. Fixtures are the shared example data, so
  consumers do not invent their own.
- The Backend + Integration owner (Member A) owns this folder and reviews every PR touching it.

## Conventions (apply to all three specs)

| Topic | Rule |
|-------|------|
| Format | OpenAPI 3.1 and JSON Schema |
| Base path | `/api/v1` on all services |
| JSON | `snake_case` field names |
| Timestamps | ISO 8601 UTC strings. Transcript segment times are integer milliseconds (`start_time_ms`) |
| Languages | `en`, `hi`, `kn`, `te`, `ta` |
| Grade / subject | `grade` is an integer 1-12. `subject` is a slug validated against the curriculum graph, not a spec enum |
| Enums | Closed and fully listed in the spec |
| Request fields | Unknown fields are rejected with 400 |
| Response fields | Consumers **must ignore** unknown fields, so additive changes stay safe |
| Pagination | Cursor: `{items, next_cursor}`, default limit 20, max 100 |
| IDs | Runtime entities: opaque prefixed strings (`lec_<ulid>`). Clients must never parse them. Curriculum nodes: stable slugs (`ncert-cls7-science-photosynthesis`) |
| Errors | RFC 9457 `application/problem+json` plus a stable machine-readable `code` and `retryable`. The stream's `error` event carries the same object |
| Idempotency | `Idempotency-Key` header on job-creating POSTs, honoured for 24 h |
| Output language | `output_language` is required on every `/generate/*` call and is never inferred |

## Security model (contract-level)

- Frontend to Backend: httpOnly cookies, same origin through a Next.js `/api/*` proxy. State-changing
  requests must carry a custom header (CSRF). SSE uses the same cookies.
- Backend to AI service and Backend to Transcription: no authentication. Those services are reachable
  only on the internal compose network and **must never be published to the host or the internet** by the compose setup. A developer may still run one of them locally with `uvicorn` and use its port and `/docs`.

## Known risk to verify

Proxying SSE and 200 MB multipart uploads through Next.js rewrites may hit buffering or body-size
limits. Member E verifies this in Phase 1 and records the outcome in `DECISIONS.md`.
