from __future__ import annotations

import copy
import dataclasses
import inspect
from collections.abc import Callable, Iterator, Mapping, Sequence
from typing import Any, cast

from django.conf import settings
from django.core import checks
from django.core.exceptions import ImproperlyConfigured
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseBase, QueryDict
from django.urls import URLResolver, get_resolver
from django.utils.decorators import classonlymethod
from django.utils.functional import cached_property
from django.utils.text import capfirst
from django.utils.translation import gettext
from django_service_specs import (
    UNSET,
    DispatchError,
    DispatchResult,
    OutputPage,
    Parameter,
    Parameters,
    SelectorKind,
    SelectorSpec,
    ServiceError,
    SpecRegistry,
    SpecSource,
    UnknownArguments,
    audience_projection_for_spec,
    dispatch,
    file_output,
    kernel_spec,
    paginate_output,
    present,
    refusal_messages,
)

from django_spec_html.http.add_argument_errors import add_argument_errors
from django_spec_html.http.request_arguments import request_arguments
from django_spec_html.http.utils import (
    check_request_hooks,
    checked_spec,
    file_response,
    html_stamp,
    refusal_outcome,
    refusal_status,
    spec_candidates,
)
from django_spec_html.types.outcome import Outcome
from django_spec_html.views.utils import (
    SPEC_RESULTS,
    SpecRequestBase,
    admitted,
    answered_rows,
    check_display,
    check_shipped_templates,
    coerced_route,
    denial,
    display_of,
    displayed,
    fallback_label,
    refusal_code,
    refusal_tree,
    scope_hidden,
    scope_read,
    spec_named,
    with_binding,
    without_errors,
)


