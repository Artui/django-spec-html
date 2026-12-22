.PHONY: help init test messages messages-check lint lint-fix format format-check type-check deps-bump docs-serve docs-build release-bump release-publish release-publish-prepare release-publish-finalize release-check-branch

help:
	@echo "Available targets:"
	@echo "  init             Sync deps (all groups) and install pre-commit hooks"
	@echo "  test             Run pytest with coverage (100% required)"
	@echo "  messages         Regenerate the source catalog (needs GNU gettext)"
	@echo "  messages-check   Fail if the committed source catalog is not what messages writes"
	@echo "  lint             Run ruff check, ty check and the import layers"
	@echo "  lint-fix         Auto-fix lint issues with ruff"
	@echo "  format           Format with ruff"
	@echo "  format-check     Verify formatting"
	@echo "  type-check       Run ty over the package"
	@echo "  deps-bump        Upgrade pinned dependencies"
	@echo "  docs-serve       Live-reload docs at http://localhost:8000 (needs mkdocs.yml)"
	@echo "  docs-build       Build docs into ./site (strict — fails on broken links)"
	@echo "  release-bump     Bump version files + CHANGELOG. Usage: make release-bump VERSION=X.Y.Z"
	@echo "  release-publish  prepare → uv publish → finalize (workstation release)"
	@echo "  release-publish-prepare   Run by release.yml on push to main (no-op unless bumped)"
	@echo "  release-publish-finalize  Tag vX.Y.Z + create GitHub Release after PyPI publish"
	@echo "  release-check-branch      Check a release PR's bump. Usage: RELEASE_BRANCH=release/X.Y.Z[-suffix] make release-check-branch"

init:
	uv sync --all-groups
	uv run pre-commit install

test:
	uv run pytest

# The source catalog, every msgid the package marks, with no translation: the
# file a contributed language starts from. Generated, never edited by hand.
# Written so that neither the clock nor a moved line changes it: no source
# locations, so a line moving elsewhere is not a diff; no wrapping, which
# differs between gettext releases; no obsolete entries, so a removed msgid
# leaves; and a fixed creation date, which makemessages would otherwise stamp
# with the clock and the machine's time zone. makemessages configures settings itself when none
# are, so no settings module is named here.
MESSAGES_DIR := django_spec_html/locale

messages:
	cd django_spec_html && uv run django-admin makemessages --locale en --no-location --no-wrap --no-obsolete
	perl -pi -e 's/^"POT-Creation-Date: .*/"POT-Creation-Date: YEAR-MO-DA HO:MI+ZONE\\n"/' $(MESSAGES_DIR)/en/LC_MESSAGES/django.po

# CI runs this: a msgid added, changed or removed without the catalog
# regenerated beside it fails here rather than shipping unlisted.
messages-check: messages
	@if [ -n "$$(git status --porcelain -- $(MESSAGES_DIR))" ]; then \
		git status --short -- $(MESSAGES_DIR); git diff -- $(MESSAGES_DIR); \
		echo "The source catalog is stale: run 'make messages' and commit $(MESSAGES_DIR)."; exit 1; \
	fi

lint:
	uv run ruff check .
	uv run ty check django_spec_html
	uv run lint-imports

lint-fix:
	uv run ruff check --fix .

format:
	uv run ruff format .

format-check:
	uv run ruff format --check --diff .

type-check:
	uv run ty check django_spec_html

deps-bump:
	uvx uv-upx upgrade run --profile with_pinned

docs-serve:
	uv run --group docs mkdocs serve

docs-build:
	uv run --group docs mkdocs build --strict

release-bump:
	@if [ -z "$(VERSION)" ]; then \
		echo "Usage: make release-bump VERSION=X.Y.Z"; exit 1; \
	fi
	uvx bump-my-version bump --new-version "$(VERSION)" patch
	@echo ""
	@echo "Bumped to $(VERSION). Edit CHANGELOG.md to fill the new section,"
	@echo "review with 'git diff', then run 'make release-publish'."

# Release pipeline. The version lives in django_spec_html/version.py (pyproject
# pulls it in via [tool.hatch.version] dynamic). The three targets below wrap
# scripts/release-publish.sh, which is the single source of truth for the flow
# and stays byte-identical across the services + mcp-server repos.
#
#   release-publish-prepare   — version short-circuit, pytest, uv build, extract
#                               CHANGELOG section. Called by release.yml on every
#                               push to main; no-ops unless the version was
#                               bumped past the most recent vX.Y.Z tag, or
#                               this is a re-run on the tagged commit.
#   release-publish-finalize  — tag vX.Y.Z, push it, create the GitHub Release.
#                               Called after PyPI publish succeeds in CI.
#   release-publish           — prepare → uv publish → finalize. For end-to-end
#                               workstation releases. Set DRY_RUN=1 to rehearse.
RELEASE_PACKAGE_NAME := django-spec-html
RELEASE_VERSION_FILES := django_spec_html/version.py|^__version__[^=]*= *

release-publish:
	@PACKAGE_NAME='$(RELEASE_PACKAGE_NAME)' \
	VERSION_FILES="$$(printf '$(RELEASE_VERSION_FILES)')" \
		bash scripts/release-publish.sh all

release-publish-prepare:
	@PACKAGE_NAME='$(RELEASE_PACKAGE_NAME)' \
	VERSION_FILES="$$(printf '$(RELEASE_VERSION_FILES)')" \
		bash scripts/release-publish.sh prepare

release-publish-finalize:
	@PACKAGE_NAME='$(RELEASE_PACKAGE_NAME)' \
	VERSION_FILES="$$(printf '$(RELEASE_VERSION_FILES)')" \
		bash scripts/release-publish.sh finalize

# The branch reaches the script through RELEASE_BRANCH in the environment, never
# spliced into this recipe: a ref name may hold quotes, `$` or backticks.
release-check-branch:
	@PACKAGE_NAME='$(RELEASE_PACKAGE_NAME)' \
	VERSION_FILES="$$(printf '$(RELEASE_VERSION_FILES)')" \
		bash scripts/release-publish.sh check-branch
