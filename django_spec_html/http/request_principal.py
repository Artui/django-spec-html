from __future__ import annotations

from typing import Any

from django.http import HttpRequest
from django_service_specs import UNSET, PrincipalUnavailable, is_deactivated

from django_spec_html.http.seat_subject import seat_subject


def request_principal(request: HttpRequest, principal: Any = UNSET) -> Any:
    """``principal``, or ``request.user``, anonymous included, unless its account is deactivated.

    How ``dispatch_request``, ``adispatch_request`` and both spec views read
    the principal, public so that a host's own view - one rendering a page, or
    reading its arguments some other way - reads it by the same rule, and
    refuses before it reads anything else of the request.

    Anonymous is passed through because a permission check is what decides
    whether anonymous may act, and the spec declares that check; refusing it
    here would make every spec's policy stricter than the one it states.

    A deactivated account is refused, by the rule dispatch itself applies and
    ``resolve_principal`` applies off HTTP: ``ModelBackend`` never logs one in,
    but ``AllowAllUsersModelBackend`` and a project's own backend may. The rule
    asks about authenticated users alone, since ``AnonymousUser.is_active`` is
    ``False``, and a custom user model with no ``is_active`` reads as active.
    Dispatch would refuse the same user; refusing here as well is what keeps
    the request unread for one, as ``adispatch`` resolves a ``principal_id``
    before looking at its arguments.

    Touching ``request.user`` evaluates the lazy object AuthenticationMiddleware
    leaves there, which is a session query, so an async caller calls this off
    the event loop, as ``adispatch_request`` does.

    ``principal`` is whom the host says the request runs as, where that is not
    ``request.user``: a user, an ``ActingFor`` or an ``Impersonating``. The same
    rule refuses it, for any link of a chain and for either person of an
    impersonation. An admitted ``Impersonating`` seats its subject as
    ``request.user``, for ``request.auser()`` too, so code that reads the
    request sees the person the call runs as; the project's policy is asked
    first, so a refused one leaves the request as it was. Any other principal leaves
    ``request.user`` as the transport set it. Reading one again seats the
    same person.

    Raises:
        PrincipalUnavailable: an authenticated user whose ``is_active`` is false.
        NotPermitted: ``SERVICE_SPECS_IMPERSONATION_POLICY`` refuses an ``Impersonating``.
        ImproperlyConfigured: ``principal`` is ``None``, which names nobody.
    """
    handed = principal is not UNSET
    whom = principal if handed else request.user
    if is_deactivated(whom):
        raise PrincipalUnavailable()
    if handed:
        seat_subject(request, whom)
    return whom
