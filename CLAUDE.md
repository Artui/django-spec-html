# django-spec-html

A `django-service-specs` spec (the kernel's) served over plain Django: as a page, by the
views in `views/` and the `ModelAdmin` mixin in `model_admin/`, and as JSON, by the views in
`http/`. It depends on Django and the kernel alone: never on DRF, and never on
django-tables2, whose `Table` a host passes in.

Dispatch, authorization, argument coercion and the refusal types are the kernel's. This
package maps them onto a request and a response, and restates none of them.

## Commands

- What CI checks, except the version matrix, the lowest declared versions and the scan of the
  history for secrets:
  `make lint format-check test docs-build messages-check && uv run pre-commit run --all-files`
- One test file: `uv run pytest tests/views/test_spec_form_view.py --no-cov`. Without
  `--no-cov` it fails the 100% coverage gate, which counts the whole package.
- After adding, changing or removing a translated string: `make messages`, and commit the
  catalog. It needs GNU gettext.

Style, layering, comment length and the like are checks, in `pyproject.toml` and
`.pre-commit-config.yaml`; their messages say what to do.

## Where code goes

- `http/` holds the JSON views and the request readers that the pages use too. `views/` holds
  the pages. `model_admin/` and `templatetags/` build on `views/`. `types/` holds value types.
- What the pages share is in `views/utils.py`: `SpecRequestBase` is what every page reads off
  a request, and `SpecPageBase` is every step of a post (admission, the target, dispatch, the
  refusal, the success, the commit rule). A change to one of these goes there, not into one
  page.
- `model_admin/` is not named `admin/`, because `admin.autodiscover()` would then import it in
  every project that installs the app. The package root must also import in a project without
  `django.contrib.admin`.
- `templates/`, `locale/` and `templatetags/` sit where they do because Django looks only
  there. The `templatetags/` module is named for what `{% load %}` reads.
- An exported name is in its subpackage's `__all__` and in the root's.
- One name for each thing: a rename replaces it everywhere and leaves no alias.

## Decisions that look like mistakes

- **There are two `NON_FIELD_ERRORS`.** The kernel's is `"non_field_errors"`, the key in a
  refusal; Django's is `"__all__"`, the key on a bound form, imported in
  `add_argument_errors` as `FORM_NON_FIELD_ERRORS`. A replace by name swaps them.
- **`REFUSAL_STATUSES` in `http/utils.py` has a row for every refusal**, even one whose
  status is its base class's. `unanswered_refusals` does not notice a missing one, because the
  base's row answers for it; `test_every_refusal_has_a_row_of_its_own` does. The page and the
  JSON views both read their status from it.
- **`UnsupportedMediaType` is this package's own refusal**, because the kernel knows no
  transport. Nothing in the kernel lists it.
- **`gettext_noop` is not Django's**, which needs configured settings when the module is
  imported. Keep the name: `makemessages` and `tests/test_locale.py` look for it.
- **`SpecFormView.spec` takes a `ServiceSpec` only**, while the JSON views also take a
  `SpecSource`. Do not widen it in passing.
- **`SERVICE_SPECS_MAX_ARRAY_LENGTH` is the kernel's setting**, so it is not renamed here.
- **The test settings do not install the kernel as an app**, to show that nothing needs it.
  They leave out the messages app too, which only the admin tests and the tests of a success
  message add, so that the pages are also tested without it.
- **The test project reuses the kernel's names** (`tests.adapter_app`, `tests.dispatch_app`),
  so that its tests can be read beside the kernel's.

## Tests

- No DRF in any environment the suite runs in.
- When several checks can refuse the same input, choose an input that only the check under
  test refuses, and assert its message.
- Coverage sees `if a and b` as one branch. Have a test that fails without each condition.

## Types

- `Any` only where Django's own type is `Any`; a dataclass rather than a `dict[str, Any]`.

## Releasing

- A merge to `main` publishes only when the version in `version.py` has no tag yet. A release
  is a PR from `release/X.Y.Z` that includes `make release-bump VERSION=X.Y.Z`.
- PyPI trusts the workflow file `release.yml` and the environment `pypi` by name. Renaming
  either breaks the next release, and no check here fails first.
