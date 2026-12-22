from __future__ import annotations

import dataclasses
import types
from typing import Any

import pytest
from django import forms
from django.core.exceptions import BadRequest, ImproperlyConfigured, PermissionDenied
from django.http import Http404, HttpResponse, QueryDict
from django.shortcuts import get_object_or_404
from django.urls import path
from django_service_specs import (
    ContextArguments,
    FormValidator,
    Parameter,
    Parameters,
    PermissionCheck,
    ServerArguments,
    ServiceSpec,
)

from django_spec_html.views.spec_confirm_view import SpecConfirmView
from django_spec_html.views.spec_form_set_view import SpecFormSetView
from django_spec_html.views.spec_form_view import SpecFormView
from django_spec_html.views.spec_selector_view import SpecSelectorView
from django_spec_html.views.utils import scope_form, scope_hidden, scope_missing, scope_read
from tests.dispatch.utils import OPEN, make_user
from tests.dispatch_app.models import Note
from tests.http.utils import FACTORY, signed_in
from tests.views.test_spec_confirm_view import ONE_NOTE, archive
from tests.views.test_spec_selector_view import TitleFilters, listing, shown

pytestmark = pytest.mark.django_db

urlpatterns = [path("done/", lambda request: HttpResponse(), name="done")]
BUILT: list[int] = []
ASKED: list[str] = []


def shelf_view(*, user: Any, arguments: Any) -> dict[str, Any]:
    BUILT.append(arguments["shelf"])
    shelf = get_object_or_404(Note.objects.filter(owner=user), pk=arguments["shelf"])
    if shelf.title == "Forbidden":
        raise PermissionDenied
    return {"view": types.SimpleNamespace(kwargs={"shelf": shelf})}


class OnAnOpenShelf(PermissionCheck):
    message = "That shelf is locked."

    def has_permission(self, principal: Any, spec: Any, *, view: Any) -> bool:
        ASKED.append("class")
        return view.kwargs["shelf"].title != "Locked"


SHELF = ContextArguments(
    parameters=Parameters.of(Parameter("shelf", "integer", required=True)), build=shelf_view
)


class TitleForm(forms.Form):
    title = forms.CharField()


def rename(*, instance: Note, data: Any) -> Note:
    instance.title = data["title"]
    instance.save(update_fields=["title"])
    return instance


CONFIRM = ServiceSpec(
    service=archive,
    permissions=[OnAnOpenShelf()],
    context_arguments=SHELF,
    instance_selector_spec=ONE_NOTE,
)
FORM = ServiceSpec(
    service=rename,
    permissions=[OnAnOpenShelf()],
    validator=FormValidator(TitleForm),
    context_arguments=SHELF,
    instance_selector_spec=ONE_NOTE,
)


@pytest.fixture(autouse=True)
def fresh(settings: Any) -> None:
    settings.ROOT_URLCONF = __name__
    BUILT.clear()
    ASKED.clear()


@pytest.fixture
def ada() -> Any:
    return make_user("ada")


@pytest.fixture
def note(ada: Any) -> Note:
    return Note.objects.create(owner=ada, title="Buy milk")


def confirm(**initkwargs: Any) -> Any:
    return SpecConfirmView.as_view(
        spec=CONFIRM, success_url="/done/", route_kwargs=("pk",), **initkwargs
    )


def form_page() -> Any:
    return SpecFormView.as_view(spec=FORM, success_url="/done/", route_kwargs=("pk",))


def rendered(response: Any) -> Any:
    response.render()
    return response


class TestAPageGivenNoScope:
    def test_a_get_renders_the_scope_fields_alone_and_asks_no_check(
        self, ada: Any, note: Note
    ) -> None:
        response = rendered(confirm()(signed_in(FACTORY.get("/"), ada), pk=note.pk))
        assert response.status_code == 200
        assert response.context_data["scope_only"] is True
        assert list(response.context_data["form"].fields) == ["shelf"]
        assert (ASKED, BUILT) == ([], [])

    def test_a_scope_that_does_not_read_is_asked_for_again(self, ada: Any, note: Note) -> None:
        response = rendered(confirm()(signed_in(FACTORY.get("/?shelf=abc"), ada), pk=note.pk))
        assert response.context_data["scope_only"] is True
        assert BUILT == []

    def test_a_post_without_it_runs_nothing(self, ada: Any, note: Note) -> None:
        response = rendered(confirm()(signed_in(FACTORY.post("/"), ada), pk=note.pk))
        assert response.context_data["scope_only"] is True
        assert Note.objects.get().archived is False