class SpecSelectorView(SpecRequestBase):
    """A ``SelectorSpec`` served as a page: a list's rows a page at a time, or one row.

    The read side of the pages: what a person browses, filters and picks a
    row from, declared once on the spec every other reader serves too. A
    ``LIST`` spec is a list page and a ``RETRIEVE`` spec the page of one row:

        urlpatterns = [
            path("books/", SpecSelectorView.as_view(spec=books_spec)),
            path(
                "books/<int:pk>/",
                SpecSelectorView.as_view(spec=book_spec, route_kwargs=("pk",)),
            ),
        ]

    It is a spec's read page, not a model's list view: what it lists, who
    may see it, which filters it takes and what may be done to each row are
    the spec's, and the page adds only the paging and the wrapper.

    **GET**, and HEAD, which Django answers by the same handler, are the
    methods it answers; anything else is 405. A request is:

    1. **admitted**, as every page admits it: the route checked against the
       spec's parameters, then the principal the class-level check admits,
       a denial raised for the host's 403 or 404 page. The seeds the
       spec's checks name are resolved there, once, by the kernel's
       ``resolve_seeds``, and that check is asked on them;
    2. **read** by
       [`request_arguments`][django_spec_html.http.request_arguments.request_arguments]'
       query-string branch - the URL kwargs under ``route_kwargs``, the names
       ``server_arguments`` answers for dropped and then bound - as the JSON
       views read it, so a list page and a JSON list read each value the
       same way. A key the spec does not declare is ignored here, where the
       JSON views refuse it (see ``unknown_arguments``). On a list, the
       paging keys are taken off first, so ``?page=2`` never reaches the
       spec;
    3. **dispatched** by the kernel's ``dispatch``, with the grant the
       admission made, so the class-level check is asked once, and the
       seeds it resolved, so the checks dispatch asks and the selector see
       the values the class-level check saw;
    4. **rendered** with the raw rows dispatch answered, and no
       ``present()``: a template reads the rows themselves.

    **The context.** Beside ``view`` and ``spec``:

    - ``rows``: the rows served, a list. On a list page they are the page's
      rows, read in one query; on an instance page, the one row, or none for
      a ``RETRIEVE`` with ``allow_none`` that found nothing.
    - ``row``: the one row, on an instance page that found one.
    - ``page``: on a list page, the kernel's ``OutputPage`` - ``page``,
      ``limit``, ``total``, ``total_pages``, ``has_next`` - its ``items``
      the same list as ``rows``, so a template reading either reads no row
      twice. ``previous_page_query`` and ``next_page_query``, where those
      pages exist, are the query the page read with the page key replaced,
      every filter kept, for a link's ``?``.
    - ``filter``: the spec's ``filter_set``, a django-filter ``FilterSet``,
      bound to the query for display only, where the spec declares one,
      holding only the filters its ``filters_for_call`` declares to the page.
    - ``shape_form``: where the spec declares ``shapes``, each as an input
      of a GET form (``fields``: its ``name``, ``label``, ``help``,
      ``kind``, the ``values`` sent), and every other key the query held as
      ``kept`` pairs. The shapes themselves are read like any parameter.
    - ``table``: ``table_class`` built over ``rows``, where it is set.
    - ``row_displays``: with ``display_rows`` on and no ``table_class``,
      each row as its Output marks it for a person - ``label``, ``fields``
      and ``pairs``, as the form page's ``target_display`` - with the raw
      row itself as ``row``, so a template shows the one and asks
      ``available`` of the other. An Output marking no label is labelled by
      its first ``CONTENT`` string field, and ``manage.py check`` warns
      (``django_spec_html.W001``).

    **Each row carries its affordances.** Dispatch answers every row's
    affordances in bulk, as the spec's ``affordances`` declare them, and the
    page reads each row's answers once, so ``{% load django_spec_html %}``
    and ``{% if row|available:"rename" %}`` asks a row what the operation's
    own dispatch would enforce, in no query of its own. See
    [`available`][django_spec_html.templatetags.django_spec_html.available].
    With ``link_routes`` set, ``{% spec_link row "rename" %}`` renders the
    URL the operation is served at, the row's values filling its kwargs. See
    [`spec_link`][django_spec_html.templatetags.django_spec_html.spec_link].

    **Paging.** A list is paged by the kernel's ``paginate_output``: the
    page named by ``page_kwarg``, ``paginate_by`` rows to a page, never more
    than ``max_page_size``. A page that is not a whole number is page 1, and
    one past the last is the last, rather than a refusal: a public page
    clamps a link someone edited, and the page served says which it is. A
    client chooses the page size only where ``page_size_kwarg`` names the
    key it sends, bounded by ``max_page_size``, which ``as_view()`` then
    requires; a value that is not a whole number is ``paginate_by``, and a
    whole number below one is a page of one row, as ``paginate_output``
    clamps it.

    **The query a page reads is ``get_query(request)``**, the request's own
    query string unless a subclass answers another: a list that opens where
    the last visit left it reads a query the host kept in the session. The
    paging, the filter form, the spec's arguments and the links all read
    that one answer, and the template's ``request`` carries it as ``GET``.

    **The filters are the spec's.** ``filter.form`` is the ``FilterSet``'s
    form bound to the query for display, its own validation never run:
    dispatch reads the query, through the filter set's parameters, and is
    the one reader that decides, since two readers of one query string could
    disagree - django-filter's comma-separated filters split a value their
    own way.

    **A refusal is the page again**, at the status of the one map: an
    argument refusal at 400, a precondition's ``ServiceError`` at 422, and
    so on, with ``errors``, every message the refusal holds as a string, a
    message about a parameter prefixed with its path, and ``code`` for a
    refusal carrying one. The refusal is placed on ``filter.form`` too, an
    argument refusal at the fields it names. A denial is raised, for the
    host's 403 or 404 page, and a ``RETRIEVE`` that finds no row is
    ``Http404``.

    **The fragment.** An htmx request, unless boosted or a history restore,
    is answered with the results alone, at 200 whatever the outcome, as
    every page answers a fragment: ``fragment_template_name``, or the
    ``spec-results`` fragment of ``template_name``, or the shipped page's
    own fragment file. Every answer varies on the three headers that choice
    reads. A filter form's ``hx-get`` answered with it is a live search, and
    a next-page link's is a load-more.

    **A django-tables2 table is composed, never imported.** ``table_class``
    is built with the page's rows and ``order_by=()``, so the table neither
    pages nor orders them: the spec ordered them, and ``paginate_output``
    paged them. Its columns are not orderable unless
    ``table_order_by_field`` names the spec's own ordering parameter, which
    a header link then sets, for dispatch to read like any filter.

    **The page's template is optional**:
    ``django_spec_html/spec_selector.html`` by default, which this package
    ships, its results in ``django_spec_html/spec_selector_fragment.html``.
    It renders the filter form's fields, the table or each row's display,
    and the previous and next links. Found, refused at ``as_view()`` and
    overridden as ``SpecFormView``'s is.

    ``as_view()`` refuses, when the URLconf is imported, a spec that is not
    a ``SelectorSpec`` and does not compile to one; the request hooks as
    every page refuses them; paging attributes of the wrong type, a client
    page size with no ceiling, and a list spec declaring a parameter under a
    paging key, whose value could never reach it; a
    ``table_order_by_field`` the spec does not declare, since no header
    link would then sort the rows; ``link_routes`` that is not a
    ``SpecRegistry``; ``display_rows`` on a spec whose Output
    cannot display a row; and a shape a query string cannot spell, an
    object or an array of non-scalars.

    Attributes:
        spec: The read served: a ``SelectorSpec``, or a ``SpecSource``
            compiling to one. Required.
        specs: Every read the route may serve, ``spec`` among them, each
            checked at ``as_view()``; ``served_spec()`` chooses one per
            request. ``None``, the default, serves ``spec`` alone.
        template_name: The page's template, as for any Django template view:
            ``django_spec_html/spec_selector.html`` by default.
        fragment_template_name: The template an htmx request is answered
            with; ``None`` addresses ``<template_name>#spec-results``, or a
            shipped page's own fragment file.
        route_kwargs: Which URL kwargs fill which parameters, as
            ``route_arguments`` reads it.
        route_refusal_404: Whether a route capture the shape check refuses
            raises ``Http404``, as a URL converter that
            did not match would; ``False`` answers it as 0.12.0 did.
        pool_seeds: The seeds the spec's callables are resolved with, unless
            ``get_pool_seeds`` answers others for a request.
        server_arguments: The kernel's ``ServerArguments`` the server answers
            for, checked at ``as_view()``.
        unknown_arguments: What dispatch does with a query key the spec does
            not declare: ignored by default, since the query string of a
            page a person reads is written by links the page does not
            control - a tracking parameter, a bookmark from before a filter
            was renamed. ``UnknownArguments.REJECT`` refuses it at 400, as
            the JSON views do; the form and confirmation pages never send
            dispatch a query key at all. A route kwarg the spec
            does not declare raises ``ImproperlyConfigured`` under either
            (test_a_route_capture_the_spec_does_not_declare_is_refused).
        page_kwarg: The query key naming the page, ``"page"``, as Django's
            ``ListView`` names it.
        paginate_by: Rows to a page; ``None`` is the kernel's
            ``DEFAULT_PAGE_SIZE``.
        max_page_size: The most rows a page holds, whatever ``paginate_by``
            or a client asks; ``None`` sets no ceiling.
        page_size_kwarg: The query key a client chooses the page size by;
            ``None``, the default, lets no client choose.
        table_class: A django-tables2 ``Table`` class, built over the
            page's rows as ``table``; ``None`` builds none.
        table_order_by_field: The spec's ordering parameter, which the
            table's header links set; ``None`` builds the table with no
            orderable column.
        display_rows: Whether the context carries ``row_displays``, which
            the shipped template renders a row by when there is no table.
        link_routes: A kernel ``SpecRegistry`` naming each operation a row's
            affordances lead to by the name of the URL pattern serving it,
            which the ``spec_link`` tag reverses; ``None``, the default,
            links nowhere, and the tag raises.
        as_attachment: Whether a ``RETRIEVE`` spec presenting a file through
            the kernel's ``FilePresenter`` answers it as a download, the
            default, or ``inline``, for a browser to show it in place.
    """

    spec: SelectorSpec | SpecSource | None = None
    specs: Sequence[SelectorSpec | SpecSource] | None = None
    template_name = "django_spec_html/spec_selector.html"
    fragment_name = SPEC_RESULTS
    http_method_names = ["get", "head"]  # noqa: RUF012 - django-stubs has no ClassVar here
    page_kwarg: str = "page"
    paginate_by: int | None = None
    max_page_size: int | None = None
    page_size_kwarg: str | None = None
    table_class: Any = None
    table_order_by_field: str | None = None
    display_rows: bool = True
    as_attachment: bool = True
    link_routes: SpecRegistry | None = None
    # Only here does an undeclared key a stranger wrote reach dispatch, unlike REJECT.
    unknown_arguments: UnknownArguments = UnknownArguments.IGNORE

    @classonlymethod
    def as_view(cls, **initkwargs: Any) -> Callable[..., HttpResponseBase]:
        """Django's ``as_view``, then the spec, hooks, paging, table and templates checked, once.

        The spec first, so a view with no spec is refused as one whatever
        else it sets; then the request hooks, by the code every page and the
        JSON views check them with; then this page's own attributes, each
        read against the spec; and the shipped templates last.
        """
        view = super().as_view(**initkwargs)
        label = cls.__name__
        declared = initkwargs.get("spec", cls.spec)
        _selector(label, declared)
        if inspect.iscoroutinefunction(initkwargs.get("get_query", cls.get_query)):
            raise ImproperlyConfigured(
                f"{label}.get_query is async, and the view calls it without awaiting it, so it "
                "would answer a coroutine: define it with def."
            )
        for named, each in spec_candidates(label, declared, initkwargs.get("specs", cls.specs)):
            _check_candidate(cls, named, _selector(named, each), initkwargs)
        _check_link_routes(label, initkwargs.get("link_routes", cls.link_routes))
        check_shipped_templates(cls, initkwargs)
        return view

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        """The page: the spec's rows, or the refusal of the query that asked for them."""
        spec = self._checked_spec
        served = self._scoped(request, spec, kwargs, request.GET)
        if isinstance(served, HttpResponse):
            return served
        principal, grant, seeds = admitted(spec, request, kwargs, served)
        if self.route_refusal_404:
            coerced_route(spec, kwargs, served, not_found=True)
        listing = spec.kind is SelectorKind.LIST
        read = self._query(request)
        query, page, limit = self._paging(read) if listing else (read, None, None)
        query = _without_blank_shapes(spec.shapes, query)
        context: dict[str, Any] = {"request": _reading(request, read)}
        if spec.shapes:
            context["shape_form"] = _shape_form(spec.shapes, read)
        form: Any = None
        if spec.filter_set is not None:
            context["filter"] = filters = spec.filter_set(data=query, request=request)
            _keep_declared(spec, filters, served.call_context)
            form = filters.form
            without_errors(form)
        try:
            arguments = request_arguments(
                _reading(request, query),
                spec,
                url_kwargs=kwargs,
                route_kwargs=served.route_kwargs,
                server_arguments=served.server,
                call_context=served.call_context,
            )
            result = dispatch(
                spec,
                principal=principal,
                arguments=with_binding(spec, arguments, served),
                grant=grant,
                seeds=seeds,
                pool_seeds=served.seeds,
                unknown_arguments=self.unknown_arguments,
                call_context=served.call_context,
            )
        except (DispatchError, ServiceError) as refused:
            if refusal_outcome(refused) is Outcome.DENIED:
                raise denial(refused) from refused
            tree = refusal_tree(refused)
            if form is not None:
                add_argument_errors(form, tree)
            context["errors"] = [
                f"{'.'.join(where)}: {message}" if where else message
                for where, message in refusal_messages(tree)
            ]
            context.update(refusal_code(refused))
            return self._rendered(self.get_context_data(**context), status=refusal_status(refused))
        if result.kind == "not_found":
            raise Http404
        if listing:
            served_page = paginate_output(
                result.value, page=page, limit=limit, max_page_size=self.max_page_size
            )
            rows = answered_rows(spec, list(served_page.items), self.link_routes)
            context["page"] = dataclasses.replace(served_page, items=rows)
            context.update(_links(read, self.page_kwarg, served_page))
        elif file_output(spec) is not None:
            if result.value is not None:
                return file_response(present(spec, result), as_attachment=self.as_attachment)
            context["rows"] = []
            return self._rendered(self.get_context_data(**context), status=200)
        else:
            rows = (
                []
                if result.value is None
                else answered_rows(spec, [result.value], self.link_routes)
            )
            if rows:
                context["row"] = rows[0]
        context["rows"] = rows
        context.update(self._shown(spec, rows, result))
        return self._rendered(self.get_context_data(**context), status=200)

    def get_query(self, request: HttpRequest) -> QueryDict:
        """The query string the page reads: ``request.GET`` unless overridden.

        Asked once per request, and its answer is the one query the page
        reads: the paging keys taken off it, the filter form bound to it, the
        spec's arguments read from it, and the links built from it. The
        template is handed a ``request`` whose ``GET`` is this answer, so a
        tag building a link from ``request.GET``, as django-tables2's header
        sort does, keeps it. A list that remembers its last filter, sort and
        page answers the session's copy on a bare visit, and saves a visit
        that sends anything:

            class Remembered(SpecSelectorView):
                def get_query(self, request):
                    if request.GET:
                        request.session["books"] = request.GET.urlencode()
                        return request.GET
                    return QueryDict(request.session.get("books", ""))

        A hook like this one saves the query before dispatch judges it, so a
        saved query the spec refuses - a filter value no longer valid - is
        refused on every bare visit until the host forgets it; the selector
        guide's example forgets it on ``?reset=1``.

        A plain ``def``, as ``as_view()`` requires of every request hook: the
        page does not await it. The answer must be a ``QueryDict``, since the
        paging keys are popped off a copy of it as lists; anything else is a
        ``TypeError`` naming the hook. The answer is never changed in place
        (test_the_hook_s_answer_is_left_as_it_came).
        """
        return request.GET

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Django's context - ``view``, and ``extra_context`` - with the ``spec`` served."""
        kwargs.setdefault("spec", self._checked_spec)
        if self._checked_spec.context_arguments is not None:
            scope = scope_read(self._checked_spec, self.request.GET)
            kwargs.setdefault("scope_inputs", scope_hidden(scope))
        return super().get_context_data(**kwargs)

    def served_spec(self) -> SelectorSpec:
        """The read this request is served: ``spec`` compiled, unless overridden.

        Override it to choose one of ``specs`` per request, by who is asking:
        ``as_view()`` checks ``spec`` and every one of ``specs``, and an answer
        outside them is refused when the request is served.
        """
        return cast("SelectorSpec", kernel_spec(cast("SelectorSpec | SpecSource", self.spec)))

    @cached_property
    def _checked_spec(self) -> SelectorSpec:
        """``served_spec()``, asked once per request, compiled, refused unless it was checked."""
        candidates = (self.spec,) if self.specs is None else self.specs
        served = checked_spec(type(self).__name__, self.served_spec(), candidates)
        return cast("SelectorSpec", kernel_spec(served))

    def _query(self, request: HttpRequest) -> QueryDict:
        """``get_query(request)``, refused unless a ``QueryDict``; the paging copies and pops it."""
        query = self.get_query(request)
        if not isinstance(query, QueryDict):
            raise TypeError(
                f"{type(self).__name__}.get_query() must answer a QueryDict, such as "
                f"request.GET or QueryDict(saved); got {type(query).__name__}."
            )
        return query

    def _paging(self, sent: QueryDict) -> tuple[QueryDict, int | None, int | None]:
        """The query without its paging keys, and the page and the page size they asked for."""
        query = sent.copy()
        page = _whole(query.pop(self.page_kwarg, []))
        limit = self.paginate_by
        if self.page_size_kwarg is not None:
            asked = _whole(query.pop(self.page_size_kwarg, []))
            if asked is not None:
                limit = asked
        return query, page, limit

    def _shown(self, spec: SelectorSpec, rows: list[Any], result: DispatchResult) -> dict[str, Any]:
        """``table`` and ``row_displays``, each where the view asks for it."""
        if self.table_class is not None:
            keywords: dict[str, Any] = {"order_by": ()}
            if self.table_order_by_field is None:
                keywords["orderable"] = False
            else:
                keywords["order_by_field"] = self.table_order_by_field
            return {"table": self.table_class(rows, **keywords)}
        if not self.display_rows:
            return {}
        presenter, projection = display_of(spec)
        chosen = fallback_label(spec, projection)
        if chosen is not None:
            projection = dataclasses.replace(projection, label=chosen)
        presented = presenter.presented_rows(tuple(rows), result.context)
        return {
            "row_displays": [
                {"row": row, **displayed(each, projection)}
                for row, each in zip(rows, presented, strict=True)
            ]
        }


