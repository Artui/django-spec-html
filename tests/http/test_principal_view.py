from __future__ import annotations

from typing import Any

import pytest
from asgiref.sync import sync_to_async
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import UserPassesTestMixin
from django.core.exceptions import ImproperlyConfigured, PermissionDenied
from django.utils.functional import SimpleLazyObject
from django_service_specs import UNSET, ActingFor, Impersonating, NotPermitted, PrincipalUnavailable

from django_spec_html.http.adispatch_request import adispatch_request
from django_spec_html.http.async_spec_view import AsyncSpecView
from django_spec_html.http.dispatch_request import dispatch_request
from django_spec_html.http.request_principal import request_principal
from django_spec_html.http.spec_view import SpecView
from tests.dispatch.utils import make_user
from tests.dispatch_app.models import Note
from tests.http.utils import (
    ASYNC_FACTORY,
    FACTORY,
    POLICY,
    POLICY_ASKED,
    HeaderNames,
    body,
    notes_spec,
    signed_in,
    titled_spec,
)

pytestmark = pytest.mark.django_db(transaction=True)

UNAVAILABLE = {"detail": "The acting principal is unavailable."}


@pytest.fixture(autouse=True)
def policy(settings: Any) -> None:
    settings.SERVICE_SPECS_IMPERSONATION_POLICY = POLICY
    HeaderNames.asked.clear()


@pytest.fixture
def staff() -> Any:
    user = get_user_model().objects.create_user(username="staff", is_staff=True)
    Note.objects.create(owner=user, title="Staff's")
    return user


@pytest.fixture
def ada() -> Any:
    user = make_user("ada")
    Note.objects.create(owner=user, title="Ada's")
    return user


class Named(HeaderNames, SpecView): ...


class ANamed(HeaderNames, AsyncSpecView): ...


def lazily(request: Any, user: Any) -> Any:
    """``request`` as AuthenticationMiddleware leaves it, for its sync and async readers."""

    async def auser() -> Any:
        return user

    request.user = SimpleLazyObject(lambda: get_user_model().objects.get(pk=user.pk))
    request.auser = auser
    return request


