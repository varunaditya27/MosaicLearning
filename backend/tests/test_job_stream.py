import json

from tests.conftest import make_client, register, wait_for_job
from tests.test_revisions import pending, reject  # noqa: F401  (the fixture)
from tests.test_submissions import teacher  # noqa: F401  (the fixture pending uses)


def events(c, job_id):
    """Reads a whole stream. It ends because the server closes it after the terminal event."""
    out, name, data = [], None, None
    with c.stream("GET", f"/api/v1/jobs/{job_id}/stream") as r:
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
        for line in r.iter_lines():
            if line.startswith("event: "):
                name = line[7:]
            elif line.startswith("data: "):
                data = json.loads(line[6:])
            elif line == "" and name:
                out.append((name, data))
                name = None
    return out


def test_a_finished_job_streams_a_snapshot_then_the_terminal_event(pending):
    teacher, review = pending
    job = reject(teacher, review).json()
    wait_for_job(teacher, job["id"])
    got = events(teacher, job["id"])
    assert [name for name, _ in got] == ["snapshot", "completed"]
    assert got[0][1]["job"]["id"] == job["id"] and got[0][1]["job"]["status"] == "completed"
    assert got[1][1]["result"] == teacher.get(f"/api/v1/jobs/{job['id']}/result").json()


def test_a_failed_job_streams_its_error(pending, engine):
    teacher, review = pending
    engine.revision_fails = True
    job = reject(teacher, review).json()
    wait_for_job(teacher, job["id"])
    got = events(teacher, job["id"])
    assert [name for name, _ in got] == ["snapshot", "failed"]
    assert got[1][1]["error"]["code"] == "generation_failed"


def test_a_running_job_ends_with_a_terminal_event(pending):
    teacher, review = pending
    job = reject(teacher, review).json()
    got = events(teacher, job["id"])
    assert got[0][0] == "snapshot" and got[-1][0] == "completed"


def test_only_the_owner_can_stream_and_a_session_is_required(pending, client):
    teacher, review = pending
    job = reject(teacher, review).json()
    other = make_client(client)
    register(other, "teacher", "other@example.com")
    assert other.get(f"/api/v1/jobs/{job['id']}/stream").status_code == 404
    assert make_client(client).get(f"/api/v1/jobs/{job['id']}/stream").status_code == 401
    assert teacher.get("/api/v1/jobs/job_missing/stream").status_code == 404