_NOT_FLAT = frozenset({"array", "object"})
_BOOLEAN_SPELLINGS = {"true": "true", "1": "true", "false": "false", "0": "false"}


def _shape_form(shapes: Parameters, read: QueryDict) -> dict[str, Any]:
    """The shapes as a GET form's inputs, each holding what ``read`` sent, and every other key."""
    fields = []
    for shape in shapes:
        sent = read.getlist(shape.name)
        field: dict[str, Any] = {
            "name": shape.name,
            "label": capfirst(shape.name.replace("_", " ")),
            "help": shape.help or "",
            "values": sent or [""],
            "kind": "text",
        }
        if shape.type == "boolean":
            field["kind"] = "select"
            field["choices"] = [("true", gettext("Yes")), ("false", gettext("No"))]
            spelled = sent[-1].lower() if sent else _default(shape)
            field["values"] = [_BOOLEAN_SPELLINGS.get(spelled, "")]
        elif shape.choices is not None and shape.type != "array":
            field["kind"] = "select"
            field["choices"] = [
                (str(value), str(dict(shape.choice_labels or ()).get(value, value)))
                for value in shape.choices
            ]
            field["values"] = sent or [_default(shape)]
        fields.append(field)
    names = shapes.names()
    kept = [(key, value) for key, values in read.lists() if key not in names for value in values]
    return {"fields": fields, "kept": kept}