class TestSpecView:
    def test_an_impersonated_call_answers_as_the_subject(self, staff: Any, ada: Any) -> None:
        request = lazily(FACTORY.get("/", headers={"X-As": "ada"}), staff)
        response = Named.as_view(spec=notes_spec())(request)
        assert (response.status_code, body(response)) == (200, [{"title": "Ada's"}])
        assert request.user == ada
        assert HeaderNames.asked == ["staff"]

    def test_a_hook_answering_the_requests_user_changes_nothing(self, staff: Any) -> None:
        request = lazily(FACTORY.get("/"), staff)
        users = (request.user, request.auser)
        response = Named.as_view(spec=notes_spec())(request)
        assert body(response) == [{"title": "Staff's"}]
        assert (request.user is users[0], request.auser is users[1]) == (True, True)

    @pytest.mark.parametrize(("method", "status"), [("options", 200), ("put", 405)])
    def test_a_method_the_view_does_not_serve_never_asks_the_hook(
        self, staff: Any, method: str, status: int
    ) -> None:
        request = lazily(getattr(FACTORY, method)("/", headers={"X-As": "ada"}), staff)
        assert Named.as_view(spec=notes_spec())(request).status_code == status
        assert HeaderNames.asked == []

    def test_a_view_with_no_hook_leaves_the_request_alone(self, staff: Any) -> None:
        # OPTIONS asks for no principal, so the lazy user is not even read.
        read: list[Any] = []
        request = FACTORY.options("/")
        request.user = lazy = SimpleLazyObject(lambda: read.append(1) or staff)
        SpecView.as_view(spec=notes_spec())(request)
        assert request.user is lazy
        assert read == []

    def test_the_view_code_ahead_of_the_call_reads_the_subject(self, staff: Any, ada: Any) -> None:
        seen: list[str] = []

        class Gated(HeaderNames, UserPassesTestMixin, SpecView):
            def test_func(self) -> bool:
                seen.append(self.request.user.username)
                return True

            def get_pool_seeds(self, request: Any) -> Any:
                seen.append(request.user.username)
                return self.pool_seeds

        Gated.as_view(spec=notes_spec())(lazily(FACTORY.get("/", headers={"X-As": "ada"}), staff))
        assert seen == ["ada", "ada"]
        assert HeaderNames.asked == ["staff"]

    def test_the_hook_reads_a_user_the_views_own_dispatch_set(self, staff: Any, ada: Any) -> None:
        class Tokened(HeaderNames, SpecView):
            def dispatch(self, request: Any, *args: Any, **kwargs: Any) -> Any:
                request.user = staff
                return super().dispatch(request, *args, **kwargs)

        request = signed_in(FACTORY.get("/", headers={"X-As": "ada"}))
        assert body(Tokened.as_view(spec=notes_spec())(request)) == [{"title": "Ada's"}]
        assert HeaderNames.asked == ["staff"]

    def test_a_hook_reading_a_user_kept_before_it_was_asked_is_named(self, staff: Any) -> None:
        class Kept(SpecView):
            def setup(self, request: Any, *args: Any, **kwargs: Any) -> None:
                super().setup(request, *args, **kwargs)
                self.agent = request.user

            def get_principal(self, request: Any) -> Any:
                return self.agent

        with pytest.raises(ImproperlyConfigured, match=r"Kept.get_principal\(\) reads a user kept"):
            Kept.as_view(spec=notes_spec())(lazily(FACTORY.get("/"), staff))

    def test_a_user_kept_before_the_hook_was_asked_is_the_subject_after_it(
        self, staff: Any, ada: Any
    ) -> None:
        view = Named(spec=notes_spec())
        request = lazily(FACTORY.get("/", headers={"X-As": "ada"}), staff)
        view.setup(request)
        kept = request.user
        view.handed_principal(request)
        assert kept == ada

    def test_a_view_with_no_hook_hands_nothing(self, staff: Any) -> None:
        view = SpecView(spec=notes_spec())
        request = lazily(FACTORY.get("/"), staff)
        view.setup(request)
        assert view.handed_principal(request) is UNSET

    def test_what_the_view_was_handed_runs_a_second_call(self, staff: Any, ada: Any) -> None:
        closed = notes_spec(allow_impersonation=False)

        class Twice(HeaderNames, SpecView):
            def answer(self, request: Any, *args: Any, **kwargs: Any) -> Any:
                super().answer(request, *args, **kwargs)
                whom = request_principal(request, self.handed_principal(request))
                return dispatch_request(closed, request, principal=whom)

            get = answer

        view = Twice.as_view(spec=notes_spec())
        assert view(lazily(FACTORY.get("/"), staff)).status_code == 200
        request = lazily(FACTORY.get("/", headers={"X-As": "ada"}), staff)
        assert view(request).status_code == 403

    @pytest.mark.parametrize("policy", [None, "tests.http.utils.nobody_may"])
    def test_a_refused_impersonation_never_seats_the_subject(
        self, staff: Any, ada: Any, settings: Any, policy: str | None
    ) -> None:
        settings.SERVICE_SPECS_IMPERSONATION_POLICY = policy
        seen: list[Any] = []

        class Early(HeaderNames, SpecView):
            def dispatch(self, request: Any, *args: Any, **kwargs: Any) -> Any:
                seen.append(request.user.username)
                return super().dispatch(request, *args, **kwargs)

        class Hooked(HeaderNames, SpecView):
            def served_spec(self) -> Any:
                seen.append(self.request.user.username)
                return self.spec

        request = lazily(FACTORY.get("/", headers={"X-As": "ada"}), staff)
        with pytest.raises(PermissionDenied):
            Early.as_view(spec=notes_spec())(request)
        assert request.user == staff
        assert Hooked.as_view(spec=notes_spec())(request).status_code == 403
        assert (seen, request.user) == ([], staff)

    def test_a_request_with_no_async_reader_is_not_given_one(self, staff: Any) -> None:
        seen: list[bool] = []

        class Asks(HeaderNames, SpecView):
            def dispatch(self, request: Any, *args: Any, **kwargs: Any) -> Any:
                seen.append("auser" in vars(request))
                return super().dispatch(request, *args, **kwargs)

        Asks.as_view(spec=notes_spec())(signed_in(FACTORY.get("/"), staff))
        assert seen == [False]

    def test_a_request_no_middleware_gave_a_user_may_be_answered_for(self, ada: Any) -> None:
        view = SpecView.as_view(spec=notes_spec(), get_principal=lambda request: ada)
        request = FACTORY.get("/")
        assert body(view(request)) == [{"title": "Ada's"}]
        assert not hasattr(request, "user")

    def test_a_chain_leaves_the_requests_user(self, staff: Any, ada: Any) -> None:
        spec = titled_spec({"id": 1})
        chain = ActingFor((staff, ada))
        view = SpecView.as_view(spec=spec, get_principal=lambda request: chain)
        request = lazily(FACTORY.post("/", {"title": "x"}), staff)
        assert view(request).status_code == 200
        assert spec.service.calls[0]["user"] is chain
        assert request.user == staff

    def test_a_spec_opting_out_is_refused(self, staff: Any, ada: Any) -> None:
        view = Named.as_view(spec=notes_spec(allow_impersonation=False))
        assert view(lazily(FACTORY.get("/"), staff)).status_code == 200
        request = lazily(FACTORY.get("/", headers={"X-As": "ada"}), staff)
        assert view(request).status_code == 403

    @pytest.mark.parametrize("gone", ["staff", "ada"])
    def test_either_person_deactivated_is_refused(self, staff: Any, ada: Any, gone: str) -> None:
        get_user_model().objects.filter(username=gone).update(is_active=False)
        request = lazily(FACTORY.get("/", headers={"X-As": "ada"}), staff)
        response = Named.as_view(spec=notes_spec())(request)
        assert (response.status_code, body(response)) == (403, UNAVAILABLE)

    @pytest.mark.parametrize("refusal", [PrincipalUnavailable, NotPermitted])
    def test_a_hook_that_refuses_is_a_403_in_json(self, staff: Any, refusal: Any) -> None:
        def nobody(request: Any) -> Any:
            raise refusal

        view = SpecView.as_view(spec=notes_spec(), get_principal=nobody)
        response = view(lazily(FACTORY.get("/"), staff))
        assert (response.status_code, set(body(response))) == (403, {"detail"})

    @pytest.mark.parametrize("refusal", [PrincipalUnavailable, NotPermitted])
    def test_a_hook_that_refuses_is_a_403_to_a_mixin_ahead_of_the_view(
        self, staff: Any, refusal: Any
    ) -> None:
        class Gated(UserPassesTestMixin, SpecView):
            def get_principal(self, request: Any) -> Any:
                raise refusal

            def test_func(self) -> bool:
                return self.request.user.is_staff

        with pytest.raises(PermissionDenied):
            Gated.as_view(spec=notes_spec())(lazily(FACTORY.get("/"), staff))

    def test_a_hook_answering_none_is_the_hosts_mistake(self, staff: Any) -> None:
        view = SpecView.as_view(spec=notes_spec(), get_principal=lambda request: None)
        with pytest.raises(ImproperlyConfigured, match="None, which names nobody"):
            view(lazily(FACTORY.get("/"), staff))

    @pytest.mark.parametrize("view_class", [SpecView, AsyncSpecView])
    def test_an_async_hook_is_refused_when_the_view_is_built(self, view_class: Any) -> None:
        async def later(request: Any) -> Any: ...

        with pytest.raises(ImproperlyConfigured, match="get_principal is async"):
            view_class.as_view(spec=notes_spec(), get_principal=later)


