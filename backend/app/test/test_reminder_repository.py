"""Database tests for reminder filtering and worker-oriented queries."""

from datetime import datetime, timedelta, timezone

from app.models.reminder import ReminderModel
from app.models.reminder_status import ReminderStatusModel
from app.persistence.reminder_repository import ReminderRepository


def _status(db_session, reminder_id, value):
    status = ReminderStatusModel()
    status.reminder_id = reminder_id
    status._status = value
    db_session.add(status)
    db_session.commit()
    return status


def test_reminder_lists_enrich_user(
    db_session, create_test_caregiver, create_test_user, create_test_reminder
):
    caregiver, _ = create_test_caregiver()
    user = create_test_user(caregiver_id=caregiver.id)
    manual = create_test_reminder(caregiver.id, user.id)
    repository = ReminderRepository(db_session)
    assert repository.get_reminders_by_caregiver(caregiver.id) == [manual]
    assert repository.get_reminders_by_user(user.id) == [manual]
    assert manual.user_first_name == "Test"
    assert manual.user_last_name == "User"


def test_due_reminders_exclude_terminal_statuses_but_keep_postponed(
    db_session, create_test_caregiver, create_test_user, create_test_reminder
):
    caregiver, _ = create_test_caregiver()
    user = create_test_user(caregiver_id=caregiver.id)
    due = datetime.now(timezone.utc) - timedelta(seconds=20)
    pending = create_test_reminder(caregiver.id, user.id, scheduled_at=due)
    done = create_test_reminder(caregiver.id, user.id, scheduled_at=due)
    postponed = create_test_reminder(caregiver.id, user.id, scheduled_at=due)
    _status(db_session, done.id, "DONE")
    _status(db_session, postponed.id, "POSTPONED")

    result = ReminderRepository(db_session).get_reminders_due_now(window_seconds=60)
    assert {reminder.id for reminder in result} == {pending.id, postponed.id}


def test_offset_query_filters_by_time_and_terminal_status(
    db_session, create_test_caregiver, create_test_user, create_test_reminder
):
    caregiver, _ = create_test_caregiver()
    user = create_test_user(caregiver_id=caregiver.id)
    target = datetime.now(timezone.utc) - timedelta(minutes=5)
    eligible = create_test_reminder(caregiver.id, user.id, scheduled_at=target)
    resolved = create_test_reminder(caregiver.id, user.id, scheduled_at=target)
    outside = create_test_reminder(
        caregiver.id, user.id, scheduled_at=target - timedelta(minutes=2)
    )
    _status(db_session, resolved.id, "MISSED")

    result = ReminderRepository(db_session).get_reminders_at_offset(5)
    assert [reminder.id for reminder in result] == [eligible.id]
    assert outside.id not in {reminder.id for reminder in result}


def test_escalation_query_filters_age_status_and_enriches_user(
    db_session, create_test_caregiver, create_test_user, create_test_reminder
):
    caregiver, _ = create_test_caregiver()
    user = create_test_user(caregiver_id=caregiver.id)
    old = datetime.now(timezone.utc) - timedelta(minutes=20)
    eligible = create_test_reminder(caregiver.id, user.id, scheduled_at=old)
    resolved = create_test_reminder(caregiver.id, user.id, scheduled_at=old)
    stale = create_test_reminder(
        caregiver.id, user.id, scheduled_at=datetime.now(timezone.utc) - timedelta(hours=25)
    )
    _status(db_session, resolved.id, "UNABLE")

    result = ReminderRepository(db_session).get_reminders_to_escalate(delay_minutes=10)
    assert [reminder.id for reminder in result] == [eligible.id]
    assert eligible.user_first_name == "Test"
    assert stale.id not in {reminder.id for reminder in result}


def test_delete_by_user_removes_related_reminders_and_statuses(
    db_session, create_test_caregiver, create_test_user, create_test_reminder
):
    caregiver, _ = create_test_caregiver()
    user = create_test_user(caregiver_id=caregiver.id)
    reminder = create_test_reminder(caregiver.id, user.id)
    reminder_id = reminder.id
    _status(db_session, reminder_id, "DONE")

    assert ReminderRepository(db_session).delete_by_user_id(user.id) == 1
    assert db_session.query(ReminderModel).filter_by(_id=reminder_id).first() is None
    assert db_session.query(ReminderStatusModel).filter_by(_reminder_id=reminder_id).first() is None
    assert ReminderRepository(db_session).delete_by_user_id(user.id) == 0