def _default(shape: Parameter) -> str:
    """``shape``'s declared default as a query string spells it, or ``""`` with none."""
    if shape.default is UNSET:
        return ""
    return str(shape.default).lower() if shape.type == "boolean" else str(shape.default)


def _without_blank_shapes(shapes: Parameters, query: QueryDict) -> QueryDict:
    """``query`` with an array shape's blank values dropped: an input left empty sends none."""
    blank = [
        shape.name for shape in shapes if shape.type == "array" and "" in query.getlist(shape.name)
    ]
    if not blank:
        return query
    kept = query.copy()
    for name in blank:
        values = [value for value in kept.getlist(name) if value != ""]
        if values:
            kept.setlist(name, values)
        else:
            del kept[name]
    return kept


def _attributes(cls: type[SpecSelectorView]) -> dict[str, Any]:
    """The paging attributes as the class declares them, for ``initkwargs`` to override."""
    return {
        "page_kwarg": cls.page_kwarg,
        "page_size_kwarg": cls.page_size_kwarg,
        "paginate_by": cls.paginate_by,
        "max_page_size": cls.max_page_size,
    }


def _check_candidate(
    cls: type[SpecSelectorView], label: str, spec: SelectorSpec, initkwargs: Mapping[str, Any]
) -> None:
    """Refuse a spec the page could not serve: its hooks, paging, table or display."""
    check_request_hooks(cls, initkwargs, spec)
    _check_paging(label, spec, {**_attributes(cls), **initkwargs})
    _check_table(
        label,
        spec,
        initkwargs.get("table_class", cls.table_class),
        initkwargs.get("table_order_by_field", cls.table_order_by_field),
    )
    _check_shapes(label, spec)
    if _displays_rows(cls, spec, initkwargs):
        check_display(
            label,
            spec,
            shown="its rows",
            remedy="set table_class, or display_rows = False for a template of the project's own",
            label_fallback=True,
        )


