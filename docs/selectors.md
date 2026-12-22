# Serving a read

A selector spec served as a page: a list of rows a person filters and pages
through, or one row. `SpecSelectorView` admits the request as every page
does, reads the query string as the spec's arguments, runs the kernel's
`dispatch`, and renders the rows the selector returned. It answers `GET` and
`HEAD` and nothing else, since a read changes nothing; an operation a row
offers is a link to the page that runs it, such as a
[`SpecConfirmView`](confirm.md).

```python
from django_spec_html import SpecSelectorView
```

The example lists books, filters them by title and author, and offers to
withdraw a published one. Its specs:

```python
--8<--
docs/examples/spec_selector.py:spec
--8<--
```

`BookOut` marks `pk` as the handle, another call's input that a page never
shows, and `title` as the label, the name a page calls a row by.

and its URLconf, a list page, the same list as a table, a page for one book
and the page that withdraws it:

```python
--8<--
docs/examples/spec_selector.py:urls
--8<--
```

The module is a whole project's URLconf over the shipped templates, so it
serves real pages: set `ROOT_URLCONF = "docs.examples.spec_selector"`, list
`django_spec_html`, `django_tables2` and `tests.adapter_app` in
`INSTALLED_APPS`, run `manage.py migrate --run-syncdb` (the test app ships
no migrations), call `docs.examples.spec_selector.seed()` once from
`manage.py shell`, and open `/books/`.

## What the page renders

`as_view()` refuses a spec that is not a `SelectorSpec`, or a source that
does not compile to one, when the URLconf is imported, and points a write at
the form pages. The context holds `view` and `spec`, as every page's does, and:

| Key | On a list | On an instance page |
| --- | --- | --- |
| `rows` | the page's rows | the one row, or none where `allow_none` let a missing one through |
| `row` | - | the one row |
| `page` | the kernel's `OutputPage`: `page`, `limit`, `total`, `total_pages`, `has_next`, and `items`, which is `rows` | - |
| `previous_page_query`, `next_page_query` | the query string of each neighbouring page, where it exists | - |
| `filter` | the spec's `filter_set`, bound to the query string, holding the filters declared to the page | the same |
| `shape_form` | the spec's [shapes](#shapes) as a GET form's inputs, where it declares any | the same |
| `row_displays` | each row with its `label` or `pairs`, as its Output marks it | the same |
| `table` | the `table_class` table, where one is set | the same |
| `errors`, `code` | on a refusal, in place of the rows | the same |

A key with nothing to hold is absent, so `{% if page %}` is false on an
instance page. A row the selector does not find is `Http404`, as the form
pages answer it.

**The rows are the selector's own**, never a presenter's copy: a template
reads `row.author.name` off a `Book` it was handed. What a person is shown by
default is each row as the spec's Output marks it - its `label`, or its
fields with the handle left out - which is `row_displays`, presented with the
context dispatch built for the call. So `as_view()` refuses a spec whose
Output the page cannot display, unless the page is told it needs no
display: `table_class` set, or `display_rows = False` for a template of the
project's own.

**A row is named by the field its Output marks `FieldMarking.label()`.** An
Output marking none is labelled by its first string field a person reads, in
declared order: one whose audience is `CONTENT`, never a `HANDLE` or a
`HIDDEN` field. So a spec written for another transport, with no label in
mind, serves a list page as it stands. The page says so: `manage.py check`
reports `django_spec_html.W001`, a `urls` check, for each routed selector page labelling its
rows that way, naming the view, the spec and the field, and marking a field
the label, the same one or another, silences it. `as_view()` still refuses an
Output marking no field and holding no such string field, since nothing on
it could name a row; one that marks fields but holds no such string field
shows each row by its `pairs`.

## Paging

A list is paged by the kernel's `paginate_output`: one `COUNT`, then the page
of rows, both clamped, so page 99 of three is page three and its links lead
where their labels say.

| Attribute | Default | |
| --- | --- | --- |
| `page_kwarg` | `"page"` | the query key naming the page |
| `paginate_by` | `None`, the kernel's 100 | the page size |
| `max_page_size` | `None` | the ceiling on any page size |
| `page_size_kwarg` | `None` | a query key a client chooses the page size with, up to `max_page_size`, which it then needs |

