from __future__ import annotations

from typing import Any

import pytest
from asgiref.sync import sync_to_async
from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured, PermissionDenied
from django.http import HttpResponse
from django.test import AsyncClient, Client
from django.urls import path
from django_service_specs import (
    ActingFor,
    FieldMarking,
    FormValidator,
    NotPermitted,
    Output,
    OutputField,
    PresentationContext,
    PrincipalUnavailable,
    SelectorKind,
    SelectorSpec,
    ServiceSpec,
    Unrestricted,
)

from django_spec_html.views.spec_confirm_view import SpecConfirmView
from django_spec_html.views.spec_form_set_view import SpecFormSetView
from django_spec_html.views.spec_form_view import SpecFormView
from django_spec_html.views.spec_selector_view import SpecSelectorView
from tests.dispatch.utils import PK, OwnerOnly, Titles, make_user, note_by_pk, notes_of
from tests.dispatch_app.models import Note
from tests.http.utils import FACTORY, POLICY, HeaderNames, signed_in
from tests.views.test_context_arguments import CONFIRM, FORM, SHELF

pytestmark = pytest.mark.django_db(transaction=True)

AS_ADA = {"X-As": "ada"}


class TitleForm(forms.Form):
    title = forms.CharField()


class ByForm(TitleForm):
    def __init__(self, *args: Any, by: str, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.by = by


def add(*, user: Any, data: Any, impersonator: Any) -> Note:
    by = "" if impersonator is None else f" by {impersonator.username}"
    return Note.objects.create(owner=user, title=data["title"] + by)


def archive(*, instance: Note) -> None:
    Note.objects.filter(pk=instance.pk).update(archived=True)


ONE_NOTE = SelectorSpec(kind=SelectorKind.RETRIEVE, selector=note_by_pk, reads=PK)
OPEN = (Unrestricted(),)
ADD = ServiceSpec(
    service=add,
    permissions=OPEN,
    validator=FormValidator(ByForm, form_kwargs=lambda user: {"by": user.username}),
)
ADD_MANY = ServiceSpec(
    service=lambda **_: None, permissions=OPEN, many=True, validator=FormValidator(TitleForm)
)
ARCHIVE = ServiceSpec(service=archive, permissions=[OwnerOnly()], instance_selector_spec=ONE_NOTE)
LIST = SelectorSpec(kind=SelectorKind.LIST, selector=notes_of, permissions=OPEN)


class FormPage(HeaderNames, SpecFormView):
    success_url = "/done/"


class FormSetPage(HeaderNames, SpecFormSetView):
    success_url = "/done/"


class ConfirmPage(HeaderNames, SpecConfirmView):
    success_url = "/done/"
    route_kwargs = ("pk",)


class EditPage(HeaderNames, SpecFormView):
    success_url = "/done/"
    route_kwargs = ("pk",)


class ListPage(HeaderNames, SpecSelectorView):
    display_rows = False


urlpatterns = [
    path("add/", FormPage.as_view(spec=ADD)),
    path("add-many/", FormSetPage.as_view(spec=ADD_MANY)),
    path("<int:pk>/archive/", ConfirmPage.as_view(spec=ARCHIVE)),
    path("notes/", ListPage.as_view(spec=LIST)),
    path("done/", lambda request: HttpResponse(request.user.username)),
]


@pytest.fixture(autouse=True)
def configured(settings: Any) -> None:
    settings.ROOT_URLCONF = __name__
    settings.SERVICE_SPECS_IMPERSONATION_POLICY = POLICY
    HeaderNames.asked.clear()


@pytest.fixture
def staff() -> Any:
    return get_user_model().objects.create_user(username="staff", is_staff=True)


@pytest.fixture
def note(staff: Any) -> Note:
    Note.objects.create(owner=staff, title="Staff's")
    return Note.objects.create(owner=make_user("ada"), title="Ada's")


def as_ada(user: Any, method: str = "get", data: Any = None) -> Any:
    return signed_in(getattr(FACTORY, method)("/", data=data, headers=AS_ADA), user)


class TestServedAsTheSubject:
    """Each page through Django's own handler and middleware, under WSGI and under ASGI."""

    def test_sync(self, staff: Any, note: Note) -> None:
        client = Client(headers=AS_ADA)
        client.force_login(staff)
        listed = client.get("/notes/")
        assert [row.title for row in listed.context["rows"]] == ["Ada's"]
        assert client.get("/add/").context["form"].by == "ada"
        assert client.get(f"/{note.pk}/archive/").status_code == 200
        assert client.post("/add/", {"title": "New"}).status_code == 302
        assert client.post(f"/{note.pk}/archive/").status_code == 302
        assert Note.objects.get(title="New by staff").owner == note.owner
        assert Note.objects.get(pk=note.pk).archived
        assert set(HeaderNames.asked) == {"staff"}
        assert client.get("/done/").content == b"staff"

    async def test_async(self, staff: Any, note: Note) -> None:
        client = AsyncClient()
        await sync_to_async(client.force_login)(staff)
        listed = await client.get("/notes/", headers=AS_ADA)
        assert [row.title for row in listed.context["rows"]] == ["Ada's"]
        assert (await client.get("/add/", headers=AS_ADA)).context["form"].by == "ada"
        assert (await client.get(f"/{note.pk}/archive/", headers=AS_ADA)).status_code == 200
        assert (await client.post("/add/", {"title": "New"}, headers=AS_ADA)).status_code == 302
        assert (await client.post(f"/{note.pk}/archive/", headers=AS_ADA)).status_code == 302
        assert (await Note.objects.aget(title="New by staff")).owner_id == note.owner_id


class TestTheTemplate:
    @pytest.mark.parametrize("url", ["/notes/", "/add/", "/add-many/", "/{pk}/archive/"])
    def test_it_names_the_actor_of_an_impersonated_page_alone(
        self, staff: Any, note: Note, url: str
    ) -> None:
        client = Client()
        client.force_login(staff)
        page = url.format(pk=note.pk)
        shown = client.get(page, headers=AS_ADA).context
        assert (shown["impersonator"], shown["user"]) == (staff, note.owner)
        client.force_login(note.owner)
        assert "impersonator" not in client.get(page).context

    def test_a_refused_post_names_the_actor_too(self, staff: Any, note: Note) -> None:
        response = FormPage.as_view(spec=ADD)(as_ada(staff, "post", {"title": ""}))
        assert response.status_code == 400
        assert response.context_data["impersonator"] == staff


class TestAnImpersonationRefused:
    @pytest.mark.parametrize("method", ["get", "post"])
    def test_a_spec_opting_out_never_shows_its_form(
        self, staff: Any, note: Note, method: str
    ) -> None:
        view = FormPage.as_view(spec=ADD.derive(allow_impersonation=False))
        assert view(signed_in(FACTORY.get("/"), staff)).status_code == 200
        with pytest.raises(PermissionDenied):
            view(as_ada(staff, method, {"title": "x"}))

    def test_a_spec_opting_out_never_asks_for_its_scope(self, staff: Any, note: Note) -> None:
        # The scope page renders ahead of every check, so the impersonation is asked first.
        spec = ARCHIVE.derive(context_arguments=SHELF)
        page = ConfirmPage.as_view(spec=spec)
        shown = page(as_ada(staff), pk=note.pk).context_data
        assert (shown["scope_only"], shown["impersonator"]) == (True, staff)
        closed = ConfirmPage.as_view(spec=spec.derive(allow_impersonation=False))
        assert closed(signed_in(FACTORY.get("/"), staff), pk=note.pk).status_code == 200
        with pytest.raises(PermissionDenied):
            closed(as_ada(staff), pk=note.pk)

    @pytest.mark.parametrize("policy", [POLICY, None])
    @pytest.mark.parametrize(("page", "spec"), [(ConfirmPage, CONFIRM), (EditPage, FORM)])
    def test_a_scoped_post_is_refused_ahead_of_a_bad_route(
        self, staff: Any, note: Note, settings: Any, page: Any, spec: Any, policy: str | None
    ) -> None:
        settings.SERVICE_SPECS_IMPERSONATION_POLICY = policy
        view = page.as_view(spec=spec.derive(allow_impersonation=False), route_refusal_404=False)
        with pytest.raises(PermissionDenied):
            view(as_ada(staff, "post", {"shelf": note.pk, "title": "x"}), pk="abc")

    def test_the_scope_page_shows_where_the_specs_check_reads_its_scope(
        self, staff: Any, note: Note
    ) -> None:
        shown = EditPage.as_view(spec=FORM)(as_ada(staff), pk=note.pk).context_data
        assert (shown["scope_only"], shown["impersonator"]) == (True, staff)

    @pytest.mark.parametrize("chain", [False, True])
    def test_a_deactivated_answer_is_refused_ahead_of_the_scope_page(
        self, staff: Any, note: Note, chain: bool
    ) -> None:
        gone = get_user_model().objects.create_user(username="gone", is_active=False)
        whom = ActingFor((staff, gone)) if chain else gone
        view = SpecConfirmView.as_view(
            spec=CONFIRM, success_url="/", route_kwargs=("pk",), get_principal=lambda request: whom
        )
        with pytest.raises(PermissionDenied):
            view(signed_in(FACTORY.get("/"), staff), pk=note.pk)

    def test_an_actions_page_disables_each_action_that_refuses_it(
        self, staff: Any, note: Note
    ) -> None:
        closed = ARCHIVE.derive(allow_impersonation=False)
        actions = {"a": ARCHIVE, "b": closed, "c": closed.derive(context_arguments=SHELF)}
        view = ConfirmPage.as_view(actions=actions)
        shown = view(as_ada(staff), pk=note.pk).context_data
        assert shown["refused_actions"] == {"b", "c"}
        own = view(signed_in(FACTORY.get("/"), note.owner), pk=note.pk).context_data
        assert "refused_actions" not in own

    def test_the_policy_refuses_a_page(self, note: Note) -> None:
        with pytest.raises(PermissionDenied):
            FormPage.as_view(spec=ADD)(as_ada(make_user("eve")))

    @pytest.mark.parametrize("refusal", [PrincipalUnavailable, NotPermitted])
    def test_a_hook_that_refuses_is_the_hosts_403(self, staff: Any, refusal: Any) -> None:
        def nobody(request: Any) -> Any:
            raise refusal

        view = SpecFormView.as_view(spec=ADD, success_url="/", get_principal=nobody)
        with pytest.raises(PermissionDenied):
            view(signed_in(FACTORY.get("/"), staff))

    @pytest.mark.parametrize("gone", ["staff", "ada"])
    def test_either_person_deactivated_is_the_hosts_403(
        self, staff: Any, note: Note, gone: str
    ) -> None:
        get_user_model().objects.filter(username=gone).update(is_active=False)
        with pytest.raises(PermissionDenied):
            FormPage.as_view(spec=ADD)(as_ada(get_user_model().objects.get(username="staff")))

    def test_an_async_hook_is_refused_when_the_page_is_built(self) -> None:
        async def later(request: Any) -> Any: ...

        with pytest.raises(ImproperlyConfigured, match="get_principal is async"):
            SpecFormView.as_view(spec=ADD, success_url="/", get_principal=later)


class SeesPrincipal(Titles):
    """Records the principal of each context it presents under."""

    def output(self) -> Output:
        return Output((OutputField("title", "string", marking=FieldMarking.label()),))

    def presented(self, value: Any, context: PresentationContext | None = None) -> Any:
        assert context is not None
        self.seen.append((context.principal, context.ambient["impersonator"]))
        return super().present(value)


def test_the_targets_display_is_presented_for_the_subject(staff: Any, note: Note) -> None:
    presenter = SeesPrincipal()
    view = ConfirmPage.as_view(spec=ARCHIVE.derive(presenter=presenter), display_target=True)
    view(as_ada(staff), pk=note.pk)
    assert presenter.seen[0] == (note.owner, staff)


def test_the_page_chosen_by_who_is_asking_is_chosen_for_the_subject(staff: Any, note: Note) -> None:
    other = ADD.derive()

    class Chosen(FormPage):
        def served_spec(self) -> ServiceSpec:
            return other if self.request.user.username == "ada" else ADD

    view = Chosen.as_view(spec=ADD, specs=(ADD, other))
    assert view(as_ada(staff)).context_data["spec"] is other
