"""Tests for PII sanitization before outbound AI calls."""

import pytest
from kazana_shared.security.pii import sanitize_pii


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Contact joe@example.com now", "Contact [REDACTED_EMAIL] now"),
        ("email: a.b+tag@sub.domain.co.uk!",
         "email: [REDACTED_EMAIL]!"),
        ("Call +254 712 345 678 today", "Call [REDACTED_PHONE] today"),
        ("tel (312) 555-0123 please", "tel [REDACTED_PHONE] please"),
        ("card 4111 1111 1111 1111 ok", "card [REDACTED_CARD] ok"),
        ("sk-abcdefghijklmnopqrstuvwxyz123456", "[REDACTED_SECRET]"),
        ("ghp_12345678901234567890123456789012", "[REDACTED_SECRET]"),
        ("plain text with no pii", "plain text with no pii"),
        ("", ""),
        (None, None),
    ],
)
def test_sanitize_pii(raw, expected):
    assert sanitize_pii(raw) == expected


def test_sanitize_does_not_mutate_input():
    original = "joe@example.com"
    sanitize_pii(original)
    assert original == "joe@example.com"