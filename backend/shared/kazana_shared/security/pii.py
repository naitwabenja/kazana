"""PII sanitization before sending data to external AI providers.

LLMs are third parties; user PII must not be sent to them. This module
redacts common personal identifiers from prompt/source text so the AI still
gets useful context without leaking emails, phone numbers, or account IDs.

It is a defense-in-depth layer, not a substitute for data minimization at the
source. Sanitizers are intentionally conservative: they replace matches with
stable redaction tokens and never mutate in place.
"""

from __future__ import annotations

import re


def sanitize_pii(text: str) -> str:
    """Redact common PII from a string and return the cleaned copy.

    Handles: email addresses, phone numbers (international/US/EU formats),
    credit-card-like numbers, and bare account URNs. Unrecognized identifiers
    are left untouched.
    """
    if not text:
        return text

    result = text

    # Credit-card-like sequences first (16-digit groupings) so they are not
    # consumed by the looser phone regex.
    result = re.sub(
        r"\b(?:\d[ \-\.]?){15,19}\d\b",
        "[REDACTED_CARD]",
        result,
    )

    # Emails
    result = re.sub(
        r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}",
        "[REDACTED_EMAIL]",
        result,
    )

    # International phone numbers: +<1-3 digits> <groupings> or (area) grouping.
    result = re.sub(
        r"(?:(?:\+|00)\d{1,3}[ \-\.]?)?(?:\(\d{2,4}\)[ \-\.]?)?"
        r"\d{2,4}[ \-\.]\d{3,4}[ \-\.]\d{3,4}",
        "[REDACTED_PHONE]",
        result,
    )

    # US-style "(312) 555-0123".
    result = re.sub(
        r"\(\d{3}\)[ \-\.]\d{3}[ \-\.]\d{4}",
        "[REDACTED_PHONE]",
        result,
    )

    # Bare account/API-key URNs (sk-..., sk_..., ghp_...).
    result = re.sub(
        r"\b(?:sk|pk|rk|ghp|gho)[\-_][A-Za-z0-9]{20,}\b",
        "[REDACTED_SECRET]",
        result,
    )

    return result