class TestAConfirmationGivenAScope:
    def test_a_get_with_the_scope_shows_the_row(self, ada: Any, note: Note) -> None:
        request = signed_in(FACTORY.get(f"/?shelf={note.pk}"), ada)
        response = rendered(confirm()(request, pk=note.pk))
        assert response.context_data["target"] == note
        assert "scope_only" not in response.context_data
        assert [note.pk] == BUILT

    def test_a_post_runs_the_call_and_asks_build_once(self, ada: Any, note: Note) -> None:
        request = signed_in(FACTORY.post("/", {"shelf": str(note.pk)}), ada)
        response = confirm()(request, pk=note.pk)
        assert response.status_code == 302
        assert Note.objects.get().archived is True
        assert [note.pk] == BUILT

    def test_a_shelf_that_is_not_the_callers_answers_as_one_that_is_not_there(
        self, ada: Any, note: Note
    ) -> None:
        theirs = Note.objects.create(owner=make_user("bo"), title="Theirs")
        for missing in (theirs.pk, theirs.pk + 1000):
            request = signed_in(FACTORY.get(f"/?shelf={missing}"), ada)
            with pytest.raises(Http404):
                confirm()(request, pk=note.pk)

    def test_a_refusal_by_the_check_is_a_403(self, ada: Any) -> None:
        locked = Note.objects.create(owner=ada, title="Locked")
        request = signed_in(FACTORY.get(f"/?shelf={locked.pk}"), ada)
        with pytest.raises(PermissionDenied):
            confirm()(request, pk=locked.pk)


class TestAFormGivenAScope:
    def test_the_scope_fields_come_ahead_of_the_specs_own(self, ada: Any, note: Note) -> None:
        response = rendered(
            form_page()(signed_in(FACTORY.get(f"/?shelf={note.pk}"), ada), pk=note.pk)
        )
        assert list(response.context_data["form"].fields) == ["shelf", "title"]
        assert response.context_data["form"]["shelf"].value() == note.pk

    def test_a_post_renames_the_note(self, ada: Any, note: Note) -> None:
        data = {"shelf": str(note.pk), "title": "Fresh"}
        response = form_page()(signed_in(FACTORY.post("/", data), ada), pk=note.pk)
        assert response.status_code == 302
        assert Note.objects.get().title == "Fresh"
        assert [note.pk] == BUILT


class TestASelectorPage:
    def test_it_reads_the_scope_from_its_query_string(self, ada: Any, note: Note) -> None:
        spec = listing(context_arguments=SHELF, selector=lambda: Note.objects.all())
        response = shown(spec, f"shelf={note.pk}", user=ada)
        assert response.status_code == 200
        assert [note.pk] == BUILT

    def test_without_it_the_scope_fields_come_first(self, ada: Any) -> None:
        spec = listing(context_arguments=SHELF, selector=lambda: Note.objects.all())
        response = shown(spec, "", user=ada)
        assert response.context_data["scope_only"] is True
        assert BUILT == []


def test_the_scope_page_asks_only_for_what_the_route_does_not_give(ada: Any, note: Note) -> None:
    two = ContextArguments(
        parameters=Parameters.of(
            Parameter("shelf", "integer", required=True), Parameter("tag", "string", required=True)
        ),
        build=shelf_view,
    )
    spec = ServiceSpec(
        service=archive, permissions=OPEN, context_arguments=two, instance_selector_spec=ONE_NOTE
    )
    view = SpecConfirmView.as_view(spec=spec, success_url="/done/", route_kwargs=("pk", "shelf"))
    response = rendered(view(signed_in(FACTORY.get("/"), ada), pk=note.pk, shelf=str(note.pk)))
    assert response.context_data["scope_only"] is True
    assert list(response.context_data["form"].fields) == ["tag"]


class TestASelectorScopeTheRouteCaptures:
    SPEC = staticmethod(
        lambda: listing(context_arguments=SHELF, selector=lambda: Note.objects.all())
    )

    def test_the_page_does_not_ask_for_what_the_route_gives(self, ada: Any, note: Note) -> None:
        response = shown(
            self.SPEC(), "", user=ada, route_kwargs=("shelf",), url_kwargs={"shelf": str(note.pk)}
        )
        assert "scope_only" not in response.context_data
        assert [note.pk] == BUILT

    def test_a_query_differing_from_the_route_is_a_400_naming_the_scope(
        self, ada: Any, note: Note
    ) -> None:
        response = shown(
            self.SPEC(),
            f"shelf={note.pk + 1}",
            user=ada,
            route_kwargs=("shelf",),
            url_kwargs={"shelf": str(note.pk)},
        )
        assert response.status_code == 400
        assert response.context_data["errors"][0].startswith("shelf: ")
        assert BUILT == []


