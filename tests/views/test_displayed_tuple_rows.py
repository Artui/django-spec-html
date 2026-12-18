from __future__ import annotations

import dataclasses
from typing import Annotated

from django_service_specs import (
    DataclassPresenter,
    FieldMarking,
    SelectorKind,
    SelectorSpec,
    audience_projection_for_spec,
)

from django_spec_html.views.utils import displayed


@dataclasses.dataclass
class Kid:
    name: str
    secret: Annotated[str, FieldMarking.hidden()]


@dataclasses.dataclass
class Parent:
    pk: Annotated[int, FieldMarking.handle()]
    title: Annotated[str, FieldMarking.label()]
    kids: tuple[Kid, ...]


def test_a_hidden_field_in_a_tuple_of_rows_is_not_displayed() -> None:
    spec = SelectorSpec(
        kind=SelectorKind.RETRIEVE, selector=lambda: None, presenter=DataclassPresenter(Parent)
    )
    row = {"pk": 1, "title": "P", "kids": (dataclasses.asdict(Kid("a", "s3cret")),)}
    shown = displayed(row, audience_projection_for_spec(spec))
    assert "s3cret" not in repr(shown)
