"""Background jobs: one request in, finished study material out. Jobs live in memory only."""
from app.jobs.manager import JobManager

__all__ = ["JobManager"]