class ShortForm(forms.Form):
    title = forms.CharField(max_length=3)


TAKEN: list[Any] = []


def take(*, data: Any) -> list[Any]:
    TAKEN.append(data)
    return data


class TestAFormsetGivenAScope:
    SPEC = ServiceSpec(
        service=take,
        permissions=[OnAnOpenShelf()],
        validator=FormValidator(TitleForm),
        context_arguments=SHELF,
        many=True,
    )

    @staticmethod
    def rows(**extra: str) -> dict[str, str]:
        base = {
            "form-TOTAL_FORMS": "1",
            "form-INITIAL_FORMS": "0",
            "form-MIN_NUM_FORMS": "0",
            "form-MAX_NUM_FORMS": "1000",
            "form-0-title": "One",
        }
        return {**base, **extra}

    def view(self, **initkwargs: Any) -> Any:
        return SpecFormSetView.as_view(spec=self.SPEC, success_url="/done/", **initkwargs)

    def test_without_the_scope_the_page_asks_for_it_alone(self, ada: Any) -> None:
        TAKEN.clear()
        response = rendered(self.view()(signed_in(FACTORY.get("/"), ada)))
        assert response.context_data["scope_only"] is True
        assert "formset" not in response.context_data
        assert BUILT == []

    def test_with_the_scope_the_formset_carries_it_to_the_post(self, ada: Any, note: Note) -> None:
        response = rendered(self.view()(signed_in(FACTORY.get(f"/?shelf={note.pk}"), ada)))
        assert response.context_data["scope_inputs"] == [("shelf", note.pk)]
        assert f'name="shelf" value="{note.pk}"' in response.content.decode()
        assert [note.pk] == BUILT

    def test_a_post_runs_the_rows_under_the_scope(self, ada: Any, note: Note) -> None:
        TAKEN.clear()
        request = signed_in(FACTORY.post("/", self.rows(shelf=str(note.pk))), ada)
        response = self.view()(request)
        assert response.status_code == 302
        assert TAKEN == [[{"title": "One"}]]
        assert [note.pk] == BUILT

    def test_a_post_without_the_scope_is_answered_by_the_scope_form(self, ada: Any) -> None:
        TAKEN.clear()
        response = rendered(self.view()(signed_in(FACTORY.post("/", self.rows()), ada)))
        assert response.context_data["scope_only"] is True
        assert TAKEN == []

    def test_the_shipped_page_renders_the_scope_form_without_the_formset(self, ada: Any) -> None:
        body = rendered(self.view()(signed_in(FACTORY.get("/"), ada))).content.decode()
        assert 'name="shelf"' in body
        assert "form-TOTAL_FORMS" not in body

    def test_a_minimum_of_rows_does_not_refuse_the_page(self, ada: Any, note: Note) -> None:
        spec = dataclasses.replace(self.SPEC, many_min_length=1)
        view = SpecFormSetView.as_view(spec=spec, success_url="/done/")
        response = rendered(view(signed_in(FACTORY.get(f"/?shelf={note.pk}"), ada)))
        assert response.status_code == 200
        posted = signed_in(FACTORY.post("/", self.rows(shelf=str(note.pk))), ada)
        assert view(posted).status_code == 302

    def test_a_refused_post_asks_build_and_the_class_check_once(self, ada: Any, note: Note) -> None:
        ASKED.clear()
        data = self.rows(shelf=str(note.pk), **{"form-0-title": "too long"})
        spec = dataclasses.replace(self.SPEC, validator=FormValidator(ShortForm))
        view = SpecFormSetView.as_view(spec=spec, success_url="/done/")
        response = rendered(view(signed_in(FACTORY.post("/", data), ada)))
        assert response.status_code == 400
        assert [note.pk] == BUILT
        assert ASKED == ["class"]

    def test_a_refused_post_meeting_a_minimum_asks_build_and_the_class_check_once(
        self, ada: Any, note: Note
    ) -> None:
        ASKED.clear()
        spec = dataclasses.replace(self.SPEC, validator=FormValidator(ShortForm), many_min_length=1)
        view = SpecFormSetView.as_view(spec=spec, success_url="/done/")
        data = self.rows(shelf=str(note.pk), **{"form-0-title": "too long"})
        response = rendered(view(signed_in(FACTORY.post("/", data), ada)))
        assert response.status_code == 400
        assert [note.pk] == BUILT
        assert ASKED == ["class"]

    def test_a_scope_with_no_row_is_a_404_under_a_minimum_of_rows(self, ada: Any) -> None:
        spec = dataclasses.replace(self.SPEC, many_min_length=1)
        view = SpecFormSetView.as_view(spec=spec, success_url="/done/")
        with pytest.raises(Http404):
            view(signed_in(FACTORY.post("/", self.rows(shelf="999")), ada))

    def test_a_list_the_server_binds_is_left_out_of_the_check(self, ada: Any, note: Note) -> None:
        TAKEN.clear()
        view = self.view(server_arguments=ServerArguments(values={"items": [{"title": "Ours"}]}))
        response = view(signed_in(FACTORY.get(f"/?shelf={note.pk}"), ada))
        assert response.status_code == 200
        BUILT.clear()
        posted = signed_in(FACTORY.post("/", self.rows(shelf=str(note.pk))), ada)
        assert view(posted).status_code == 302
        assert TAKEN == [[{"title": "Ours"}]]
        assert [note.pk] == BUILT

    def test_a_shelf_the_check_refuses_is_a_403(self, ada: Any) -> None:
        locked = Note.objects.create(owner=ada, title="Locked")
        request = signed_in(FACTORY.post("/", self.rows(shelf=str(locked.pk))), ada)
        with pytest.raises(PermissionDenied):
            self.view()(request)


