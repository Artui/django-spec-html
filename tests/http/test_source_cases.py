from __future__ import annotations

import json
from typing import Any

import pytest
from django.core.exceptions import ImproperlyConfigured
from django_service_specs import (
    SOURCE_CASES,
    ConflictingArguments,
    Parameter,
    Parameters,
    ServerArguments,
    SourceCase,
)

from django_spec_html.http.request_arguments import request_arguments
from tests.http.utils import FACTORY, reading

SPEC = reading(
    Parameters.of(
        Parameter("club", "integer", required=True),
        Parameter("note", "string"),
        Parameter("owner", "integer"),
    )
)
OWNED = ServerArguments(values={"owner": 5})


def get(case: SourceCase) -> Any:
    return FACTORY.get("/", {name: str(value) for name, value in case.sent.items()})


def form(case: SourceCase) -> Any:
    return FACTORY.post("/", {name: str(value) for name, value in case.sent.items()})


def body(case: SourceCase) -> Any:
    return FACTORY.post("/", json.dumps(case.sent), content_type="application/json")


@pytest.mark.parametrize("make", [get, form, body], ids=["query", "form", "json"])
@pytest.mark.parametrize("case", SOURCE_CASES, ids=lambda case: case.name)
def test_every_source_case_is_answered_alike(case: SourceCase, make: Any) -> None:
    reads = lambda: request_arguments(  # noqa: E731
        make(case), SPEC, url_kwargs=case.route, server_arguments=OWNED
    )
    if case.conflict:
        with pytest.raises(ConflictingArguments) as refused:
            reads()
        assert tuple(sorted(refused.value.detail)) == case.conflict
        assert {each.code for each in refused.value.detail[case.conflict[0]]} == {"conflict"}
    else:
        assert reads() == case.arguments


def test_a_capture_filling_a_server_name_is_refused_each_request() -> None:
    with pytest.raises(ImproperlyConfigured, match="which the server fills"):
        request_arguments(
            FACTORY.get("/"), SPEC, url_kwargs={"club": "1", "owner": "2"}, server_arguments=OWNED
        )