def _displays_rows(
    cls: type[SpecSelectorView], spec: SelectorSpec, initkwargs: Mapping[str, Any]
) -> bool:
    """Whether the page shows ``spec``'s rows by its Output: no file, no table, display on."""
    return bool(
        file_output(spec) is None
        and initkwargs.get("display_rows", cls.display_rows)
        and initkwargs.get("table_class", cls.table_class) is None
    )


def _check_shapes(label: str, spec: SelectorSpec) -> None:
    """Refuse a shape a query string cannot spell: an object, or an array of non-scalars."""
    for shape in spec.shapes:
        items = shape.items
        if shape.type == "object" or (
            shape.type == "array" and (not isinstance(items, str) or items in _NOT_FLAT)
        ):
            raise ImproperlyConfigured(
                f"{label} reads its spec's shapes from the query string, and the shape "
                f"{shape.name!r} is {_spelled(shape)}, which a query string cannot spell: "
                "declare it as a scalar or an array of scalars, or serve the spec on a "
                "transport that takes JSON."
            )


def _spelled(shape: Parameter) -> str:
    """``shape``'s type as a refusal names it."""
    if shape.type == "object":
        return "an object"
    return (
        "an array of objects" if not isinstance(shape.items, str) else f"an array of {shape.items}s"
    )


