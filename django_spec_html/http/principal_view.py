from __future__ import annotations

from typing import Any, Final

from asgiref.sync import sync_to_async
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest
from django.utils.functional import SimpleLazyObject
from django.views import View
from django_service_specs import UNSET, NotPermitted, PrincipalUnavailable

from django_spec_html.http.seat_subject import seat_subject

_READERS: Final = ("user", "auser")
"""The names a request's user is read by, from sync code and from async code."""


class PrincipalView(View):
    """A view whose ``get_principal`` says whom a request runs as, asked once, on first need."""

    _handed: Any = UNSET

    def get_principal(self, request: HttpRequest) -> Any:
        """Whom this request runs as: a user, an ``ActingFor`` or an ``Impersonating``."""
        return request.user

    def setup(self, request: HttpRequest, *args: Any, **kwargs: Any) -> None:
        """Django's ``setup``, then a ``request.user`` that asks an overridden hook when read."""
        super().setup(request, *args, **kwargs)
        self._given: dict[str, Any] = {}
        self._waiting: dict[str, Any] = {}
        if not self._answers():
            return

        async def auser() -> Any:
            await sync_to_async(self._seated, thread_sensitive=True)(request)
            return await request.auser()

        self._given = {name: vars(request)[name] for name in _READERS if name in vars(request)}
        self._waiting = {"user": SimpleLazyObject(lambda: self._seated(request))}
        if "auser" in self._given:
            self._waiting["auser"] = auser
        vars(request).update(self._waiting)

    def handed_principal(self, request: HttpRequest) -> Any:
        """The hook's answer, its subject seated, or ``UNSET`` where the hook is the default."""
        if self._handed is UNSET and self._answers():
            self._give_back(request)
            principal = self.get_principal(request)
            seat_subject(request, principal)
            self._handed = principal
        return self._handed

    def _answers(self) -> bool:
        """Whether a subclass or ``as_view()`` gave the hook an answer of its own."""
        return getattr(self.get_principal, "__func__", None) is not PrincipalView.get_principal

    def _give_back(self, request: HttpRequest) -> None:
        """Return the transport's own user for the hook to read, unless the view set another."""
        for name, waiting in self._waiting.items():
            if vars(request).get(name) is waiting:
                del vars(request)[name]
                vars(request).update({k: v for k, v in self._given.items() if k == name})

    def _seated(self, request: HttpRequest) -> Any:
        """The user once the hook has answered; its refusal is Django's, for code ahead of ours."""
        try:
            self.handed_principal(request)
        except (NotPermitted, PrincipalUnavailable) as refused:
            raise PermissionDenied(refused.message) from refused
        return request.user
