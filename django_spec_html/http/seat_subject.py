from __future__ import annotations

from typing import Any

from django.core.exceptions import ImproperlyConfigured
from django_service_specs import Impersonating


def seat_subject(request: Any, principal: Any) -> None:
    """Make an impersonation's subject ``request``'s user, for its sync and async readers both."""
    if principal is None:
        raise ImproperlyConfigured(
            "The principal of a request is None, which names nobody: get_principal() and "
            "principal= answer a user (request.user, anonymous included), an ActingFor or an "
            "Impersonating."
        )
    if not isinstance(principal, Impersonating):
        return
    subject = principal.subject

    async def auser() -> Any:
        return subject

    request.user = subject
    request.auser = auser