@checks.register(checks.Tags.urls)
def _check_row_labels(app_configs: Any = None, **kwargs: Any) -> list[checks.CheckMessage]:
    """``django_spec_html.W001`` for each routed selector page labelling its rows by a fallback."""
    found: list[checks.CheckMessage] = []
    if not getattr(settings, "ROOT_URLCONF", None):
        return found
    for callback in _routed(get_resolver().url_patterns):
        view_class = getattr(callback, "view_class", None)
        if not (isinstance(view_class, type) and issubclass(view_class, SpecSelectorView)):
            continue
        initkwargs = callback.view_initkwargs
        label = view_class.__name__
        declared = initkwargs.get("spec", view_class.spec)
        for named, each in spec_candidates(
            label, declared, initkwargs.get("specs", view_class.specs)
        ):
            spec = _selector(named, each)
            if not _displays_rows(view_class, spec, initkwargs):
                continue
            chosen = fallback_label(spec, audience_projection_for_spec(spec))
            if chosen is not None:
                found.append(
                    checks.Warning(
                        f"{named} labels each row by {chosen!r}, the first CONTENT string "
                        f"field of {spec_named(spec)}'s Output, since it marks no field "
                        "FieldMarking.label().",
                        hint=f"Mark the field naming a row FieldMarking.label(), {chosen!r} "
                        "or another, to choose it and silence this warning.",
                        obj=view_class,
                        id="django_spec_html.W001",
                    )
                )
    return found


