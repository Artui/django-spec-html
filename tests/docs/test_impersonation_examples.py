from __future__ import annotations

from typing import Any

import pytest
from django.contrib.auth import get_user_model
from django.test import Client

from docs.examples.impersonation import SESSION_KEY
from tests.dispatch_app.models import Note

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def configured(settings: Any) -> None:
    settings.ROOT_URLCONF = "docs.examples.impersonation"
    settings.SERVICE_SPECS_IMPERSONATION_POLICY = "docs.examples.impersonation.may_impersonate"


@pytest.fixture
def ada() -> Any:
    ada = get_user_model().objects.create_user(username="ada")
    Note.objects.create(owner=ada, title="Ada's")
    return ada


@pytest.fixture
def agent() -> Client:
    client = Client()
    client.force_login(get_user_model().objects.create_user(username="staff", is_staff=True))
    return client


def test_an_agent_reads_as_the_customer_until_they_stop(agent: Client, ada: Any) -> None:
    assert "Ada&#x27;s" not in agent.get("/notes/").content.decode()
    shown = agent.post(f"/impersonate/{ada.pk}/", follow=True).content.decode()
    assert "staff, you are logged in as ada." in shown
    assert "<li>Ada&#x27;s</li>" in shown
    assert [note["title"] for note in agent.get("/notes.json").json()] == ["Ada's"]
    stopped = agent.post("/impersonate/stop/", follow=True).content.decode()
    assert "logged in as" not in stopped
    assert "Ada&#x27;s" not in stopped


def test_logging_out_ends_it(agent: Client, ada: Any) -> None:
    agent.post(f"/impersonate/{ada.pk}/")
    agent.logout()
    assert SESSION_KEY not in agent.session


def test_the_policy_refuses_a_customer_and_a_colleague(agent: Client, ada: Any) -> None:
    colleague = get_user_model().objects.create_user(username="cy", is_staff=True)
    assert agent.post(f"/impersonate/{colleague.pk}/").status_code == 403
    customer = Client()
    customer.force_login(ada)
    assert customer.post(f"/impersonate/{colleague.pk}/").status_code == 403


def test_start_tells_nobody_which_ids_exist(ada: Any) -> None:
    answers = [Client().post(f"/impersonate/{pk}/") for pk in (ada.pk, ada.pk + 1)]
    assert [answer.status_code for answer in answers] == [403, 403]
    assert answers[0].content == answers[1].content


def test_the_policy_is_asked_again_on_the_next_request(agent: Client, ada: Any) -> None:
    agent.post(f"/impersonate/{ada.pk}/")
    get_user_model().objects.filter(username="staff").update(is_staff=False)
    assert agent.get("/notes/").status_code == 403


def test_no_policy_refuses_every_impersonation(agent: Client, ada: Any, settings: Any) -> None:
    agent.post(f"/impersonate/{ada.pk}/")
    del settings.SERVICE_SPECS_IMPERSONATION_POLICY
    assert agent.get("/notes/").status_code == 403


def test_a_customer_who_is_gone_or_deactivated_is_a_403(agent: Client, ada: Any) -> None:
    agent.post(f"/impersonate/{ada.pk}/")
    get_user_model().objects.filter(pk=ada.pk).update(is_active=False)
    assert agent.get("/notes/").status_code == 403
    ada.delete()
    assert agent.get("/notes/").status_code == 403
    gone = agent.get("/notes.json")
    assert (gone.status_code, gone.json()) == (
        403,
        {"detail": "The person you were logged in as is gone."},
    )


def test_the_email_form_is_the_customers_alone(agent: Client, ada: Any) -> None:
    assert agent.get("/email/").status_code == 200
    assert agent.post("/email/", {"email": "own@example.com"}).status_code == 302
    assert get_user_model().objects.get(username="staff").email == "own@example.com"
    agent.post(f"/impersonate/{ada.pk}/")
    assert agent.get("/email/").status_code == 403
    assert agent.post("/email/", {"email": "a@example.com"}).status_code == 403
