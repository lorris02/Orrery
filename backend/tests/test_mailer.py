from unittest.mock import MagicMock

import pytest
from pydantic import SecretStr

from app import mailer
from app.config import settings


@pytest.fixture
def smtp(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    smtp_class = MagicMock()
    monkeypatch.setattr("smtplib.SMTP", smtp_class)
    connection: MagicMock = smtp_class.return_value.__enter__.return_value
    return connection


def configure(monkeypatch: pytest.MonkeyPatch, *, tls: bool, user: str, password: str) -> None:
    monkeypatch.setattr(settings, "smtp_tls", tls)
    monkeypatch.setattr(settings, "smtp_user", user)
    monkeypatch.setattr(settings, "smtp_password", SecretStr(password))


def test_sends_plain_message_without_login(
    smtp: MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    configure(monkeypatch, tls=False, user="", password="")

    mailer.send_email("to@example.com", "Hello", "Body text")

    message = smtp.send_message.call_args.args[0]
    assert message["To"] == "to@example.com"
    assert message["Subject"] == "Hello"
    assert message.get_content().strip() == "Body text"
    smtp.starttls.assert_not_called()
    smtp.login.assert_not_called()


def test_starts_tls_before_login(smtp: MagicMock, monkeypatch: pytest.MonkeyPatch) -> None:
    configure(monkeypatch, tls=True, user="fake-user", password="fake-password")

    mailer.send_email("to@example.com", "Hello", "Body text")

    assert [call[0] for call in smtp.method_calls] == ["starttls", "login", "send_message"]
    smtp.login.assert_called_once_with("fake-user", "fake-password")
