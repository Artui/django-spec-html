# Serving over HTTP

`django_spec_html.http` serves an operation from a Django view with
nothing between the request and [`dispatch`](https://artui.github.io/django-service-specs/dispatching/): no API
framework, no serializer, no router. A view reads the principal and the
arguments off the request, dispatches, and answers the result or the refusal
as JSON.

```python
from django_spec_html import AsyncSpecView, SpecView, adispatch_request, dispatch_request
```

It is the plumbing, not the pages: a view here answers JSON to a script or a
`fetch()`. A page a person reads, such as a spec's own form
rendered and re-rendered with its refusal, is a [page view](pages.md). The pieces
the entry points are built from are public so that such a view reads a request
by the same rules: [`request_principal`](#the-principal),
[`route_arguments`](#the-route-on-its-own) and
[`add_argument_errors`](#a-refusal-placed-on-a-form).

The examples on this page serve two specs, a list of the principal's notes
and a rename of one, declared as any spec is:

```python
--8<--
docs/examples/http.py:specs
--8<--
```

## A function view

[`dispatch_request`][django_spec_html.http.dispatch_request.dispatch_request]
is the whole of what a hand-written view calls:

```python
--8<--
docs/examples/http.py:function_view
--8<--
```

The route's `pk` is passed as `url_kwargs` and is an argument beside the body's
`title`. It is merged last, so a body naming another `pk` cannot move the view
off note `pk`.

It reads the principal and the arguments, dispatches with the `grant`,
`pool_seeds` and `unknown_arguments` it is given, and answers. The
`route_kwargs` and `server_arguments` it also takes are
[the route's kwargs a spec does not read](#kwargs-a-spec-does-not-read) and
[the values the server answers for](#what-the-request-carries). The call's
context holds `request`, the request it was handed, and `view`, which is the
`view=` a host's own view passes as itself and `None` where it passes nothing,
so a spec callable naming either is handed it
([what the request carries](#what-the-request-carries)). `SpecView` and
`AsyncSpecView` pass themselves. The spec's parameters are read with that same
dict, so a Validator whose `parameters` declares `call_context` declares to
the request's reader what it declares to dispatch. The kernel's own helpers
called around the read take that dict too: `apply_server_arguments` checks
each bound value against what the spec declares to this call, so a value that
declaration refuses is the host's `ImproperlyConfigured`, and the asked-input
check lets a service ask for a key the spec declares to this call alone. The
views' `as_view()` checks run with no request: the check of `route_kwargs`
reads the parameters under a context stamped `"html"` and holding nothing else,
and the check of `server_arguments` reads them with no context.

The answer:

- **A not-found result** is 404, `{"detail": "Not found."}`.
- **A success** is the presented value, bare, with no envelope around it. The
  status is the caller's `success_status`, or else 204 for a service with
  nothing to present and 200 for everything else. A 204 has no body. A service
  with nothing to present at any other status the caller names answers an
  empty body with no `Content-Type`, at that status. djangorestframework-services
  answers the same, except that where an output selector ran and found nothing
  it answers 204 whatever the caller named. Here the status stays the caller's:
  the caller named it, and an empty re-read already has a meaning, the value
  `None`. A read whose value is `None` (an `allow_none`
  retrieve that found nothing) answers `null`, since `None` is its value.
- **A file** is the download, where the spec presents its result through the
  kernel's `FilePresenter`: a `FileResponse` of the bytes or the file object,
  or a `StreamingHttpResponse` for an iterable of bytes, with the presented
  `content_type`, `Content-Disposition: attachment` naming the file (RFC 5987
  quoted for a name outside ASCII), and `Content-Length` wherever the size is
  known. The status is the caller's `success_status`, or 200. `as_view()`
  refuses a spec the kernel's `file_output` refuses: a file presented by a
  `LIST` selector spec, or by one declaring `many`, `returns_many` or
  rendered `affordances`, since a list of files has no answer.
- **A refusal of either family** is
  [`error_response`](#refusals)'s answer. Anything else propagates, a
  configuration error included: it is wrong for every caller, so it belongs to
  the host's error handling rather than to one client's response.

[`adispatch_request`][django_spec_html.http.adispatch_request.adispatch_request]
does the same from an async view, through `adispatch` and `apresent`. It reads
the request in an executor hop of its own, because touching `request.user` is
a session query and Django refuses one on the event loop. A refusal asking for
input is checked against the spec's parameters in a hop of its own too, because
a Validator's `parameters` may query to declare what it takes.

## The class form

[`SpecView`][django_spec_html.http.spec_view.SpecView] is one spec as a
view, and every attribute can be passed to `as_view()` or set on a subclass:
`spec`, `specs`, `success_status`, `unknown_arguments`, `pool_seeds`, `methods`,
`route_kwargs` and `server_arguments`. Of the methods a subclass may override,
`get_principal(request)` answers [whom the call runs as](#the-principal),
`get_pool_seeds(request)` and `get_server_arguments(request)` are
[what the request carries](#what-the-request-carries) to the call, and
`served_spec()` chooses among `specs`.

```python
--8<--
docs/examples/http.py:urls
--8<--
```

**The methods follow the spec.** A `SelectorSpec` answers GET and HEAD, a
`ServiceSpec` POST. `methods` replaces that with the ones it names, from GET,
HEAD, POST, PUT, PATCH and DELETE, in either case. Any other method is Django's
own 405, with an `Allow` header listing exactly the methods served, and
OPTIONS is Django's own answer.

`as_view()` checks the configuration when the view is built, so a view with
no spec, one naming a method it cannot serve, an `async def` hook,
`route_kwargs` naming a parameter the spec does not declare, or a binding that
cannot mean what it says, fails when the URLconf is imported rather than on
its first request. What only a request can show is checked on each request:
the route, under [kwargs a spec does not read](#kwargs-a-spec-does-not-read),
and the hooks' answers, under [what the request carries](#what-the-request-carries). The `spec` may be a declaration of
another library's, a
[`SpecSource`][django_service_specs.specs.spec_source.SpecSource]: it is
compiled there too, a declaration that does not compile is refused there, and
its methods follow the spec it compiles to.

[`AsyncSpecView`][django_spec_html.http.async_spec_view.AsyncSpecView] is
the same view with every handler async, through `adispatch_request`. Django
serves a class async only when all of its handlers are, which is why it is a
class of its own rather than a setting.

**One route may serve one of several specs**, chosen per request: `specs`
names every candidate, `spec` the default among them, and an override of
`served_spec()` chooses, as on the
[pages](pages.md#one-operation-chosen-by-who-is-asking). `as_view()` checks
every candidate as it checks `spec`, and refuses one served on other methods
than `spec`, since a route answers one set; a `served_spec()` answering any
other spec is refused when the request is served. `AsyncSpecView` runs
`served_spec()` in the executor hop its other hooks run in.

## Arguments

[`request_arguments`][django_spec_html.http.request_arguments.request_arguments]
reads them, by method and body:

| Request | Read from | Coerced |
| --- | --- | --- |
| GET, HEAD | the query string | yes, with `coerce_flat` |
| any other method, `application/json` body | the body, which must be an object | no |
| any other method, form or multipart body | the form fields, and a multipart body's uploads | yes, with `coerce_flat` |
| any other method, no body | nothing | - |
| any other method, any other body | refused, 415 | - |

**A flat source is read by the declaration.** An `array` parameter takes every
value its key was sent with (`?ids=1&ids=2`), and anything else takes the last.
An array of numbers, integers, booleans or decimal strings also reads a value
holding commas as its elements, `?ids=1,2` as `[1, 2]` with the space around
each part trimmed: a comma cannot be part of such a value, and it is the
spelling a django-filter CSV filter advertises. A decimal element stays the
string it spells, so `?pks=1,2` is `["1", "2"]`, every digit kept. Repeated keys and commas may mix, and an empty part
(`?ids=1,,2`) is refused at its index as any malformed element is. A list
longer than the array takes - its `max_length`, or 1000 by the
`SERVICE_SPECS_MAX_ARRAY_LENGTH` setting, which is the kernel's and keeps its
name - is refused whole at its name, a 400
rather than the 500 a database answers past its variable limit, and is never
split further than one element past it: see
[how long a list may be](https://artui.github.io/django-service-specs/arguments/#how-long-a-list-may-be). An array
of strings is split the same way when it declares choices and none of them
holds a comma, as a django-filter `OrderingFilter`'s do: every element must be
a choice, so `?o=title,-pk` can only be `["title", "-pk"]`. An array of
strings with no choices, or with a choice holding a comma, is never split,
since a comma can be part of a string, and an array declaring no `items` is
not either.
A blank value is absent unless `""` is one the parameter can take: a plain
string can, and a number, a boolean, a date, a decimal, or a string whose
`choices` leave the blank out cannot. A flat wire has no other spelling of
"left blank", and an empty `?count=` or `?since=` from a filter form is not a
refusal to count or a malformed date. Django's `csrfmiddlewaretoken` is never an argument. Then
[`coerce_flat`](https://artui.github.io/django-service-specs/arguments/#flat-transports) types the strings, and leaves an
undeclared key for the closed argument set to refuse under the caller's policy.

**A JSON body is read as it is.** Its values are not coerced here: a `"5"`
sent for an integer is the shape check's to read, and it reads it as 5, as it
reads one from any caller (see [the shape check](https://artui.github.io/django-service-specs/arguments/#the-shape-check)).
A body that does not parse, or is not an object, is refused as
`InvalidArguments` under `non_field_errors`. An empty body is no arguments.

**A body in any other format is refused** as
[`UnsupportedMediaType`][django_spec_html.http.unsupported_media_type.UnsupportedMediaType],
answered 415, rather than read as no arguments: a PATCH sent as `text/plain`
or `application/merge-patch+json` to an operation whose parameters are all
optional would otherwise run with nothing and answer success. A request with
no body carries no arguments whatever its `Content-Type` says, so a
`fetch(url, {method: "POST"})` for an operation its route names is served.

Django parses a form body into `request.POST` for POST alone, so a PUT, PATCH
or DELETE form is parsed here the same way rather than arriving empty. **An
upload is an argument**, under the name its part carries, as each field is:
the upload itself, Django's `UploadedFile`, for a parameter of type `file`,
every upload under the name for an array, and the last of repeated ones for
anything else. It replaces a field of the same name, since a browser sends a
file input only as a file. A POST's uploads are Django's own `request.FILES`;
those in a PUT, PATCH or DELETE body are parsed here with its fields, by
Django's own parser from the request's stream, so a file part is streamed to
the upload handlers and `DATA_UPLOAD_MAX_MEMORY_SIZE` bounds the fields alone,
as it does for a POST. Like a POST, such a body is gone once parsed: reading
`request.body` afterwards, or calling `request_arguments` on the request a
second time, raises Django's `RawPostDataException`. The entry points here
read the arguments once, so this reaches only code that reads the body after
the view - a middleware, an audit log, an error reporter. Reading
`request.body` before the view keeps the body, and the arguments are then
parsed from it as often as they are asked for; that read is a whole-body
read, so `DATA_UPLOAD_MAX_MEMORY_SIZE` bounds the whole body again, uploads
included, and a larger one raises `RequestDataTooBig`. An
upload under a name the spec does not declare reaches the closed argument set
like any undeclared field, and is refused under `REJECT`; a file input left
empty is no upload, so it is absent. Only a multipart body carries one.
An optional file's [clear checkbox](https://artui.github.io/django-service-specs/forms/#clearing-a-file) is a field of
the same body, `attachment-clear=true`, and is read as every flat `boolean`
is: `true`, `false`, `1` or `0`. A checkbox with no `value` attribute posts
`on`, which is refused, so a page posting to a `SpecView` gives it
`value="true"`.

### The URL kwargs

**The URL kwargs are arguments too**, merged by the kernel's
[`merge_sources`][django_service_specs.sources.merge_sources.merge_sources].
The route names the resource: a client-supplied value must not move the
route's scope, so a POST to `/notes/4/rename/` whose body says `"pk": 9` is
refused as `ConflictingArguments`, a 400 naming `pk`. A body repeating the
route's value (`"pk": 4`, or `"4"` where the parameter is an integer) agrees
and is no clash. A path segment with no converter arrives as a string and goes
through `coerce_flat` like a query value. A kwarg the spec declares is an
argument.

**A kwarg named like a field of the spec's Validator is the caller's, and no
argument.** A capture holds the URL converter's `to_python()` value, and a
field reads what the caller sent, so the two cannot share one: a hashids
converter turns `k42` into `42`, and a form field reading the hashed
spelling would refuse the `42`. So under `<hashed:id>/` a field `id` is the
one the body sent, and the capture is left out of the arguments, by the
kernel's [`route_captures`][django_service_specs.specs.route_captures.route_captures]
rule. A target selector wanting the capture reads `view.kwargs` through its
`kwargs` provider. If the
spec needs the route's value as an argument, declare it as a read under a
name no field takes, or rename the capture onto one with `route_kwargs`. No
rename makes a URL value a field's: a `route_kwargs` mapping or allow-list
naming a field is refused by `as_view()`, with the kernel's message.

A route capturing a kwarg its spec
does not declare is no error: the kwarg is no argument, and stays on
`view.kwargs` for a provider to read, as an `include()` prefix's captures do.
A route capturing a name the server fills (`server_arguments`) is refused with
the kernel's
[`check_sources`][django_service_specs.sources.check_sources.check_sources], as
`ImproperlyConfigured`, on every request: the route is the host's, and may not
contradict the host's own binding.

**Where an argument comes from** is the kernel's rule, and the JSON views run the kernel's own
conformance table, [`SOURCE_CASES`][django_service_specs.sources.source_cases.SOURCE_CASES],
against `request_arguments` on the query, a form and a JSON body alike: a capture and a value
sent agree or are refused, an undeclared capture is no argument, and a name the server fills is
never the caller's.

### Kwargs a spec does not read

An `include()` prefix such as `teams/<team>/` reaches every view under it,
including one whose spec reads no `team`. `route_kwargs` on either JSON view
and on [the page](pages.md), or on `dispatch_request` and `request_arguments`, says which kwargs fill which
parameters:

- **`None`**, the default, is the rule above.
- **A mapping** from a captured name to the parameter it fills, or to `None`
  to drop it: `{"note": "pk", "team": None}`. A kwarg the mapping does not
  mention is read by the rule above.
- **A tuple of names** is an allow-list: each passes under its own name, and
  every other kwarg is dropped.

Each refusal is `ImproperlyConfigured`. On a view,
`as_view()` refuses a bare string (a `TypeError`), and a target or an allowed
name the spec does not declare, when the URLconf is imported. Two kwargs
filling one parameter are refused on the request that captures both, since a
view mounted on two routes may capture one on each. A route kwarg is never one
of the server's values, whatever it fills: the client's URL chose it, so a
malformed one is the client's 400. **Nor may it fill a name the server answers
for**: the route is the host's, so a route contradicting the host's own
binding is refused, by `as_view()` where `route_kwargs` names the parameter
and on the request where the route captures it, pointing at
`route_kwargs={name: None}`, which drops it explicitly.

### The route on its own

[`route_arguments`][django_spec_html.http.route_arguments.route_arguments]
is that rule on its own, for a view that reads the rest of its arguments some
other way, such as through a bound form's widgets. It returns the kwargs as a
plain, uncoerced copy, or raises `ImproperlyConfigured` naming every one the
spec does not declare, so the caller merges it last and types it in the same
call as everything else, and one refusal carries every problem:

```python
--8<--
docs/examples/http.py:route_arguments
--8<--
```

Merging the route last is what makes it win a clash with a posted read of the
same name, and the one `coerce_flat` call types both. A capture named like a
field is not in what it returns, so the field keeps the posted value.

## The principal

The principal is `request.user`, **anonymous included**: the spec's permission
check is what decides whether anonymous may act, so it is handed the anonymous
user rather than being pre-empted.

**A deactivated account is refused**, as `PrincipalUnavailable` (403), before
anything else is read. Django's `ModelBackend` never logs one in, but
`AllowAllUsersModelBackend` and a project's own backend may, and a deactivated
principal never acts, on HTTP or off it. `dispatch` refuses one by the same
rule, so a hand-written view handing `request.user` to it is covered too; the
entry points refuse first so that the request is never read.

[`request_principal`][django_spec_html.http.request_principal.request_principal]
is that reading, public, so a host's own view refuses by the same rule and
before it reads anything else. It raises `PrincipalUnavailable` for a
deactivated account and returns `request.user` otherwise. Reading
`request.user` is a session query, so an async view calls it off the event
loop, as `adispatch_request` does.

**A host may name another principal**: an `Impersonating`, a support agent
logged in as a customer, or an `ActingFor`, an agent acting for a person. The
views and [the pages](pages.md) ask `get_principal(request)`, which answers
`request.user` unless overridden, and `dispatch_request`,
`adispatch_request` and `request_principal` take it as `principal=`. The rule
on deactivated accounts holds for every person it names. An impersonation's
subject becomes `request.user`; [impersonation](impersonation.md) has the
whole of it.

## What the request carries

Two hooks on both JSON views, and on [the page](pages.md), read the request
before dispatch, each defaulting to the attribute of its name. Django builds one view instance per request, so
either may read `self.kwargs` too:

```python
--8<--
docs/examples/http.py:request
--8<--
```

Every route under the `teams/<team>/` prefix captures `team`, which the spec
does not read as an argument: `route_kwargs = {"team": None}` drops it from the
route's arguments, while
`get_pool_seeds` hands it to the call as a seed. The server chooses the order,
so a client's `?ordering=` is dropped. It is declared, so `as_view()` checks
the name when the URLconf is imported, and `get_server_arguments` varies the
value per request while the name stays the declared one.

- **`get_pool_seeds(request)`** answers the seeds the call is resolved
  with, so a tenant, a locale or a team the request carries reaches a
  permission check, a selector or a Validator. **Seed what the request
  carries, never the request itself.** No `request` seed is registered,
  and none is needed to reach one: a spec callable naming `request` or
  `view` - a seed's resolver, a selector, a permission check, an affordance
  condition, a `form_kwargs`, the service - is handed this request, and
  the view serving it, read off the call's context. On a reader with no
  request, which is MCP, the agent tools, the CLI and a task, the same
  callable is handed `None`, so a spec reading `request.team` is written for
  one transport. A spec reading `team` is one definition every transport
  can seed, and the request reaches a callable with no hook at all:

  ```python
  --8<--
  docs/examples/http.py:call_context
  --8<--
  ```

  Neither name is the caller's: a Validator whose top-level field is named
  `request` or `view` is refused as `ImproperlyConfigured` when a request
  reaches it, on the pages too, so rename the field. A field of a `many`
  spec's row may have either name.

- **`get_server_arguments(request)`** answers the kernel's
  [`ServerArguments`][django_service_specs.types.server_arguments.ServerArguments]:
  values the server answers for, which outrank whatever the client sent,
  and names it withholds, which are dropped. A client's
  value for a name it was never offered is never refused, however malformed:
  `?ordering=sideways` here, or `?pk=abc` for a bound integer, which is
  dropped before the query string is coerced. The declared
  `server_arguments` is checked by the kernel's `check_server_arguments` at
  `as_view()`, against the declared `pool_seeds`; the hook may vary the
  values per request, and each is checked on every call, but it binds and
  withholds the declared names exactly, or the request raises
  `ImproperlyConfigured`, since the check at `as_view()` never saw any
  other. A withheld name may be the path of a field inside a parameter, such
  as `items.secret` in each row of a `many` spec, and a JSON body's value there
  is dropped. **A seed `get_pool_seeds` adds under a name the binding binds or
  withholds, or around a path it withholds, is refused the same way**: declared in `pool_seeds`, the
  `as_view()` check would have refused the binding with it.

Both hooks are plain `def`, and `as_view()` refuses an `async def` one:
neither is awaited. `AsyncSpecView` runs both in an executor hop of their
own, so one reading `request.user` or a model never queries on the event
loop. A host's
own view passes the same values to `dispatch_request` as `pool_seeds=` and
`server_arguments=`, and calls `check_server_arguments` once, when it is
built.

### What a callable reads about the transport

**Every context this package builds carries `"html"` under the kernel's
`TRANSPORT_KEY`**, and `HTML_TRANSPORT`, exported from the package root, is
that plain string. The JSON views, `dispatch_request`, `adispatch_request`,
the pages and the admin's offer of an action all build their context through
the kernel's `build_call_context`, which writes the stamp last, so one call
reads one value in every stage: the spec's parameters, the checks, the
affordances, the form's keywords, the service and the presenter, and what asks
the same callables ahead of the call (a list page's rows, the admin's offer of
an action). A callable reads it with the kernel's `call_transport`, whose
`None` is a call no transport made:

```python
--8<--
docs/examples/http.py:transport
--8<--
```

The selector answers only where the stamp is this package's. Another transport
stamps its own name, and a caller that built no context stamps none, so
`call_transport` answers `None` there and the selector finds nothing.

The `as_view()` check of `route_kwargs` reads a spec's declaration under a
context stamped `"html"` with no request, so `call_transport` is `"html"` there
as on every request, and a declaration reading the stamp alone answers both
alike; the check of `server_arguments` reads it with no context at all, so
`call_transport` is `None` there
([what the request carries](#what-the-request-carries)).

The context also holds `format` and `action`, both `None` here: this package
has neither. They are no call seeds, so a callable naming either is handed
nothing from the context, as before; one reading `call_context` finds them as
`None` where it found no key. **The value has no seam on this package.** What a host
chooses is `view=`, which `dispatch_request` and `adispatch_request` take (a
page passes itself), beside the request it reads; `get_pool_seeds` and
`get_server_arguments` add seeds and bound values, never an entry of the
context. A host that wants another value builds its own context through the
kernel's [`build_call_context`](https://artui.github.io/django-service-specs/dispatching/)
and calls the kernel's `dispatch`.

## Refusals

[`error_response`][django_spec_html.http.error_response.error_response]
answers both [families](https://artui.github.io/django-service-specs/arguments/#two-families-of-error), with the statuses
djangorestframework-services uses. Two bodies differ from its answer. A
service's string or list detail, which DRF answers as a bare list and this as
a field map under `non_field_errors`, so every 400 here has one shape. And an
`AdditionalInputRequired` schema, which DRF reads as an error detail and so
writes with every value a string (`"minimum": "1"`), and this writes as the
JSON Schema it is:

| Refusal | Status | Body |
| --- | --- | --- |
| `InvalidArguments`, `ConflictingArguments` | 400 | the error tree |
| `ServiceValidationError` | 400 | its detail, as a field map |
| `PermissionCheckDenied`, `NotPermitted`, `PrincipalUnavailable` | 403 | `{"detail": message}` |
| `ContextRowNotFound` | 404 | `{"detail": message}` |
| `ServiceNotFound` | 404 | `{"detail": message}` |
| `ActionUnavailable` | 409 | `{"detail": message, "code": code}` |
| `ServiceConflict` | 409 | `{"detail": message}` |
| `AdditionalInputRequired`, with a schema | 422 | `{"detail": message, "schema": schema}` |
| `ServiceError` | 422 | `{"detail": message}` |
| `UnsupportedMediaType` | 415 | `{"detail": message}` |
| `DispatchError` | 400 | `{"detail": message}` |

A row is read top to bottom and the first match answers, so a subclass is
matched before its base. **Every 400 body is a field map**: a
`ServiceValidationError`'s string or list detail goes under
`non_field_errors`, where a message about the input as a whole sits in the
tree too, and the tree's integer row keys are strings on the wire. Messages
render in the active language, lazy ones included.

**A schema no route could hear answered is not a 422.** `dispatch_request` and
`adispatch_request` pass an `AdditionalInputRequired` schema through
[`check_requested_input`][django_service_specs.dispatch.check_requested_input.check_requested_input]
before writing it: a schema naming a key the spec does not declare, a key the
server fills, or a shape an MCP elicitation form cannot render, raises
`ImproperlyConfigured` naming the key, as it does on every other route. The
seeds the check reads are the request's own, so a seed `get_pool_seeds(request)`
supplies counts as the server's, as it does to dispatch. `error_response` alone has no spec in
hand and writes whatever it is given.

**Never 401.** A session has no challenge to answer, and a 401 tells a client
to start an authentication flow it has no way to finish. An anonymous caller
a permission check refuses is a 403, like any other refused principal.

## CSRF

**CSRF is the host's middleware**, as it is for any Django view. Nothing in the
package is exempted: a POST from a session-authenticated browser carries the
token, in the `X-CSRFToken` header for a `fetch()` or in the form for an HTML
form, and `CsrfViewMiddleware` refuses one that does not. A route that needs no
token is the host's decision, and one line:

```python
--8<--
docs/examples/http.py:csrf
--8<--
```

## A refusal, placed on a form

[`add_argument_errors`][django_spec_html.http.add_argument_errors.add_argument_errors]
places a refusal on a host's own bound form, for a page that re-renders the
form it posted with what dispatch refused. It uses Django's public
`form.add_error`, beside whatever errors the form carries:

- **A key naming one of the form's fields** puts its messages on that field.
- `non_field_errors`, and Django's own `"__all__"`, go to the form's non-field
  errors.
- **Any other key** - a URL kwarg such as `pk`, or a key a service chose -
  goes to the non-field errors prefixed with its path: `"pk: Enter a whole
  number."`. A nested tree is flattened with its path joined by dots,
  `"books.1.title: This field is required."`, since a form is flat. Below a
  field the path is an array's element index, which means nothing to a
  person reading one control, so it is dropped there.
- **Never a duplicate.** A message the form already carries at the same place
  is not added again. The form validating the same post says what the kernel
  says - a `FormValidator`'s refusal is the form's own errors, and the shape
  check spells its messages as Django's fields do - so without this most
  refusals would show twice.
- **A form not yet validated is validated first**, as reading `form.errors`
  would, so its own errors are the ones compared against, but with the guards
  a `FormValidator`'s form is validated with. Its own validation would hand
  the database driver a number no integer column holds - a model choice
  field's key, a `ModelForm`'s integer - which SQLite's refuses with
  `OverflowError`. Such a key is refused as `invalid_choice` and such an
  integer as `max_value` or `min_value`, in the words a `FormValidator`
  refuses them with, so the refusal of one is placed once. A form already
  validated is compared as it stands.