class TestAsyncSpecView:
    async def test_an_impersonated_call_answers_as_the_subject(self, staff: Any, ada: Any) -> None:
        request = lazily(ASYNC_FACTORY.get("/", headers={"X-As": "ada"}), staff)
        response = await ANamed.as_view(spec=notes_spec())(request)
        assert (response.status_code, body(response)) == (200, [{"title": "Ada's"}])
        assert (request.user, await request.auser()) == (ada, ada)
        assert HeaderNames.asked == ["staff"]

    async def test_an_async_mixin_ahead_of_the_view_reads_the_subject(
        self, staff: Any, ada: Any
    ) -> None:
        seen: list[Any] = []

        class Gated(HeaderNames, AsyncSpecView):
            async def dispatch(self, request: Any, *args: Any, **kwargs: Any) -> Any:
                seen.append(await request.auser())
                return await super().dispatch(request, *args, **kwargs)

        view = Gated.as_view(spec=notes_spec())
        await view(lazily(ASYNC_FACTORY.get("/", headers={"X-As": "ada"}), staff))
        await view(lazily(ASYNC_FACTORY.get("/"), staff))
        assert seen == [ada, staff]
        assert HeaderNames.asked == ["staff", "staff"]

    async def test_a_hook_that_refuses_is_a_403_in_json(self, staff: Any) -> None:
        def nobody(request: Any) -> Any:
            raise PrincipalUnavailable

        view = AsyncSpecView.as_view(spec=notes_spec(), get_principal=nobody)
        response = await view(lazily(ASYNC_FACTORY.get("/"), staff))
        assert (response.status_code, body(response)) == (403, UNAVAILABLE)


