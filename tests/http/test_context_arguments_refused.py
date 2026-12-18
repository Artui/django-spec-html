from __future__ import annotations

import dataclasses
from typing import Any

import pytest
from django.core.exceptions import ImproperlyConfigured
from django_service_specs import (
    ContextArguments,
    Parameter,
    Parameters,
    SelectorKind,
    SelectorSpec,
    ServiceSpec,
    Unrestricted,
)

from django_spec_html.http.spec_view import SpecView
from django_spec_html.views.spec_confirm_view import SpecConfirmView
from django_spec_html.views.spec_form_view import SpecFormView
from django_spec_html.views.spec_selector_view import SpecSelectorView

CONTEXT = ContextArguments(
    parameters=Parameters.of(Parameter("group", "integer", required=True)),
    build=lambda: {"view": object()},
)


def _row(*, pk: int) -> Any:
    return None


def _service(*, instance: Any = None) -> None: ...


SELECTOR = SelectorSpec(kind=SelectorKind.LIST, selector=lambda: [], context_arguments=CONTEXT)
SERVICE = ServiceSpec(service=_service, permissions=[Unrestricted()], context_arguments=CONTEXT)


@pytest.mark.parametrize(
    ("view", "spec"),
    [
        (SpecView, SERVICE),
        (SpecView, SELECTOR),
        (SpecConfirmView, SERVICE),
        (SpecFormView, SERVICE),
        (SpecSelectorView, SELECTOR),
    ],
    ids=["json-service", "json-selector", "confirm", "form", "selector-page"],
)
def test_a_spec_declaring_context_arguments_is_refused_at_as_view(view: Any, spec: Any) -> None:
    with pytest.raises(ImproperlyConfigured, match="context_arguments.*original spec"):
        view.as_view(
            spec=spec, **({"success_url": "/"} if view in (SpecConfirmView, SpecFormView) else {})
        )


def test_the_original_spec_is_served() -> None:
    SpecView.as_view(spec=dataclasses.replace(SERVICE, context_arguments=None))
