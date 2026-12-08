"""Integration tests for escalation history and cooldown checks."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.models.escalation_log import EscalationLogModel
from app.persistence.escalation_log_repository import EscalationLogRepository


def test_escalation_repository_reads_and_logs_latest_entry(
    db_session, create_test_caregiver, create_test_user
):
    caregiver, _ = create_test_caregiver()
    user = create_test_user(caregiver_id=caregiver.id)
    repository = EscalationLogRepository(db_session)

    assert repository.get_last_escalation(caregiver.id, user.id) is None
    assert repository.was_recently_escalated(caregiver.id, user.id) is False

    logged = repository.log_escalation(caregiver.id, user.id, reminder_count=3)

    assert logged.id is not None
    assert logged.caregiver_id == caregiver.id
    assert logged.user_id == user.id
    assert logged.reminder_count == 3
    assert repository.get_last_escalation(caregiver.id, user.id).id == logged.id
    assert repository.was_recently_escalated(caregiver.id, user.id) is True


def test_escalation_repository_uses_most_recent_matching_user_and_cooldown(
    db_session, create_test_caregiver, create_test_user
):
    caregiver, _ = create_test_caregiver()
    user = create_test_user(caregiver_id=caregiver.id)
    other_user = create_test_user(caregiver_id=caregiver.id)
    old = EscalationLogModel()
    old.caregiver_id = caregiver.id
    old.user_id = user.id
    old._sent_at = datetime.now(timezone.utc) - timedelta(hours=2)
    old.reminder_count = 1
    db_session.add(old)
    db_session.commit()
    repository = EscalationLogRepository(db_session)

    assert repository.was_recently_escalated(caregiver.id, user.id) is False
    assert repository.get_last_escalation(caregiver.id, other_user.id) is None

    newest = repository.log_escalation(caregiver.id, user.id, reminder_count=5)

    assert repository.get_last_escalation(caregiver.id, user.id).id == newest.id
    assert repository.was_recently_escalated(caregiver.id, user.id, cooldown_minutes=30) is True
    assert repository.was_recently_escalated(uuid4(), user.id) is False


def test_escalation_repository_treats_naive_timestamp_as_utc(
    db_session, create_test_caregiver, create_test_user
):
    caregiver, _ = create_test_caregiver()
    user = create_test_user(caregiver_id=caregiver.id)
    entry = EscalationLogModel()
    entry.caregiver_id = caregiver.id
    entry.user_id = user.id
    entry._sent_at = datetime.now(timezone.utc).replace(tzinfo=None)
    entry.reminder_count = 1
    db_session.add(entry)
    db_session.commit()

    assert EscalationLogRepository(db_session).was_recently_escalated(
        caregiver.id, user.id
    ) is True
