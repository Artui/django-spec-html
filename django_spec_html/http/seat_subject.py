from __future__ import annotations

from typing import Any, Final

from django.core.exceptions import ImproperlyConfigured
from django_service_specs import (
    Impersonating,
    SelectorKind,
    SelectorSpec,
    Unrestricted,
    authorize,
)

_ANY_CALL: Final = SelectorSpec(
    kind=SelectorKind.LIST, selector=lambda: (), permissions=(Unrestricted(),)
)
"""A spec that refuses nobody itself, so authorizing it asks the impersonation policy alone."""


def seat_subject(request: Any, principal: Any) -> None:
    """Make an impersonation's subject ``request``'s user, once the project's policy allows it."""
    if principal is None:
        raise ImproperlyConfigured(
            "The principal of a request is None, which names nobody: get_principal() and "
            "principal= answer a user (request.user, anonymous included), an ActingFor or an "
            "Impersonating."
        )
    if not isinstance(principal, Impersonating):
        return
    subject = principal.subject
    if vars(request).get("user") is not subject:
        authorize(_ANY_CALL, principal)

    async def auser() -> Any:
        return subject

    request.user = subject
    request.auser = auser
