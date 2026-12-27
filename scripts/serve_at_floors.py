from __future__ import annotations

import re
import sys
import tomllib
from importlib.metadata import version
from pathlib import Path
from typing import Any

import django
from django.conf import settings
from django.core.management import call_command
from django.test import Client
from django.urls import path

# Filled once Django is set up; ``ROOT_URLCONF`` is this module.
urlpatterns: list[Any] = []


def _check_the_floors() -> None:
    """Exit unless every dependency is at its declared floor, where ``4.2`` means ``4.2.0``."""
    pyproject = Path(__file__).parents[1] / "pyproject.toml"
    above = []
    for entry in tomllib.loads(pyproject.read_text())["project"]["dependencies"]:
        found = re.match(r"([\w.-]+)(?:\[[^\]]*\])?>=([\d.]+)", entry)
        assert found, f"no floor to read in {entry!r}"
        name, floor = found.groups()
        installed = version(name)
        print(f"{name} {installed}, declared floor {floor}")
        if re.sub(r"(\.0)+$", "", installed) != re.sub(r"(\.0)+$", "", floor):
            above.append(name)
    if above:
        sys.exit(f"FAILED: not installed at the declared floor: {', '.join(above)}")


def _mount() -> None:
    # These reach models and forms, so they wait for ``django.setup()``.
    from django import forms  # noqa: PLC0415 - needs configured settings
    from django.contrib.auth.models import Group  # noqa: PLC0415 - needs the app registry
    from django_service_specs import (  # noqa: PLC0415 - needs configured settings
        FormValidator,
        ServiceSpec,
        Unrestricted,
    )

    from django_spec_html import SpecFormView  # noqa: PLC0415 - needs configured settings

    class GroupForm(forms.Form):
        name = forms.CharField(min_length=3)

    def create(*, data: dict[str, Any]) -> Group:
        return Group.objects.create(name=data["name"])

    spec = ServiceSpec(
        service=create, validator=FormValidator(GroupForm), permissions=[Unrestricted()]
    )
    urlpatterns.append(path("groups/add/", SpecFormView.as_view(spec=spec, success_url="/done/")))


def _serve() -> None:
    from django.contrib.auth.models import Group  # noqa: PLC0415 - needs the app registry

    call_command("migrate", verbosity=0)
    client = Client()

    page = client.get("/groups/add/")
    assert page.status_code == 200, (page.status_code, page.content)
    assert b'name="name"' in page.content, page.content
    assert b'name="csrfmiddlewaretoken"' in page.content, page.content
    print("SERVED the form:", page.status_code)

    posted = client.post("/groups/add/", data={"name": "editors"})
    assert posted.status_code == 302, (posted.status_code, posted.content)
    assert posted["Location"] == "/done/", posted["Location"]
    assert [group.name for group in Group.objects.all()] == ["editors"]
    print("SERVED a valid post:", posted.status_code, posted["Location"])

    refused = client.post("/groups/add/", data={"name": "ed"})
    assert refused.status_code == 400, (refused.status_code, refused.content)
    assert b"at least 3 characters" in refused.content, refused.content
    assert b'value="ed"' in refused.content, refused.content
    assert Group.objects.count() == 1
    print("REFUSED a short name:", refused.status_code)


def main() -> None:
    _check_the_floors()
    settings.configure(
        SECRET_KEY="x",
        ALLOWED_HOSTS=["testserver"],
        USE_TZ=True,
        ROOT_URLCONF=__name__,
        INSTALLED_APPS=[
            "django.contrib.contenttypes",
            "django.contrib.auth",
            "django.contrib.sessions",
            "django_spec_html",
        ],
        # A page reads ``request.user``.
        MIDDLEWARE=[
            "django.contrib.sessions.middleware.SessionMiddleware",
            "django.contrib.auth.middleware.AuthenticationMiddleware",
        ],
        TEMPLATES=[
            {"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True}
        ],
        DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    )
    django.setup()
    _mount()
    _serve()
    assert "rest_framework" not in sys.modules, "the package imported DRF"


if __name__ == "__main__":
    main()
