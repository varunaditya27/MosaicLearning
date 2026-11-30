"""Give a teacher the lectures that have no owner: those uploaded before lectures went through the backend.

    docker compose exec backend python -m app.claim_lectures teacher@mosaic.test
"""

from __future__ import annotations

import sys

from sqlalchemy import select

from app.clients.engine import EngineClient
from app.config import get_settings
from app.db import make_sessionmaker
from app.models import Lecture, User


def main(email: str) -> None:
    settings = get_settings()
    engine, sessions = make_sessionmaker(settings.database_url)
    client = EngineClient(settings.engine_url)
    with sessions() as db:
        teacher = db.scalar(select(User).where(User.email == email, User.role == "teacher"))
        if teacher is None:
            sys.exit(f"No teacher with the email {email}.")
        owned = set(db.scalars(select(Lecture.id)))
        unowned = [v["id"] for v in client.lectures() if v["id"] not in owned]
        db.add_all(Lecture(id=i, owner_id=teacher.id) for i in unowned)
        db.commit()
    client.close()
    engine.dispose()
    print(f"{len(unowned)} lecture(s) now belong to {email}.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python -m app.claim_lectures <teacher email>")
    main(sys.argv[1])