class TestTheScopeIsReadByItsFields:
    SPEC = ServiceSpec(
        service=archive,
        permissions=OPEN,
        instance_selector_spec=ONE_NOTE,
        context_arguments=ContextArguments(
            parameters=Parameters.of(
                Parameter("n", "integer", required=True), Parameter("flag", "boolean")
            ),
            build=lambda: {},
        ),
    )

    def test_a_ticked_box_and_an_unticked_one_both_read(self) -> None:
        assert scope_read(self.SPEC, QueryDict("n=1&flag=on")) == {"n": 1, "flag": True}
        assert scope_read(self.SPEC, QueryDict("n=1")) == {"n": 1, "flag": False}

    def test_a_required_box_left_unticked_reads_false_beside_another_key(self) -> None:
        required = self.scoped(
            Parameter("n", "integer", required=True), Parameter("flag", "boolean", required=True)
        )
        assert scope_read(required, QueryDict("n=1")) == {"n": 1, "flag": False}
        assert scope_read(required, QueryDict("n=1&flag=on")) == {"n": 1, "flag": True}

    def test_a_request_carrying_none_of_the_scope_reads_as_empty(self) -> None:
        only_a_box = self.scoped(Parameter("flag", "boolean"))
        assert scope_read(only_a_box, QueryDict("")) == {}
        assert scope_read(only_a_box, QueryDict("flag=on")) == {"flag": True}

    @staticmethod
    def scoped(*parameters: Parameter) -> ServiceSpec:
        return ServiceSpec(
            service=archive,
            permissions=OPEN,
            instance_selector_spec=ONE_NOTE,
            context_arguments=ContextArguments(
                parameters=Parameters.of(*parameters), build=lambda: {}
            ),
        )

    def test_an_optional_field_left_blank_is_no_scope(self) -> None:
        optional = ServiceSpec(
            service=archive,
            permissions=OPEN,
            instance_selector_spec=ONE_NOTE,
            context_arguments=ContextArguments(
                parameters=Parameters.of(
                    Parameter("n", "integer", required=True), Parameter("note", "string")
                ),
                build=lambda: {},
            ),
        )
        assert scope_read(optional, QueryDict("n=3&note=")) == {"n": 3}

    def test_a_value_that_does_not_read_is_no_scope(self) -> None:
        assert scope_read(self.SPEC, QueryDict("n=abc&flag=on")) == {}
        assert scope_read(self.SPEC, QueryDict("flag=on")) == {}

    def test_an_optional_argument_is_never_demanded(self) -> None:
        optional = ServiceSpec(
            service=archive,
            permissions=OPEN,
            instance_selector_spec=ONE_NOTE,
            context_arguments=ContextArguments(
                parameters=Parameters.of(Parameter("n", "integer")), build=lambda: {}
            ),
        )
        assert scope_missing(optional, {}) is False
        assert scope_missing(self.SPEC, {}) is True