class TestTheFunctions:
    def test_dispatch_request_runs_as_the_principal_handed(self, staff: Any, ada: Any) -> None:
        request = lazily(FACTORY.get("/"), staff)
        response = dispatch_request(
            notes_spec(), request, principal=Impersonating(request.user, ada)
        )
        assert body(response) == [{"title": "Ada's"}]
        assert request.user is ada

    async def test_adispatch_request_runs_as_the_principal_handed(
        self, staff: Any, ada: Any
    ) -> None:
        request = lazily(ASYNC_FACTORY.get("/"), staff)
        principal = Impersonating(staff, ada)
        response = await adispatch_request(notes_spec(), request, principal=principal)
        assert body(response) == [{"title": "Ada's"}]
        assert await request.auser() is ada

    def test_reading_the_same_principal_twice_seats_the_same_person(
        self, staff: Any, ada: Any, settings: Any
    ) -> None:
        settings.SERVICE_SPECS_IMPERSONATION_POLICY = "tests.http.utils.counted"
        POLICY_ASKED.clear()
        request = lazily(FACTORY.get("/"), staff)
        principal = Impersonating(request.user, ada)
        assert request_principal(request, principal) is principal
        assert request_principal(request, principal) is principal
        assert request.user is ada
        assert len(POLICY_ASKED) == 2

    def test_a_subject_who_is_already_the_requests_user_is_asked_about(
        self, staff: Any, ada: Any, settings: Any
    ) -> None:
        settings.SERVICE_SPECS_IMPERSONATION_POLICY = None
        with pytest.raises(NotPermitted):
            request_principal(signed_in(FACTORY.get("/"), ada), Impersonating(staff, ada))

    async def test_a_deactivated_principal_handed_is_refused_and_not_seated(
        self, staff: Any, ada: Any
    ) -> None:
        ada.is_active = False
        request = lazily(FACTORY.get("/"), staff)
        with pytest.raises(PrincipalUnavailable):
            await sync_to_async(request_principal)(request, Impersonating(staff, ada))
        assert await request.auser() is staff
