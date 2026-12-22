from __future__ import annotations


def gettext_noop(message: str) -> str:
    """Mark ``message`` as a msgid, without the settings Django's own reads at import."""
    return message