class TestTheScopeTravelsWithThePage:
    def test_the_scope_page_keeps_every_other_key(self, ada: Any, note: Note) -> None:
        response = rendered(confirm()(signed_in(FACTORY.get("/?next=/done/"), ada), pk=note.pk))
        assert ("next", "/done/") in response.context_data["kept"]
        assert '<input type="hidden" name="next" value="/done/">' in response.content.decode()

    def test_the_confirmation_reposts_the_scope_as_hidden_fields(
        self, ada: Any, note: Note
    ) -> None:
        response = rendered(
            confirm()(signed_in(FACTORY.get(f"/?shelf={note.pk}"), ada), pk=note.pk)
        )
        assert f'<input type="hidden" name="shelf" value="{note.pk}">' in response.content.decode()

    def test_a_filter_form_keeps_the_scope(self, ada: Any, note: Note) -> None:
        spec = listing(
            context_arguments=SHELF, filter_set=TitleFilters, selector=lambda: Note.objects.all()
        )
        response = shown(spec, f"shelf={note.pk}", user=ada)
        assert f'<input type="hidden" name="shelf" value="{note.pk}">' in response.content.decode()

    def test_a_post_that_does_not_commit_reads_its_scope_from_the_body(
        self, ada: Any, note: Note
    ) -> None:
        view = SpecFormView.as_view(
            spec=FORM, success_url="/done/", route_kwargs=("pk",), commit_button="go"
        )
        data = {"shelf": str(note.pk), "title": "Fresh"}
        response = rendered(view(signed_in(FACTORY.post("/", data), ada), pk=note.pk))
        assert "scope_only" not in response.context_data
        assert Note.objects.get().title == "Buy milk"

    def test_a_refused_post_reposts_the_scope_it_carried(self, ada: Any, note: Note) -> None:
        data = {"shelf": str(note.pk), "title": ""}
        response = rendered(form_page()(signed_in(FACTORY.post("/", data), ada), pk=note.pk))
        assert response.status_code == 400
        assert response.context_data["scope_inputs"] == [("shelf", note.pk)]


class TestRefusals:
    def test_a_build_refusing_answers_forbidden(self, ada: Any) -> None:
        shelf = Note.objects.create(owner=ada, title="Forbidden")
        with pytest.raises(PermissionDenied):
            confirm()(signed_in(FACTORY.get(f"/?shelf={shelf.pk}"), ada), pk=shelf.pk)

    def test_an_actions_page_serves_a_scoped_sibling(self, ada: Any, note: Note) -> None:
        plain = ServiceSpec(service=archive, permissions=OPEN, instance_selector_spec=ONE_NOTE)
        view = SpecConfirmView.as_view(
            actions={"plain": plain, "scoped": CONFIRM}, success_url="/done/", route_kwargs=("pk",)
        )
        response = rendered(view(signed_in(FACTORY.get(f"/?shelf={note.pk}"), ada), pk=note.pk))
        assert response.status_code == 200


class TestAnArrayScope:
    SPEC = TestTheScopeIsReadByItsFields.scoped(
        Parameter("tags", "array", items="integer", required=True)
    )

    def test_repeated_and_comma_separated_values_both_read(self) -> None:
        assert scope_read(self.SPEC, QueryDict("tags=1&tags=2")) == {"tags": [1, 2]}
        assert scope_read(self.SPEC, QueryDict("tags=1, 2")) == {"tags": [1, 2]}
        assert scope_read(self.SPEC, QueryDict("tags=1,x")) == {}
        assert scope_read(self.SPEC, QueryDict("tags=")) == {}

    def test_the_scope_field_shows_its_items_and_the_page_reposts_each(
        self, ada: Any, note: Note
    ) -> None:
        form = scope_form(self.SPEC, {"tags": [1, 2]})
        assert 'value="1,2"' in str(form["tags"])
        assert scope_hidden({"tags": [1, 2], "n": 3}) == [("tags", 1), ("tags", 2), ("n", 3)]


