from __future__ import annotations

from typing import Any

from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.urls import path
from django.views.decorators.http import require_POST
from django_service_specs import (
    FormValidator,
    Impersonating,
    PrincipalUnavailable,
    ServiceSpec,
)

from django_spec_html import SpecFormView, SpecSelectorView, SpecView
from docs.examples.http import IsSignedIn, list_notes_spec


# --8<-- [start:policy]
def may_impersonate(actor: Any, subject: Any) -> bool:
    """Support staff may log in as a customer, never as a colleague."""
    return actor.is_active and actor.is_staff and not (subject.is_staff or subject.is_superuser)


# --8<-- [end:policy]


# --8<-- [start:session]
SESSION_KEY = "impersonated_user"


@require_POST
def start(request: HttpRequest, pk: int) -> HttpResponse:
    subject = get_user_model().objects.filter(pk=pk).first()
    if subject is None or not may_impersonate(request.user, subject):
        raise PermissionDenied
    request.session[SESSION_KEY] = subject.pk
    return redirect("notes")


@require_POST
def stop(request: HttpRequest) -> HttpResponse:
    request.session.pop(SESSION_KEY, None)
    return redirect("notes")


# --8<-- [end:session]


# --8<-- [start:hook]
class ImpersonationMixin:
    def get_principal(self, request: HttpRequest) -> Any:
        pk = request.session.get(SESSION_KEY)
        if pk is None:
            return request.user
        subject = get_user_model().objects.filter(pk=pk).first()
        if subject is None:
            raise PrincipalUnavailable("The person you were logged in as is gone.")
        return Impersonating(actor=request.user, subject=subject)


# --8<-- [end:hook]


# --8<-- [start:opt_out]
class NewEmail(forms.Form):
    email = forms.EmailField()


def change_email(*, user: Any, data: dict[str, Any]) -> None:
    user.email = data["email"]
    user.save(update_fields=["email"])


change_email_spec = ServiceSpec(
    service=change_email,
    permissions=[IsSignedIn()],
    validator=FormValidator(NewEmail),
    allow_impersonation=False,
)
# --8<-- [end:opt_out]


# --8<-- [start:urls]
class Notes(ImpersonationMixin, SpecSelectorView):
    spec = list_notes_spec
    template_name = "spec_impersonated.html"
    display_rows = False  # the template writes its own rows


class ChangeEmail(ImpersonationMixin, SpecFormView):
    spec = change_email_spec
    success_url = "/notes/"


class NotesJson(ImpersonationMixin, SpecView):
    spec = list_notes_spec


urlpatterns = [
    path("notes/", Notes.as_view(), name="notes"),
    path("notes.json", NotesJson.as_view()),
    path("email/", ChangeEmail.as_view()),
    path("impersonate/<int:pk>/", start, name="impersonate"),
    path("impersonate/stop/", stop, name="impersonate-stop"),
]
# --8<-- [end:urls]
