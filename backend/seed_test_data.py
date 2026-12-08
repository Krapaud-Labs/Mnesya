"""Seed test data for manual QA of the activity log and new features.

Creates:
  - 1 caregiver   : marie@test.com / Test1234!
  - 1 user        : Jessica Martin (born 1945-03-12)
  - 9 general reminders : Sieste, Appel famille, Promenade, and other activities
  - ~9 reminder_status spread over the last 5 days (DONE / POSTPONED / UNABLE / MISSED)

Usage (inside the Docker container):
    python /app/seed_test_data.py
"""

import os, sys, uuid
from datetime import datetime, timedelta, date, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    print("ERROR: DATABASE_URL is not set.", file=sys.stderr)
    sys.exit(1)

engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)

# Import models after engine is ready (app.__init__ needs to be initialised)
from app import init_app
init_app(DATABASE_URL)

from app.models.caregiver import CaregiverModel
from app.models.user import UserModel
from app.models.reminder import ReminderModel
from app.models.reminder_status import ReminderStatusModel

# ─── Helpers ─────────────────────────────────────────────────────────────────

def ago(days: float = 0, hours: float = 0) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days, hours=hours)


def make_status(reminder_id: uuid.UUID, status: str, days_ago: float) -> ReminderStatusModel:
    s = ReminderStatusModel()
    s._id = uuid.uuid4()
    s._reminder_id = reminder_id
    s._status = status
    s._created_at = ago(days_ago)
    s._updated_at = ago(days_ago)
    return s


def make_reminder(
    title: str,
    caregiver_id: uuid.UUID,
    user_id: uuid.UUID,
    days_ago: float,
) -> ReminderModel:
    r = ReminderModel()
    r._id = uuid.uuid4()
    r._title = title
    r._description = None
    r._scheduled_at = ago(days_ago)
    r._caregiver_id = caregiver_id
    r._user_id = user_id
    r._is_recurring = False
    r._created_at = ago(days_ago + 0.1)
    r._updated_at = ago(days_ago + 0.1)
    return r


# ─── Seed ────────────────────────────────────────────────────────────────────

def seed() -> None:
    with Session() as db:
        # ── Caregiver ──
        caregiver = CaregiverModel()
        caregiver._id = uuid.uuid4()
        caregiver._first_name = "Marie"
        caregiver._last_name = "Dupont"
        caregiver._email = "marie@test.com"
        caregiver.password = "Test1234!"   # hashed via setter
        caregiver._user_ids = []
        db.add(caregiver)
        db.flush()

        # ── User ──
        user = UserModel()
        user._id = uuid.uuid4()
        user._first_name = "Jessica"
        user._last_name = "Martin"
        user._birthday = date(1945, 3, 12)
        user._caregiver_ids = [caregiver._id]
        db.add(user)
        db.flush()

        caregiver._user_ids = [user._id]

        # ── Reminders (manual) ──
        r_sieste    = make_reminder("Sieste", caregiver._id, user._id, days_ago=0.3)
        r_appel     = make_reminder("Appel famille", caregiver._id, user._id, days_ago=1.2)
        r_promenade = make_reminder("Promenade", caregiver._id, user._id, days_ago=3.5)

        # ── Additional general reminders ──
        r_course = make_reminder("Rendez-vous médical", caregiver._id, user._id, days_ago=0.4)
        r_appel_medecin = make_reminder("Appeler le médecin", caregiver._id, user._id, days_ago=1.4)
        r_hydratation = make_reminder("Boire un verre d'eau", caregiver._id, user._id, days_ago=2.4)
        r_courses = make_reminder("Préparer les courses", caregiver._id, user._id, days_ago=0.5)
        r_lecture = make_reminder("Lire le courrier", caregiver._id, user._id, days_ago=1.5)
        r_visite = make_reminder("Visite de la famille", caregiver._id, user._id, days_ago=4.5)

        for r in [r_sieste, r_appel, r_promenade, r_course, r_appel_medecin, r_hydratation, r_courses, r_lecture, r_visite]:
            db.add(r)
        db.flush()

        # ── Statuses ──
        statuses = [
            # Aujourd'hui
            make_status(r_sieste._id,    "DONE",      0.3),
            make_status(r_course._id,   "DONE",      0.4),
            make_status(r_courses._id,  "POSTPONED", 0.5),
            # Hier
            make_status(r_appel._id,     "UNABLE",    1.2),
            make_status(r_appel_medecin._id, "MISSED", 1.4),
            make_status(r_lecture._id,   "DONE",      1.5),
            # Il y a 2 jours
            make_status(r_hydratation._id, "DONE",    2.4),
            # Il y a 3 jours
            make_status(r_promenade._id, "POSTPONED", 3.5),
            # Il y a 4 jours
            make_status(r_visite._id,    "MISSED",    4.5),
        ]

        for s in statuses:
            db.add(s)

        db.commit()

    print("Seed complete!")
    print("  Caregiver : marie@test.com / Test1234!")
    print("  User      : Jessica Martin")
    print("  Rappels   : Sieste, Appel famille, Promenade")
    print("  Statuts   : 9 entrées sur 5 jours différents")


if __name__ == "__main__":
    seed()
