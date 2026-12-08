"""Unit tests for Expo notification payload handling and responses."""

from unittest.mock import Mock, patch

from exponent_server_sdk import PushServerError

from app.services.notification_services import NotificationService


def test_send_notification_returns_empty_result_without_tokens():
    service = NotificationService()

    assert service.send_notification([], "Title", "Body") == {
        "success": [],
        "errors": [],
    }


def test_send_notification_rejects_invalid_tokens():
    service = NotificationService()

    with patch("app.services.notification_services.PushClient.is_exponent_push_token", return_value=False):
        result = service.send_notification(["invalid"], "Title", "Body")

    assert result == {"success": [], "errors": ["No valid tokens"]}


def test_send_notification_collects_success_and_ticket_error():
    service = NotificationService()
    service.push_client = Mock()
    service.push_client.publish_multiple.return_value = [
        Mock(is_success=Mock(return_value=True), id="ticket-1"),
        Mock(is_success=Mock(return_value=False), message="DeviceNotRegistered"),
    ]
    valid_tokens = ["ExponentPushToken[one]", "ExponentPushToken[two]"]

    with patch(
        "app.services.notification_services.PushClient.is_exponent_push_token",
        return_value=True,
    ):
        result = service.send_notification(valid_tokens, "Title", "Body")

    assert result == {
        "success": [{"token": valid_tokens[0], "ticket_id": "ticket-1"}],
        "errors": [{"token": valid_tokens[1], "error": "DeviceNotRegistered"}],
        "total_sent": 1,
        "total_failed": 1,
    }
    service.push_client.publish_multiple.assert_called_once()


def test_send_notification_splits_requests_at_expo_limit():
    service = NotificationService()
    service.push_client = Mock()
    service.push_client.publish_multiple.side_effect = lambda chunk: [
        Mock(is_success=Mock(return_value=True), id=f"ticket-{index}")
        for index, _ in enumerate(chunk)
    ]
    tokens = [f"ExponentPushToken[{index}]" for index in range(101)]

    with patch(
        "app.services.notification_services.PushClient.is_exponent_push_token",
        return_value=True,
    ):
        result = service.send_notification(tokens, "Title", "Body")

    assert [len(call.args[0]) for call in service.push_client.publish_multiple.call_args_list] == [100, 1]
    assert result["total_sent"] == 101
    assert result["total_failed"] == 0


def test_send_notification_returns_server_error_for_failed_chunk():
    service = NotificationService()
    service.push_client = Mock()
    service.push_client.publish_multiple.side_effect = PushServerError(
        "Expo unavailable", response=Mock()
    )

    with patch(
        "app.services.notification_services.PushClient.is_exponent_push_token",
        return_value=True,
    ):
        result = service.send_notification(["ExponentPushToken[one]"], "Title", "Body")

    assert result["success"] == []
    assert result["errors"] == [{"error": "Server error: Expo unavailable"}]
    assert result["total_failed"] == 1


def test_send_notification_captures_unexpected_client_errors():
    service = NotificationService()
    service.push_client = Mock()
    service.push_client.publish_multiple.side_effect = RuntimeError("network failure")

    with patch(
        "app.services.notification_services.PushClient.is_exponent_push_token",
        return_value=True,
    ):
        result = service.send_notification(["ExponentPushToken[one]"], "Title", "Body")

    assert result["errors"] == [{"error": "Unexpected error: network failure"}]
    assert result["total_failed"] == 1


def test_send_reminder_notification_builds_payload_and_defaults_body():
    service = NotificationService()
    service.send_notification = Mock(return_value={"success": [], "errors": []})

    service.send_reminder_notification(
        ["ExponentPushToken[one]"],
        "Appointment",
        reminder_id="reminder-1",
        extra_data={"attempt": 2},
    )

    service.send_notification.assert_called_once_with(
        tokens=["ExponentPushToken[one]"],
        title="Appointment",
        body="Vous avez un rappel",
        data={
            "type": "reminder",
            "reminder_id": "reminder-1",
            "title": "Appointment",
            "message": "Vous avez un rappel",
            "attempt": 2,
        },
        sound="default",
        priority="high",
    )


def test_send_reminder_notification_without_id_omits_reminder_id():
    service = NotificationService()
    service.send_notification = Mock(return_value={"success": [], "errors": []})

    service.send_reminder_notification(["token"], "Title", "Description")

    assert service.send_notification.call_args.kwargs["data"] == {
        "type": "reminder",
        "title": "Title",
        "message": "Description",
    }