def _routed(patterns: Sequence[Any]) -> Iterator[Any]:
    """Every view callback the URL patterns route to, into each include."""
    for each in patterns:
        if isinstance(each, URLResolver):
            yield from _routed(each.url_patterns)
        else:
            yield each.callback


def _selector(label: str, spec: Any) -> SelectorSpec:
    """``spec`` compiled to the ``SelectorSpec`` it must be, or refused naming what it is."""
    try:
        compiled = kernel_spec(spec)
    except TypeError as error:
        raise ImproperlyConfigured(f"{label}.as_view() needs a SelectorSpec: {error}") from error
    if not isinstance(compiled, SelectorSpec):
        raise ImproperlyConfigured(
            f"{label}.as_view() needs a SelectorSpec, the read a page lists or shows; got "
            f"{type(compiled).__name__}. A write is served by SpecFormView or SpecConfirmView."
        )
    return compiled


def _check_paging(label: str, spec: SelectorSpec, configured: Mapping[str, Any]) -> None:
    """Refuse paging attributes that could not page, and a list spec that declares a paging key."""
    page_kwarg = configured["page_kwarg"]
    size_kwarg = configured["page_size_kwarg"]
    if not _is_key(page_kwarg):
        raise ImproperlyConfigured(
            f"{label}.page_kwarg must be the query key naming the page; got {page_kwarg!r}."
        )
    if size_kwarg is not None and (not _is_key(size_kwarg) or size_kwarg == page_kwarg):
        raise ImproperlyConfigured(
            f"{label}.page_size_kwarg must be None or a query key other than page_kwarg; "
            f"got {size_kwarg!r}."
        )
    for name in ("paginate_by", "max_page_size"):
        size = configured[name]
        if size is not None and (not isinstance(size, int) or isinstance(size, bool) or size < 1):
            raise ImproperlyConfigured(
                f"{label}.{name} must be None or a positive int; got {size!r}."
            )
    if size_kwarg is not None and configured["max_page_size"] is None:
        raise ImproperlyConfigured(
            f"{label}.page_size_kwarg lets a client choose the page size, and max_page_size "
            "sets no ceiling on it: set max_page_size."
        )
    if spec.kind is not SelectorKind.LIST:
        return
    taken = sorted(
        name
        for name in (page_kwarg, size_kwarg)
        if name in spec.parameters(call_context=html_stamp()).names()
    )
    if taken:
        raise ImproperlyConfigured(
            f"{label} pages by {', '.join(taken)}, which the spec declares as a parameter: the "
            "page takes its paging keys off the query before the spec reads it, so the "
            "parameter could never be sent. Name another key with page_kwarg or "
            "page_size_kwarg."
        )


