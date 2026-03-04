from unittest.mock import patch, MagicMock
import pytest


class TestSendEmailEncoding:
    """Tests that send_email uses base64 Content-Transfer-Encoding to prevent
    quoted-printable line breaks from corrupting long URLs in emails."""

    @patch("api.emails.render_to_string", return_value="<html>test</html>")
    @patch("api.emails.settings")
    def test_send_email_uses_base64_encoding(self, mock_settings, mock_render):
        """Verify that the HTML email part uses base64 Content-Transfer-Encoding
        instead of quoted-printable to avoid URL corruption with long domains."""
        from api.emails import send_email

        mock_settings.DEFAULT_FROM_EMAIL = "test@phase.dev"

        with patch("api.emails.EmailMultiAlternatives") as MockEmail:
            mock_email_instance = MagicMock()
            MockEmail.return_value = mock_email_instance

            result = send_email(
                "Test Subject",
                ["recipient@test.com"],
                "api/invite.html",
                {"key": "value"},
            )

            assert result is True
            MockEmail.assert_called_once_with(
                subject="Test Subject",
                body="",
                from_email="Phase <test@phase.dev>",
                to=["recipient@test.com"],
            )
            # Verify that attach was called with a MIMEText part
            mock_email_instance.attach.assert_called_once()
            mock_email_instance.send.assert_called_once_with(fail_silently=False)

    @patch("api.emails.render_to_string", return_value="<html>test</html>")
    @patch("api.emails.settings")
    def test_html_part_has_base64_transfer_encoding(self, mock_settings, mock_render):
        """Verify the actual MIMEText part is created with base64 encoding."""
        from api.emails import send_email
        from email.mime.text import MIMEText

        mock_settings.DEFAULT_FROM_EMAIL = "test@phase.dev"

        captured_parts = []

        def capture_attach(part):
            captured_parts.append(part)

        with patch("api.emails.EmailMultiAlternatives") as MockEmail:
            mock_email_instance = MagicMock()
            mock_email_instance.attach = capture_attach
            MockEmail.return_value = mock_email_instance

            send_email(
                "Test Subject",
                ["recipient@test.com"],
                "api/invite.html",
                {"key": "value"},
            )

        assert len(captured_parts) == 1
        html_part = captured_parts[0]
        assert isinstance(html_part, MIMEText)
        assert html_part["Content-Transfer-Encoding"] == "base64"
        assert html_part.get_content_type() == "text/html"

    @patch("api.emails.render_to_string")
    @patch("api.emails.settings")
    def test_long_url_preserved_in_base64_encoding(self, mock_settings, mock_render):
        """Simulate the exact scenario from the bug report: a long URL with many
        subdomains that would be corrupted by quoted-printable line wrapping."""
        from api.emails import send_email
        from email.mime.text import MIMEText

        # This is similar to the URL from the bug report
        long_url = "https://graphql-hive-dataservicelayer-prod.proddsl.zzzzzzz.aa.bbbbbb.cccc/join/3f6f16d1c"
        html_content = f'<a href="{long_url}">Join</a>'
        mock_render.return_value = html_content
        mock_settings.DEFAULT_FROM_EMAIL = "test@phase.dev"

        captured_parts = []

        def capture_attach(part):
            captured_parts.append(part)

        with patch("api.emails.EmailMultiAlternatives") as MockEmail:
            mock_email_instance = MagicMock()
            mock_email_instance.attach = capture_attach
            MockEmail.return_value = mock_email_instance

            send_email(
                "Invite",
                ["user@test.com"],
                "api/invite.html",
                {"invite_link": long_url},
            )

        html_part = captured_parts[0]
        # Decode the base64 payload and verify the URL is intact
        payload = html_part.get_payload(decode=True).decode("utf-8")
        assert long_url in payload
        # Verify no quoted-printable soft line breaks
        assert "=\n" not in html_part.get_payload()

    @patch("api.emails.render_to_string", return_value="<html>test</html>")
    @patch("api.emails.settings")
    def test_send_email_returns_false_on_smtp_error(self, mock_settings, mock_render):
        """Verify that SMTP errors are handled gracefully."""
        from api.emails import send_email
        from smtplib import SMTPException

        mock_settings.DEFAULT_FROM_EMAIL = "test@phase.dev"

        with patch("api.emails.EmailMultiAlternatives") as MockEmail:
            mock_email_instance = MagicMock()
            mock_email_instance.send.side_effect = SMTPException("Connection refused")
            MockEmail.return_value = mock_email_instance

            result = send_email(
                "Test Subject",
                ["recipient@test.com"],
                "api/invite.html",
                {"key": "value"},
            )

        assert result is False

    @patch("api.emails.render_to_string", return_value="<html>test</html>")
    @patch("api.emails.settings")
    def test_send_email_returns_false_on_unexpected_error(
        self, mock_settings, mock_render
    ):
        """Verify that unexpected errors are handled gracefully."""
        from api.emails import send_email

        mock_settings.DEFAULT_FROM_EMAIL = "test@phase.dev"

        with patch("api.emails.EmailMultiAlternatives") as MockEmail:
            mock_email_instance = MagicMock()
            mock_email_instance.send.side_effect = Exception("Unexpected error")
            MockEmail.return_value = mock_email_instance

            result = send_email(
                "Test Subject",
                ["recipient@test.com"],
                "api/invite.html",
                {"key": "value"},
            )

        assert result is False
