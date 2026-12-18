from __future__ import annotations

import json
from typing import Any

import pytest
from asgiref.sync import sync_to_async
from django_service_specs import (
    REFUSALS,
    ActionUnavailable,
    AdditionalInputRequired,
    ConflictingArguments,
    ContextRowNotFound,
    DispatchError,
    FileResult,
    InvalidArguments,
    NotPermitted,
    PermissionCheckDenied,
    PrincipalUnavailable,
    SelectorKind,
    SelectorSpec,
    ServiceConflict,
    ServiceError,
    ServiceNotFound,
    ServiceValidationError,
    unanswered_refusals,
)

from django_spec_html.http import utils
from django_spec_html.http.adispatch_request import adispatch_request
from django_spec_html.http.dispatch_request import dispatch_request
from django_spec_html.http.unsupported_media_type import UnsupportedMediaType
from django_spec_html.http.utils import (
    REFUSAL_STATUSES,
    answered_methods,
    refusal_outcome,
    refusal_status,
    success_response,
)
from django_spec_html.types.outcome import Outcome
from tests.dispatch.utils import Refuse
from tests.dispatch_app.models import Note
from tests.http.utils import ASYNC_FACTORY, FACTORY, body, note_spec, signed_in, titled_spec


@pytest.mark.parametrize(
    ("spec", "methods", "expected"),
    [
        (note_spec(), None, ("get", "head")),
        (titled_spec(), None, ("post",)),
        (titled_spec(), ("DELETE",), ("delete",)),
        (note_spec(), (), ()),
    ],
    ids=["selector", "service", "named", "none-named"],
)
def test_the_methods_a_spec_answers(spec: Any, methods: Any, expected: Any) -> None:
    assert answered_methods(spec, methods, label="SpecView") == expected


@pytest.mark.parametrize("status", [200, 201, 202])
def test_a_service_presenting_nothing_answers_an_empty_body_at_the_callers_status(
    status: int,
) -> None:
    # As djangorestframework-services answers: DRF drops Content-Type for None.
    response = success_response(titled_spec(), None, status)
    assert (response.status_code, response.content) == (status, b"")
    assert "Content-Type" not in response


@pytest.mark.parametrize(
    ("spec", "presented", "status"),
    [(titled_spec(), None, None), (titled_spec(), None, 204), (note_spec(), "Hello", 204)],
    ids=["default", "service-at-204", "read-at-204"],
)
def test_a_204_carries_no_body_and_no_content_type(spec: Any, presented: Any, status: Any) -> None:
    response = success_response(spec, presented, status)
    assert (response.status_code, response.content) == (204, b"")
    assert "Content-Type" not in response


def _nothing_left(*, result: Any) -> Any:
    return Note.objects.none()


@pytest.mark.django_db
def test_an_empty_re_read_keeps_the_callers_status() -> None:
    # The kernel keeps the caller's status; djangorestframework-services answers 204.
    spec = titled_spec(
        "done",
        output_selector_spec=SelectorSpec(kind=SelectorKind.RETRIEVE, selector=_nothing_left),
    )
    response = dispatch_request(spec, _posted(FACTORY), success_status=201)
    assert (response.status_code, response.content) == (201, b"")
    assert "Content-Type" not in response


def test_a_read_whose_value_is_none_answers_null_at_any_status() -> None:
    # A read's ``None`` is its value, not the absence of one, so it is a body.
    response = success_response(note_spec(allow_none=True), None, 201)
    assert (response.status_code, body(response)) == (201, None)


def _posted(factory: Any) -> Any:
    request = factory.post("/", data=json.dumps({"title": "x"}), content_type="application/json")
    return signed_in(request)


@pytest.mark.django_db(transaction=True)
async def test_both_entry_points_answer_through_success_response() -> None:
    # Each entry point builds its success answer here, so both answer an empty body alike.
    synced = await sync_to_async(dispatch_request)(
        titled_spec(None), _posted(FACTORY), success_status=201
    )
    awaited = await adispatch_request(titled_spec(None), _posted(ASYNC_FACTORY), success_status=201)
    for response in (synced, awaited):
        assert (response.status_code, response.content) == (201, b"")
        assert "Content-Type" not in response


def test_the_status_map_answers_every_kernel_refusal() -> None:
    # A gap in the map answers a refusal with the wrong row, or none.
    assert unanswered_refusals([(kind, status) for kind, status, _ in REFUSAL_STATUSES]) == ()
    assert unanswered_refusals([(kind, outcome) for kind, _, outcome in REFUSAL_STATUSES]) == ()


def test_every_refusal_has_a_row_of_its_own() -> None:
    # Three rows share their base's status, so no status tells their row was deleted.
    rows = [kind for kind, _, _ in REFUSAL_STATUSES]
    assert sorted(rows, key=str) == sorted({*REFUSALS, UnsupportedMediaType}, key=str)


def test_unsupported_media_type_is_415() -> None:
    # This package's own refusal, which the kernel's check does not ask about.
    assert refusal_status(UnsupportedMediaType()) == 415


@pytest.mark.parametrize(
    ("refused", "outcome"),
    [
        (InvalidArguments({}), Outcome.INVALID),
        (ConflictingArguments({}), Outcome.INVALID),
        (PermissionCheckDenied(check=Refuse(), spec=None), Outcome.DENIED),
        (NotPermitted(), Outcome.DENIED),
        (PrincipalUnavailable(), Outcome.DENIED),
        (UnsupportedMediaType(), Outcome.INVALID),
        (DispatchError(), Outcome.FAILED),
        (ServiceValidationError("x"), Outcome.INVALID),
        (ContextRowNotFound(), Outcome.DENIED),
        (ServiceNotFound(), Outcome.DENIED),
        (ActionUnavailable(code="x"), Outcome.FAILED),
        (ServiceConflict(), Outcome.FAILED),
        (AdditionalInputRequired("x"), Outcome.NEEDS_INPUT),
        (ServiceError(), Outcome.FAILED),
    ],
    ids=lambda value: type(value).__name__,
)
def test_every_refusal_has_its_outcome(
    refused: DispatchError | ServiceError, outcome: Outcome
) -> None:
    # Each outcome row is held on its own, as no status tells two wrong outcomes apart.
    assert refusal_outcome(refused) is outcome


def test_a_success_status_is_kept() -> None:
    response = utils.file_response(FileResult(b"x", filename="x.bin"), status=201)
    response.close()
    assert (response.status_code, response["Content-Type"]) == (201, "application/octet-stream")