def _check_link_routes(label: str, routes: Any) -> None:
    if not isinstance(routes, (SpecRegistry, type(None))):
        raise ImproperlyConfigured(
            f"{label}.link_routes is a {type(routes).__name__}: set a SpecRegistry whose names "
            "are URL pattern names, or None for a page whose rows link nowhere."
        )


def _check_table(label: str, spec: SelectorSpec, table_class: Any, order_by_field: Any) -> None:
    """Refuse a ``table_order_by_field`` the spec does not declare."""
    if order_by_field is None:
        return
    key = f"{getattr(getattr(table_class, '_meta', None), 'prefix', '') or ''}{order_by_field}"
    if key in spec.parameters(call_context=html_stamp()).names():
        return
    raise ImproperlyConfigured(
        f"{label}.table_order_by_field is {order_by_field!r}, so every header link sends "
        f"{key!r}, which the spec does not declare: dispatch would ignore it, or refuse it "
        "under REJECT, and no header would sort the rows. Name the spec's own ordering "
        "parameter, such as its filter set's OrderingFilter, less any prefix "
        "the table's Meta sets."
    )


def _keep_declared(spec: SelectorSpec, filters: Any, call_context: dict[str, Any]) -> None:
    """Take off ``filters`` each filter none of whose keys the call declares, before its form."""
    declared = spec.parameters(call_context=call_context).names()
    for name, filter_obj in tuple(filters.filters.items()):
        suffixes = getattr(getattr(filter_obj.field_class, "widget", None), "suffixes", None)
        keys = [f"{name}_{each}" for each in suffixes or ()] or [name]
        if not any(key in declared for key in keys):
            del filters.filters[name]


def _is_key(name: Any) -> bool:
    """Whether ``name`` can be a query key: a non-empty string."""
    return isinstance(name, str) and bool(name)


def _whole(sent: list[str]) -> int | None:
    """The last of ``sent`` as a whole number, or ``None`` where there is none or it is not one."""
    if not sent:
        return None
    try:
        return int(sent[-1])
    except ValueError:
        return None


def _reading(request: HttpRequest, query: QueryDict) -> HttpRequest:
    """``request`` with its query string ``query``, as the template reads it."""
    reading: Any = copy.copy(request)
    reading.GET = query
    return reading


def _links(sent: QueryDict, page_kwarg: str, page: OutputPage) -> dict[str, str]:
    """``previous_page_query`` and ``next_page_query``, where those pages exist."""
    links: dict[str, str] = {}
    if page.page > 1:
        links["previous_page_query"] = _with_page(sent, page_kwarg, page.page - 1)
    if page.has_next:
        links["next_page_query"] = _with_page(sent, page_kwarg, page.page + 1)
    return links


def _with_page(sent: QueryDict, page_kwarg: str, number: int) -> str:
    """``sent``, urlencoded, its page key set to ``number``."""
    query = sent.copy()
    query[page_kwarg] = str(number)
    return query.urlencode()