class TestTheScopePageStandsInForThePage:
    def test_an_htmx_request_is_answered_with_the_fragment(self, ada: Any, note: Note) -> None:
        request = signed_in(FACTORY.get("/", HTTP_HX_REQUEST="true"), ada)
        body = rendered(form_page()(request, pk=note.pk)).content.decode()
        assert "<html" not in body
        assert '<form method="get">' in body

    def test_a_post_without_the_scope_is_answered_by_a_post_form_carrying_its_fields(
        self, ada: Any, note: Note
    ) -> None:
        view = SpecFormView.as_view(
            spec=FORM, success_url="/done/", route_kwargs=("pk",), commit_button="go"
        )
        response = rendered(view(signed_in(FACTORY.post("/", {"title": "Fresh"}), ada), pk=note.pk))
        assert response.context_data["scope_method"] == "post"
        assert ("title", "Fresh") in response.context_data["kept"]
        assert '<form method="post">' in response.content.decode()

    def test_a_post_scope_form_carries_the_csrf_token_once_and_no_scope_field_twice(
        self, ada: Any, note: Note
    ) -> None:
        two = ContextArguments(
            parameters=Parameters.of(
                Parameter("shelf", "integer", required=True),
                Parameter("tag", "string", required=True),
            ),
            build=shelf_view,
        )
        spec = FORM.derive(context_arguments=two)
        view = SpecFormView.as_view(
            spec=spec, success_url="/done/", route_kwargs=("pk",), commit_button="go"
        )
        wire = {"shelf": str(note.pk), "title": "Fresh", "csrfmiddlewaretoken": "stale"}
        response = rendered(view(signed_in(FACTORY.post("/", wire), ada), pk=note.pk))
        body = response.content.decode()
        assert response.context_data["kept"] == [("title", "Fresh")]
        assert body.count('name="csrfmiddlewaretoken"') == 1
        assert 'value="stale"' not in body
        assert body.count('name="shelf"') == 1

    def test_the_selector_answers_an_htmx_request_with_the_scope_form(self, ada: Any) -> None:
        spec = listing(context_arguments=SHELF, selector=lambda: Note.objects.all())
        view = SpecSelectorView.as_view(spec=spec)
        body = rendered(view(signed_in(FACTORY.get("/", HTTP_HX_REQUEST="true"), ada))).content
        assert b"<html" not in body
        assert b'name="shelf"' in body

    def test_the_page_chosen_template_draws_it(self, ada: Any, note: Note) -> None:
        view = SpecFormView.as_view(
            spec=FORM, success_url="/done/", route_kwargs=("pk",), template_name="chosen.html"
        )
        response = view(signed_in(FACTORY.get("/"), ada), pk=note.pk)
        assert response.template_name == ["chosen.html"]


def test_a_scope_named_like_a_server_owned_name_is_refused(ada: Any, note: Note) -> None:
    view = SpecConfirmView.as_view(
        spec=CONFIRM,
        success_url="/done/",
        route_kwargs=("pk",),
        server_arguments=ServerArguments(values={"shelf": 1}),
    )
    request = signed_in(FACTORY.get(f"/?shelf={note.pk}"), ada)
    with pytest.raises(ImproperlyConfigured, match=r"context arguments \['shelf'\]"):
        view(request, pk=note.pk)
    assert BUILT == []


class TestAScopeTheRouteCaptures:
    def routed(self, page: Any) -> Any:
        return page.as_view(spec=FORM, success_url="/done/", route_kwargs=("pk", "shelf"))

    def test_the_page_does_not_ask_for_what_the_route_gives(self, ada: Any, note: Note) -> None:
        request = signed_in(FACTORY.get("/"), ada)
        response = rendered(self.routed(SpecFormView)(request, pk=note.pk, shelf=str(note.pk)))
        assert "scope_only" not in response.context_data
        assert list(response.context_data["form"].fields) == ["title"]
        assert [note.pk] == BUILT

    def test_a_post_repeating_the_route_agrees_with_it(self, ada: Any, note: Note) -> None:
        data = {"shelf": str(note.pk), "title": "Fresh"}
        request = signed_in(FACTORY.post("/", data), ada)
        response = self.routed(SpecFormView)(request, pk=note.pk, shelf=str(note.pk))
        assert response.status_code == 302
        assert Note.objects.get().title == "Fresh"
        assert [note.pk] == BUILT

    @pytest.mark.parametrize("method", ["get", "post"])
    def test_a_scope_differing_from_the_route_is_a_bad_request(
        self, ada: Any, note: Note, method: str
    ) -> None:
        other = Note.objects.create(owner=ada, title="Other")
        wire = {"shelf": str(other.pk), "title": "Fresh"}
        request = signed_in(getattr(FACTORY, method)("/", wire), ada)
        with pytest.raises(BadRequest):
            self.routed(SpecFormView)(request, pk=note.pk, shelf=str(note.pk))
        assert Note.objects.get(pk=note.pk).title == "Buy milk"
        assert BUILT == []