**The paging keys never reach the spec.** They are taken off the query before
the spec reads it, so `?page=2` is the page's under either
[`unknown_arguments` policy](#a-key-the-spec-does-not-declare), and
`as_view()` refuses a list spec declaring a parameter under a paging key,
since that parameter could never be sent. Rename the key with `page_kwarg`
instead. A page that is not a whole number is page one, and a
size that is not one is `paginate_by`. An instance page is not paged, so its
query is all the spec's: there `?page=2` is an argument like any other.

The links keep every other key, the filters and a client's page size among
them, and replace the page.

## A list that remembers its query

The query the page reads is `get_query(request)`, which answers
`request.GET` unless a subclass answers another `QueryDict`. The page asks it
once a request and reads every key from its answer: the paging keys, the
filter form, the spec's arguments and the links. A list that opens where the
last visit left it keeps the query in the session:

```python
--8<--
docs/examples/spec_selector.py:remembered
--8<--
```

A bare visit to `/books/remembered/` serves the filters, the sort and the page
of the visit before it, and its links keep them; a visit that sends any key is
the query, and is saved in its place. The template is handed a `request`
whose `GET` is the query the page read, so a tag building a link from
`request.GET` keeps it too: a django-tables2 table's header sort links carry
the remembered filters. The project needs Django's sessions installed, as the
session is the host's and not the page's.

The hook saves the query before dispatch judges it. A saved query the spec
refuses - a key it no longer declares under `REJECT`, or a filter value that
is no longer valid, such as an author since deleted - is refused again on
every bare visit. So the example forgets it on `?reset=1`, which answers the
list with no query at all; a page's "clear filters" link is that URL.

The hook is a plain `def`, as every request hook is, and `as_view()` refuses
an `async def` one, since the page does not await it. An answer that is not
a `QueryDict` raises `TypeError` naming the hook: the paging keys are popped
off a copy of it as lists.

## Filters

A spec's `filter_set` is the page's filter form, as `filter`: bound to the
query string for display, with the paging keys taken off. **The page never
validates it.** Dispatch reads the same query through the same filter set and
is the one reader that decides; its refusal is placed on that form by
[`add_argument_errors`][django_spec_html.http.add_argument_errors.add_argument_errors],
so `filter.form.errors` is the refusal, and an error the form would have
raised in words of its own is not shown twice. A refused query renders the
page at its refusal's status - 400 for a value the reads refuse - with the
messages in `errors` and no rows.

**The form holds only the filters declared to the page.** A `FilterSet` whose
`filters_for_call` classmethod leaves a filter out under the `html` stamp
(`call_transport(call_context) == HTML_TRANSPORT`) renders no field for it, a
range filter's two keys alike, and dispatch refuses its key as unknown, as it
would any key the spec does not declare. `as_view()` reads the same declaration:
a `table_order_by_field` or a `route_kwargs` entry naming a filter left off
the page is refused, and a paging key only a filter left off the page declares
is served.

The shipped page draws the form's fields with no errors beside them, and
every message of a refusal in the results, so a page that swaps its results
under htmx shows them too.

## Shapes

A spec's `shapes` shape what its presenter renders rather than which rows it
reads, such as the fields each row shows. The page reads each from the query
string by its name, as it reads the spec's other parameters, coerced by the
kernel's `coerce_flat`, so `?fields=title` reaches `PresentationContext.shapes`
and a callable naming `shapes`. A value the shape refuses is the page's
argument refusal, at 400.

The shipped page renders a second GET form above the results for a spec
declaring shapes, `shape_form`: one input per shape, labelled by its name and
helped by its `help`, holding what the query sent; a select shows the
shape's default when the query sent nothing. A boolean is a select of yes and no, so it can be
switched off against a true default; a scalar with `choices` is a select too,
anything else a text input, one per value an array was sent. An array's input
left empty sends no value: the page drops an array shape's blank values
before the spec reads them, as a blank scalar is dropped. Every other key the page read, the page and the filters among
them, rides along as a hidden input, and the filter form carries the shapes
in turn, so neither form drops what the other set. A spec with no shapes
renders no such form.

`as_view()` refuses a shape a query string cannot spell, an object or an
array of anything but scalars; such a spec is served where JSON is, by the
JSON views or another transport. A list spec's shape named by a paging key is
refused as any parameter of its is.

## A key the spec does not declare

**Is ignored.** `SpecSelectorView.unknown_arguments` is
`UnknownArguments.IGNORE`, so `?utm_source=newsletter` on a list page serves
the rows as if it were not there, and beside a filter the filter is read as
usual. The page links keep it, as they keep every key. The query string of a
page a person reads is written by links the page does not control: a
tracking parameter, a bookmark from before a filter was renamed. Refusing what the spec does not declare would answer that visitor a
400 for the link. It holds on an instance page too.

A key the spec does declare is still read by its declaration, so
`?author=999` is refused at 400 whatever else the query carries, and a
route kwarg the spec does not declare is the host's misconfiguration under
either policy. The form and confirmation pages send dispatch only their
form's fields and the route, so a query key they do not declare never reaches
it; the [JSON views](http.md) refuse an undeclared key by default, since a
client's code chose it rather than whoever wrote a link.

A list whose query is built by code alone opts back into the refusal:

```python
--8<--
docs/examples/spec_selector.py:strict
--8<--
```

which answers `?utm_source=newsletter` with a 400 and `utm_source: Unknown
argument.` on the page, placed on the filter form's non-field errors.

## What a row offers

A selector spec's `affordances` name the operations a row offers, and dispatch
answers every condition for every row in the page's one query: a `Q` as an
annotation on it, a callable once. The page attaches those answers to each
row it serves, and the `available` filter reads them:

```django
{% load django_spec_html %}
{% for row in rows %}
  {{ row.title }}
  {% if row|available:"withdraw" %}<a href="{% url "withdraw-book" row.pk %}">Withdraw</a>
  {% else %}<span>Not available</span>{% endif %}
{% endfor %}
```

So the button follows the rule the operation's own dispatch enforces, and
asking costs no query. **A name the spec does not declare raises**
`TemplateSyntaxError`, naming those it does, rather than reading as
unavailable for good.

**Read a negated or combined condition through `{% with %}`.** Django's
`{% if %}` reads an error raised inside `not`, `and`, `or` or a comparison
as the whole condition false, so `{% if not row|available:"withdarw" %}`
draws nothing and raises nothing. `{% with %}` resolves the filter outside
`{% if %}`, so the same misspelt name raises there:

```django
{% with ok=row|available:"withdraw" %}
  {% if not ok %}<span>Not available</span>{% endif %}
{% endwith %}
```

A filter on its own, `{% if row|available:"withdraw" %}`, raises as it is.
The same holds for `unavailable`, below.

A row that is a mapping, such as one from `values()`, is answered on a copy,
so a selector's own rows are left as they were. A row that cannot carry an
attribute, such as a tuple from `values_list()`, is served without answers,
and either filter raises for it.

A row that wraps its model instance, a frozen dataclass for one, is answered
as well when the spec declares `row_object`, which the kernel reads once for
every transport: the answers are put on the wrapper past its frozen guard, so
`row|available:"withdraw"` and `row|unavailable:"withdraw"` read it unchanged,
and the answers come from the same one query dispatch already made for every
row. A wrapper with `__slots__` has no place to carry them and is served
without answers, as a tuple is.

### Why a row's action is unavailable

The `unavailable` filter reads the same answers and says why: the row's
answer, with the `code` and `reason` of the first condition the row does
not meet, when the action is unavailable, and `None` when it is available.
It costs no query either, and raises for the same names and rows.

```django
{% with why=row|unavailable:"withdraw" %}
  {% if why %}<span title="{{ why.code }}">{{ why.reason }}</span>
  {% else %}<a href="{% url "withdraw-book" row.pk %}">Withdraw</a>{% endif %}
{% endwith %}
```

A condition on the row asked of a row that no longer exists answers with no
code and no reason, since none of the conditions' sentences is true of it:
`why` is still the answer, so `{% if why %}` holds, and `{{ why.reason }}`
renders as any missing variable does. The answer is a `dict`, so
`{{ why|json_script:"why" }}` hands it to a script, and a fresh copy per read
whose `clear` and `popitem` no template can call, so a template cannot empty
it.

### Where a row's action leads

`{% url %}` above spells out each operation's URL and which row field fills
it. The `spec_link` tag reads both off the spec instead: set `link_routes` to
a kernel `SpecRegistry` naming each operation by the name of the URL pattern
serving it, and the tag reverses that name with the row's values for the
link's required reads, those naming the row, as the kernel's `row_links`
binds them:

```python
--8<--
docs/examples/spec_selector.py:links
--8<--
```

```django
{% spec_link row "withdraw" as link %}
{% if link.available %}<a href="{{ link.url }}">Withdraw</a>
{% else %}<span title="{{ link.code }}">{{ link.reason }}</span>{% endif %}
```

`{% spec_link row "withdraw" %}` on its own renders the URL. With `as`, the
link carries `url`, `available`, and `code` and `reason` when it is not
available, as `unavailable` answers them, so it costs no query either. An
optional read, such as a rename's new title the row happens to carry, stays
out of the URL for the page it leads to to ask.

**What the tag cannot resolve raises at render**, a `TemplateSyntaxError`
naming the link: a page with no `link_routes`, an operation it does not name
or names twice, and a pattern `reverse` cannot fill with exactly the required
reads, for an unavailable row
too, so a broken route shows on the first render. A tag never sits inside
`{% if %}`, so nothing swallows its error. The kernel's `check_links` system
check reports a link that cannot bind before any page renders.

A row's action refused or gone is the host's to answer, for htmx too, by the
handlers in [a denial under htmx](pages.md#denials).

## A django-tables2 table

`table_class` names a [django-tables2](https://django-tables2.readthedocs.io/)
`Table`. The page builds it over the rows it served, as `table`, and the
shipped template includes the table's own template. **The package does not
depend on django-tables2**: install it and list `django_tables2` in
`INSTALLED_APPS` in a project that sets `table_class`.

```python
--8<--
docs/examples/spec_selector.py:table
--8<--
```

A `TemplateColumn` asks each `record` what it offers, as a template asks a
row: the example's shows the button, or the reason it is not there. **The table never pages or orders the rows**: they are the spec's page,
in the spec's order. It is built with no `request`, since django-tables2 then
runs its `RequestConfig`, which would page and order the data from the query
string, and with `order_by=()`, so a `Meta.order_by` is never applied.

With no `table_order_by_field`, no column is orderable and no header links a
sort. Set it to a parameter the spec declares - a filter set's
`OrderingFilter`, `o` in the example - and each orderable column's header
links `?o=<column>`, which dispatch reads as any other argument. `as_view()`
refuses a field the spec does not declare. A table whose `Meta` sets a `prefix`
links the prefixed key, `?t-o=<column>` for a prefix of `t-`, so that key is the
one the spec must declare. Mark a column the filter cannot
order by `orderable=False`, as the example's `author` is: its link would send
a value the `OrderingFilter` refuses, and answer 400.

Two limits follow from the table never being told the order. A header always
links the ascending sort, so a second click does not reverse it; a link
reversing it is the template's to write, from `filter.form`. And a header link
keeps the page the person was on, where a new order usually starts again from
page one.

The shipped page includes the table's template rather than calling
`{% render_table %}`, which the package does not load, so a `TemplateColumn`
renders without the page's context, and a `{% csrf_token %}` in one renders
nothing. A form posting from a column belongs on a template of the project's
own that renders the table with `{% render_table table %}`.

## A file

A `RETRIEVE` spec whose presenter is the kernel's `FilePresenter` is a
download rather than a page: the row it finds is presented through the
presenter, and the answer is the file, a `FileResponse` of its bytes or file
object, or a `StreamingHttpResponse` for an iterable of bytes, with the
presenter's content type and `Content-Length` wherever the size is known.

```python
invoice_pdf = SelectorSpec(
    kind=SelectorKind.RETRIEVE,
    selector=invoice_by_pk,
    reads=Parameters.of(Parameter("pk", "integer", required=True)),
    presenter=FilePresenter(
        "application/pdf",
        filename=lambda invoice: f"invoice-{invoice.pk}.pdf",
        render=render_invoice_pdf,
    ),
)

path(
    "invoices/<int:pk>/pdf/",
    SpecSelectorView.as_view(spec=invoice_pdf, route_kwargs=("pk",)),
)
```

`Content-Disposition` is `attachment`, naming the file, quoted by RFC 5987
for a name outside ASCII; `as_attachment = False` answers `inline`, so a
browser shows a PDF in place. An htmx request is answered the file too. The
admission, the route and every refusal are the page's as for any other read;
an `allow_none` spec that finds nothing renders the page with no row, and no
display is asked of a spec whose Output is a file.

`as_view()` refuses a file presented by a `LIST` spec, through the kernel's
`file_output`: a list of files has no answer on any transport.

## An htmx request

An htmx request is answered with the results alone, `spec_selector_fragment.html`
by default or the template's `spec-results` partial, as the form pages answer
with their form ([an htmx request](pages.md#an-htmx-request)). A refusal is
the fragment at 200, since htmx swaps no 4xx by default, and every response
carries `Vary: HX-Request`. The shipped page wraps its results in
`<div id="spec-results">` and adds no `hx-` attribute of its own; a live
search is the project's:

```django
<form method="get" hx-get="" hx-target="#spec-results" hx-trigger="input changed delay:300ms">
  {{ filter.form }}
</form>
```

## How many queries a page costs

A list page costs the same number of queries whatever its size: the
`COUNT`, the page of rows with every row's affordance flags annotated on it,
and whatever the template asks of its own - in the example, the author
filter's choices. The example's tests hold three queries for both its pages
at three books and at thirty. A query per row is the template's, from a
relation the selector does not join, which is why the example's `books()`
selects the author the table shows.

## One read, chosen by who is asking

As on the form pages ([one operation, chosen by who is
asking](pages.md#one-operation-chosen-by-who-is-asking)): `specs` names every
read the route may serve, `spec` the default among them, and an override of
`served_spec()` chooses one per request. `as_view()` checks every candidate
as it checks `spec` - its kind, its route, paging, table and rows' display -
and a `served_spec()` answering any other read is refused when the request is
served.

## Server arguments, seeds and route values

As on every page: `get_principal` answers [whom the page is served
to](impersonation.md), a route's captured values are arguments, `pool_seeds` and
`get_pool_seeds` add to the call's seeds, and `server_arguments` fills a
parameter from the server's side, outranking a value the query string sends
([the request](pages.md)). The seeds the spec's checks name are resolved once
for the request, before the class-level check, and dispatch runs on them, so
that check, the check dispatch asks of the rows and the selector see one
value of each.
