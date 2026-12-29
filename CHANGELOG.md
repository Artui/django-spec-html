# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.23.0] — 2026-12-29

### Changed
- **Floors `django-service-specs>=0.53.0`** (was 0.50.0), and the lock pins 0.53.0. From it
  `ServerArguments.withheld` takes the path of a field inside a parameter, such as
  `items.secret` in each row of a `many` spec, on every view here that takes
  `server_arguments`. Below it `as_view()` refused such a path. Nothing else is owed.
- **`SpecFormSetView` leaves a withheld row field out of its forms**: every row's, the formset's
  `empty_form` and the row an htmx add answers, whether the rows come from the Validator's
  form, its `formset_class`, a model formset or `form_class`. A posted value is never read, so
  a malformed one refuses nothing. A refused row is still validated with the field, left blank, so
  a required one is not in the `cleaned_data` its form's `clean()` reads, as on `SpecFormView`:
  read it with `.get()`. A refusal naming the field is a non-field error of its form.
  `SpecFormView` still shows a withheld field disabled and empty.
- **A row form may leave out a required row parameter the server withholds**, which the kernel
  allows where the parameter declares a default.
- **`SpecFormSetView` refuses a binding that withholds the key of the set it edits**, with
  `ImproperlyConfigured`: at `as_view()` for a model formset, and when the set is first built for
  a `form_class`. Without the key no row could be told from a new one.
- **A seed `get_pool_seeds` adds around a withheld path is refused**, as one under a withheld name
  is, on every view.

## [0.22.0] — 2026-12-22

### Added
- **`get_principal(request)` on the four pages, `SpecView` and `AsyncSpecView`** answers whom a
  request runs as, `request.user` unless a subclass or `as_view(get_principal=...)` says
  otherwise. It may answer a user, the kernel's `ActingFor`, or its `Impersonating`, a support
  agent logged in as a customer. Once the project's policy allows it, an impersonation's subject is
  `request.user`, and from Django 5.0 what `request.auser()` answers, from the end of the view's
  `setup()`; the other two leave `request.user` alone. `handed_principal(request)` is the answer,
  for a second call of the view's own. It is asked once per request, may refuse with `NotPermitted` or
  `PrincipalUnavailable` (403), and a deactivated account it names is refused. A view that does
  not override it is unchanged. The kernel refuses every impersonation until
  `SERVICE_SPECS_IMPERSONATION_POLICY` names a policy.
- **`impersonator` in a page's template context**, the person really there, on an impersonated
  page only. This package ships no banner, page or session key: the new Impersonation page of the
  docs shows a host's own.
- **`principal=` on `dispatch_request`, `adispatch_request` and `request_principal`**, for a view
  of a project's own.
- **A page whose spec sets `allow_impersonation=False` refuses an impersonation before it shows
  its form or asks for its scope**, on GET and on POST, and an `actions` page disables the button
  of an action that refuses one.

### Changed
- **Floors `django-service-specs>=0.50.0`** (was 0.49.0), and the lock pins 0.50.0. Its reserved
  name `impersonator` reaches a project's specs: a parameter of that name is refused with
  `ImproperlyConfigured` by `as_view()`, a Validator's top-level field when a request reaches the
  spec, and a seed with `ValueError` where the `PoolSeeds` is built. To migrate, rename it, and the key callers send. Nothing else is owed.
- **`SpecActionsMixin` refuses `get_principal` in `page_kwargs`**: an admin action runs as the
  staff member who signed in, whose permissions and rows the admin's scope reads.

### Removed
- **Python 3.10.** `requires-python` is `>=3.11`; Python 3.10 reached its end of life in
  October 2026. 0.21.0 is the last release that supports it, and pip keeps an install on 3.10
  there. No supported Django version is dropped.

## [0.21.0] — 2026-12-22

### Changed
- **Floors `django-service-specs>=0.49.0`** (was 0.48.0), and the lock pins 0.49.0. An
  `ActingFor` principal, which that release adds, is not adopted here: the views and pages
  dispatch the request's own user.
- **A Validator with a top-level field named `request` or `view` is refused**, by the kernel's
  0.49.0 rule that a reserved name is never a caller's. `dispatch_request` and the JSON views,
  and `SpecFormView` on GET and POST, raise `ImproperlyConfigured` when a request reaches such
  a spec, where the field used to be read from the caller into `data`. To migrate, rename the
  field, and the key callers send or a typed `input_data` provider fills. A field of a
  `many` spec's row, so of a formset's form, may still have either name.

### Fixed
- **A refused POST on the formset page asks `build` and the class-level check once whatever the
  spec's `many_min_length`.** This withdraws the exception 0.20.0 stated, under which a
  `context_arguments` spec with a minimum of 1 or more, whose rows met it, was asked twice. The
  page now checks the scope with the kernel's `check_call(..., rows_pending=True)` on the spec
  itself, and hands `dispatch` the grant and the seeds it answers.
- **A formset POST whose scope names no row answers 404 whatever the spec's
  `many_min_length`.** With a minimum of 1 or more, and at least that many rows posted, it answered
  500, a `TypeError`.

## [0.20.0] — 2026-12-18

### Changed
- **Floors `django-service-specs>=0.48.0`** (was 0.41.0), and the lock pins 0.48.0. Kernel
  0.42.0 to 0.48.0 owe nothing else in code beyond what is listed here. The target display
  inherits 0.45.0: a hidden field inside a tuple of rows is no longer shown.
  `output_field_roles`, `kind` and `raw_values` are not used here.

- **A URL kwarg the spec does not declare is no argument, and no error.** It stays on
  `view.kwargs` for a provider to read, as the kernel's rule P5 says (`merge_sources`); the
  `ImproperlyConfigured` that `request_arguments` and `route_arguments` raised for one is gone,
  under every `unknown_arguments` policy and for a `route_kwargs` mapping's unnamed kwargs.
- **A value the request sends that differs from the route's is a 400.** A capture naming a
  parameter and the query, form or body naming it too must agree once each is read as the
  parameter's type (`"4"` and `4` agree for an integer), else `ConflictingArguments` answers
  400 naming the parameter, as rule P4 says. It used to be the route silently winning. The
  JSON views, the pages' scope against a route capture, and a selector page all answer it;
  a page's form fields are the Validator's, which a route never captures, so no form is
  refused by it. `ConflictingArguments` has a row of its own in the refusal map, beside
  `InvalidArguments`.
- **A route capturing a name the server fills is refused by the kernel's `check_sources`**
  on every request, with its message (`The route captures ['pk'], which the server fills`):
  the check replaces this package's own, and still reads the name a `route_kwargs`
  mapping fills.

### Fixed
- **A spec declaring `context_arguments` no longer breaks the admin's change page and
  changelist.** `SpecActionsMixin` asked the spec's check with no arguments to hand, which the
  kernel (0.44.0) answers with `TypeError` for a check reading the built context, so both pages
  answered 500. The admin now offers such a spec's action, and its page serves it (see Added).

### Added
- **`ContextRowNotFound` has a row of its own in the refusal map**, above `ServiceNotFound`:
  404, a denial, as before. Kernel 0.47.0 raises it, a subclass of `ServiceNotFound`, when
  a `ContextArguments` build finds no row; the answer on the wire is unchanged.
- **`SpecFormView`, `SpecConfirmView`, `SpecSelectorView` and `SpecFormSetView` serve a spec
  declaring `context_arguments`**, and the admin's object and bulk actions with them. A page asked
  with none of the scope renders the scope's own fields and runs no check or `build`; once it
  carries one (the posted form, or the query string on a GET), the page locates the row
  through the kernel's `resolve_target`, so its seeds reach the checks and the call and `build` is asked once per request,
  except that on the formset page a refused POST of a spec with `many_min_length` of 1 or more,
  whose rows meet it, asks it twice. The scope page is the page's own template, the admin's chrome or an htmx
  fragment, keeps the request's other fields, and goes by POST where the request posted; an
  array scope reads as comma-separated items; a selector's filter form carries the scope. The form page lists the scope's fields ahead of the
  spec's own, the confirmation page reposts the scope as hidden fields. A scope with no row
  answers 404 and a `build` that refuses answers as the kernel's refusal rows do; scope
  `build`'s lookup to the caller's own rows, so a row the caller cannot see answers as one
  that is not there. A route may capture a scope argument: the page then does not ask for
  it, and a scope the request sends that differs from the capture is a 400.
  The formset page takes one scope for the whole set, reposted as hidden fields beside its rows.

## [0.19.0] — 2026-12-09

### Fixed
- **A selector page's filter form holds only the filters declared to the page.** A
  `FilterSet` whose `filters_for_call` (kernel 0.41.0) leaves a filter out under the `html`
  stamp no longer renders a field for it, whose submit dispatch refused as unknown; a
  range filter's field goes with both its keys. The checks `as_view()` makes read the
  same declaration, through a call context stamped `html` with no request, save the
  kernel's `server_arguments` check, which reads none: a `table_order_by_field` or a
  `route_kwargs` entry (on the pages and the JSON views) naming a filter left off the page
  is refused, a paging key only such a filter declares is served, a `form_class` of
  `SpecFormView` or `SpecFormSetView` posting a field the Validator leaves off the page is
  refused as undeclared, and a `SpecAction` filling a target selector's filter left off
  the page is refused as a parameter the selector does not read.

### Changed
- **The kernel floor is `django-service-specs>=0.41.0`**, the release that declares a
  `FilterSet`'s filters per call.

## [0.18.0] — 2026-12-01

### Added
- **A selector page renders a spec's shapes as a GET form.** A spec declaring `shapes`
  gets `shape_form` in the context, and the shipped `spec_selector.html` renders it above
  the results: one input per shape, labelled by its name with its `help` beside it (a yes
  or no select for a boolean, a select for a scalar with `choices`, a text input per value
  otherwise), showing the value sent or the declared default, every other key the page
  read kept as a hidden input, page and filters among them. An array shape's blank values
  are dropped before the spec reads them, so an input left empty narrows nothing. The
  filter form keeps the shapes in turn. The shapes were already read from the query
  string, as every declared parameter is, and reach `PresentationContext.shapes` and a
  callable naming `shapes`; tests now hold that. `as_view()` refuses a shape a query
  string cannot spell: an object, or an array of anything but scalars.
- **`django_spec_html.W001`**, a system check warning tagged `urls` for each routed
  `SpecSelectorView` that labels its rows by a fallback field, naming the view, the spec
  and the field, with the hint to mark one `FieldMarking.label()`.

### Changed
- **A selector page whose Output marks no label field labels each row by its first
  `CONTENT` string field**, in declared order, never a `HANDLE` or `HIDDEN` one, so a spec
  written for another transport serves a list page as it stands. `as_view()` refused an
  Output marking none of its fields; it now refuses one only when it also holds no such
  string field, with the same message. An Output that marks fields but no label, and
  holds such a field, was shown by its `pairs` and is now shown by that field. A marked
  label, `table_class` and `display_rows = False` behave as before; the form pages'
  `display_target` is unchanged.

## [0.17.0] — 2026-12-01

### Added
- **One route serves one of several specs, chosen per request.** `as_view(specs=(...))`
  names every spec a route may serve, beside `spec`, which stays the default and must be
  among them; an override of `served_spec()` chooses one per request, by who is asking, on
  GET as on a post. `as_view()` checks every candidate as it checks `spec`, against the
  route's own `route_kwargs`, `server_arguments` and `pool_seeds`, each refusal naming it
  as `<View>.specs[i]`. `SpecFormView`, `SpecConfirmView`, `SpecFormSetView`,
  `SpecSelectorView`, `SpecView` and `AsyncSpecView` all take it; the JSON views refuse a
  candidate served on other methods than `spec`, and `AsyncSpecView` runs `served_spec()`
  in the executor hop its other hooks run in. `as_view()` refuses `specs` that is not a
  non-empty list or tuple, that does not hold `spec`, or that sits beside `actions`.

### Changed
- **Requires django-service-specs 0.39.0**, for `spoken_choices`.
- **A `served_spec()` answering a spec `as_view()` did not check is refused.** An override
  was the only way to serve several specs on one route, and nothing checked what it
  answered. It is now refused when the request is served, as `ImproperlyConfigured`,
  unless it answers `spec`, one of `specs` or, on an actions page, one of `actions`: name
  every spec it may answer in `specs`, or in `actions` on an actions page. A copy such as
  `dataclasses.replace(spec, ...)` is another spec, so it is refused too. `served_spec()`
  is asked once per request, and `as_view()` refuses an `async def` `served_spec`, which
  would answer a coroutine. A `SpecAction`'s `page_kwargs` refuses `specs` and
  `served_spec`, which the admin answers for.

### Fixed
- **A page speaks a choice as its display again on django-service-specs 0.39.0.** From that
  release the kernel's `project_payload` keeps a choice's stored value, which an agent sends
  back, so a fresh install's `target_display` and the selector page's rows showed
  `published` where they showed "Published". `displayed()` now hands the projected row to
  the kernel's `spoken_choices`, at every depth, before it drops the `HANDLE` fields.

## [0.16.0] — 2026-11-24

### Changed
- **A success answered with `HX-Refresh` sends no trigger.** With `success_refresh = True`
  the response carried `HX-Trigger: spec-succeeded`, or the page's own trigger, beside the
  refresh, though the reload replaces every listener that could handle it. It now carries
  `HX-Refresh: true` alone. `as_view()` no longer refuses a refresh with a trigger timed to
  `"swap"` or `"settle"`, since no timing is sent.
- **`as_view()` holds a `form_class` to the spec's string lengths and choices.** A
  `form_class` only renders, so a rule only the form states was never run: a form's
  `max_length=100` over a parameter with no length let a longer value through to the
  database. `SpecFormView` and `SpecFormSetView` now refuse a field whose string length
  (`max_length`, or `min_length` on a required field) or choices the spec's parameter does
  not hold: no `maxLength` or `minLength`, or a looser one, and choices that are not a
  subset of the form's. 0.15.0 accepted these forms; a spec as tight as the form, or
  tighter, still passes. Lengths nobody wrote count too: a `ModelForm` field over a
  `CharField` or `EmailField` column states the column's length, and a bare
  `forms.EmailField()` states 320, so their parameters need one. Tighten the spec with
  `Annotated[str, MaxLen(n)]` (or `MinLen`, `Len`) on a `DataclassValidator`, pydantic's
  `Field(max_length=n)`, or `json_schema_extra=string_lengths(max_length=n)` on a
  hand-built `Parameter`, which states `maxLength` and `minLength`. Numeric bounds are not
  compared, so a `PositiveIntegerField`'s `min_value=0` asks nothing of the spec. The check
  is the kernel's `constraints_not_held`.
- **Requires django-service-specs 0.38.0**, for `constraints_not_held`.

### Fixed
- **`SpecFormView.as_view()` counts a parameter an untyped provider fills.** A
  `form_class` that does not post a required parameter was refused unless a provider was
  annotated to fill it, so a spec whose `input_data(view, request)` or `kwargs` provider
  returns an unannotated mapping was refused at import though dispatch accepts its call.
  The check now reads the kernel's `provider_reached`, the set dispatch's shape check
  relaxes by, typed and untyped providers alike.

## [0.15.0] — 2026-11-24

### Changed
- **A route capture named like a field of the spec's Validator is no argument; the field
  is the caller's.** A capture holds the URL converter's `to_python()` value and a field
  reads what the caller sent, so writing one into the other broke every converter that
  changes the value: under `<hashed:id>/` with a form field `id`, a hashids converter's
  `42` reached the form as `"42"` and every post answered 400. The capture is now left out
  of the arguments, on the JSON views, `dispatch_request`, `adispatch_request`, every page
  and `request_arguments`, so the field keeps the value the body or the form posted, by
  the kernel's `route_captures` rule. Such a capture is no longer refused as undeclared,
  nor as filling a name `server_arguments` answers for, and a `route_kwargs={name: None}`
  written only to drop it can go. A target selector wanting the capture reads
  `view.kwargs` through its `kwargs` provider. On a `many` spec
  a capture named like a row's field is dropped the same way, where it was refused as
  undeclared, and a capture under the list's own name is refused with the kernel's
  message, where it was an argument.
- **`route_kwargs` may not fill a Validator field.** A mapping renaming a capture onto a
  field, or an allow-list naming one, is refused when the URLconf is imported, with the
  kernel's message naming the capture and the field. A `form_class` page whose form does
  not post a required field is refused by `as_view()` whatever `route_kwargs` says, since
  the route can no longer fill it. On a `many` spec, a mapping or an allow-list filling
  the list is refused there too, naming each capture, where it was refused only when a
  request came, under the list's name.
- **`route_arguments(spec, url_kwargs, ...)` and `request_arguments(request, spec, ...)`
  take the spec where they took its parameters**, and a `call_context=` keyword reaching
  its parameters and its Validator, since the split needs the Validator's fields. A
  host's view writes `route_arguments(spec, url_kwargs)` where it wrote
  `route_arguments(spec.parameters(), url_kwargs)`.
- **Requires django-service-specs 0.36.0**, for `route_captures`.

**Migration.** A spec that read a capture through a field of the same name now sees the
posted value, or none. If the form needed the route's value, declare the capture as a
read under a name no field takes, or rename it onto one with
`route_kwargs={"id": "note"}`, and read it there; a target selector reads it through
its `kwargs` provider. Where the form must not send the field at all, drop it from the
form.

### Fixed
- **A form field a schema rule declares a string posts through the page.** The page read
  an `IntegerField` subclass through its `to_python()` whatever its parameter said, so a
  hashids field the kernel's `JsonSchemaRegistry` declares a `string` reached the shape
  check as an integer and was refused, `Expected a string`. A field whose parameter is a
  plain string now keeps the spelling it was posted in, for the form to read, on the form
  page and on each row of the formset page.

## [0.14.0] — 2026-11-17

### Added
- **A row links to the page its action is served at.** The `spec_link` tag,
  `{% spec_link row "rename" %}`, renders the URL of the view serving a row's
  affordance: `SpecSelectorView.link_routes`, a kernel `SpecRegistry` naming
  each operation by its URL pattern name, gives the name, and the kernel's
  `row_links` binds the row's values for the link's required reads to the
  kwargs it is reversed with, at render; an optional read stays out of the
  URL. A row's links are read once however many tags ask, and an application
  namespace resolves to the request's `current_app`, as `{% url %}` resolves
  it. With `as link`, the link carries `url`, `available`, and the `code` and
  `reason` of an unavailable one, as `unavailable` answers them. What cannot
  be resolved raises `TemplateSyntaxError` at render, naming the link: a page
  with no `link_routes`, a row missing the field a required read binds to, an
  operation it does not name or names twice, and a pattern `reverse` cannot
  fill with exactly the required reads, none included, as when a `kwargs`
  provider may fill every read. `as_view()` refuses `link_routes` that
  is not a `SpecRegistry`.

### Changed
- **The kernel floor is `django-service-specs>=0.34.1`**, the release whose
  `row_links` names each link's `required` reads.

## [0.13.0] — 2026-11-14

### Added
- **An admin action over any Validator renders a form.** A `SpecAction` whose
  `page_kwargs` carry a `form_class` is served by the admin's form page
  whatever its spec's Validator, such as a `DataclassValidator` or a
  `PydanticValidator`, and every `form_class` check of `SpecFormView.as_view()`
  applies when the admin is registered. Without `form_class` a spec with a
  Validator other than a `FormValidator` is refused as before.
- **A formset page over any Validator.** `SpecFormSetView.form_class` names
  the row form a `many` spec's page renders when its Validator is not a
  `FormValidator`, built by `formset_factory` and `get_form_kwargs()`, as the
  form page's is. Each form renders and is read, never validated: a row's
  refusal lands on the form that sent the row, and a refusal of the whole set
  from the Validator's `validated_many` is the formset's non-form errors; the
  page adds no rule over the set. On a spec with a `collection_selector_spec`
  the page edits the set it resolves: one prefilled form a row posting the
  row's key, `INITIAL_FORMS` the set's count, each initial row sent with its
  key and a deleted one whole with `DELETE` true, a key outside the set
  refused on its row, an extra form's too where the row form declares the key.
  `as_view()` holds the row form to the rows' parameters
  with the form page's checks, and only the server's own keys, not the route,
  fill a required row parameter the form leaves out.
- **A form page over any Validator.** `SpecFormView.form_class` names the
  form a page renders for a spec whose Validator is not a `FormValidator`,
  such as a `DataclassValidator` or a `PydanticValidator`. The form renders
  and is read as before, and is never validated: the Validator alone decides,
  its refusal placed on the form's fields, so the form's `clean()`, field
  validators and uniqueness queries never run. `get_form_kwargs()` answers the
  form's own keywords, empty by default, refusing `data`, `files` and
  `instance`. `success_message` formats over a mapping's keys or an object's
  attributes. `as_view()` refuses a form the post cannot be read off, a field
  or clear checkbox the spec does not declare, a required parameter nothing
  fills, a type or `required` disagreement, a Validator with `unsendable`
  fields, `form_class` over a `FormValidator`, and a form defining its own
  `clean()` or `clean_<field>()`. Under `actions`, every action shares the
  page's `form_class`.
- **A row that wraps its model instance carries its affordance answers.**
  `SpecSelectorView` puts a row's answers on it past a frozen dataclass's
  guard, where `setattr` raised `FrozenInstanceError` and the row silently
  carried none, so over rows wrapped through the spec's `row_object` the
  `available` and `unavailable` filters read each row unchanged, with no new
  view attribute and no query beyond the one dispatch makes. A row with
  `__slots__` or a tuple is still served without answers.
- **One form page serves several operations, one per submit button.**
  `SpecFormView` and `SpecConfirmView` take `actions`, a mapping of a submit
  button's name to the `ServiceSpec` it runs, in place of `spec`: a committing
  post runs the action whose key it carries, and one naming none or several is
  a 400 (`BadRequest`). GET renders the first action's spec. `success_url` and
  `success_message` stay page-wide; the success hooks read the action that ran
  as `self.action_name`. The shipped form and confirmation templates render one
  button per action. `as_view()` checks each action as it checks `spec`, and
  refuses `actions` beside `spec`, form actions that post different form
  classes, a key that is a field of the form, a `redirect_field_name` that is
  an action's key, and any `commit_button` beside `actions`: an actions page
  commits only through an action's button. A `SpecConfirmView` also refuses an
  action key equal to a `posted_arguments` name or `csrfmiddlewaretoken`, as a
  post carrying it would name more than one action. Each action's button
  answers its own availability: GET asks every action's affordances of the
  page's target, the context carries `unavailable_actions` (each unavailable
  action's key to its unmet `Affordance`) and `action_buttons` (every action's
  key beside its `Affordance` or `None`, in order), and the shipped templates
  disable only an unavailable action's button, with its reason. `unavailable`
  is set only when no action is available, and only then are the form's fields
  disabled. A post naming an unavailable action is refused at 409 as before.
  GET also asks every action after the first the checks its post runs before
  dispatch (its admission and permissions, of the page's target), and the
  shipped templates disable a refused action's button with no reason and no
  code: its key is in `refused_actions`, a frozenset absent when none is
  refused, its affordances are not asked, and it counts toward neither
  `unavailable_actions` nor `unavailable`. The first action's refusal is
  still the page's 403 or 404, and a post naming a refused action is refused
  as before. A refused post's page keeps each action's state as GET shows it, asked of the target that post found: the action that
  ran stands where GET's first does and every other, the first included, is
  asked, so a button GET disables stays disabled with its reason, and the
  fields are disabled only when GET's would be. With `route_refusal_404` off,
  a post whose route an action's reads refuse carries none of that state. A
  page with one spec re-renders a refused post unchanged.
- **A confirmation reads a bulk action's selection from the post.**
  `SpecConfirmView.posted_arguments`, a tuple of parameter names, is read from
  `request.POST` as a query string is, every value of an array, merged with
  the route's arguments and coerced by their declarations, so a button posting
  the ticked rows' checkboxes through `hx-include` hands a spec taking
  `ids: list[int]` the ids. Every other posted key is still never read. A
  value refused is a refused post, a 400 or under `refusal_redirect` a message
  and a redirect. `as_view()` refuses a name the spec does not declare, one
  `route_kwargs` fills from the URL, and anything but a tuple; a required
  parameter a post supplies counts as supplied.
- **A spec that presents a file is answered the file.** A `RETRIEVE` spec whose
  presenter is the kernel's `FilePresenter`, served by `SpecSelectorView`,
  `SpecView` or `AsyncSpecView`, answers a `FileResponse`, or a
  `StreamingHttpResponse` for an iterable of bytes, with its content type,
  `Content-Disposition: attachment` naming the file (RFC 5987 quoted outside
  ASCII) and `Content-Length` where the size is known. The JSON views raised
  `TypeError` serializing it, and the selector page refused it at `as_view()`
  for having no Output to display. `SpecSelectorView.as_attachment = False`
  answers `inline`. Both refuse at `as_view()` a file spec the kernel's
  `file_output` refuses, such as a `LIST` one. `dispatch_request` and
  `adispatch_request` are annotated as answering `HttpResponseBase`.
- **A form post of a spec that presents a file is answered the file.**
  `SpecFormView` and `SpecConfirmView` answer the success of a spec whose
  presenter is the kernel's `FilePresenter` with the file, built as the
  selector page builds it, where they redirected and the file was lost: no
  redirect, no `HX-Redirect` and no success message, under htmx too. A `None`
  result is answered as any success. `as_attachment = False` answers `inline`.
  The context carries `presents_file` where the spec, or any of the page's
  actions, presents a file, and the shipped form and confirmation render
  `hx-boost="false"` for it, so a project whose `base.html` boosts the page
  still posts it natively and the browser saves the download. `as_view()` refuses a file spec the kernel's `file_output` refuses, such as
  one declared `many` on the formset page.
- **The formset page adds a row over htmx without re-rendering the formset.**
  The shipped fragment renders each form through a new
  `django_spec_html/spec_form_set_row.html` inside
  `<div id="spec-form-set-rows">`, and its add button carries `hx-post`,
  `hx-target="#spec-form-set-rows"` and `hx-swap="beforeend"`, inert without
  htmx. An htmx add aimed at that `id` is answered 200 with the new form alone,
  the formset's `empty_form` at the next index built with the same
  `form_kwargs`, then the management form's `TOTAL_FORMS` input one higher with
  `hx-swap-oob="true"`; at `many_max_length` it is a 204 with no body. An add
  aimed anywhere else, with htmx or without, is the formset again with one more
  form, as before.
- **A page names the event its success triggers.** `success_trigger` is an
  event's name, a mapping of names to JSON payloads, or `None` for no trigger;
  `success_trigger_timing` sends it in `HX-Trigger` (`"receive"`, the
  default), `HX-Trigger-After-Swap` or `HX-Trigger-After-Settle`;
  `success_refresh = True` answers `HX-Refresh: true` in place of the result
  fragment, which the page then need not define. `get_success_trigger(result)`
  returns the attribute, for a payload read from the result. `as_view()`
  refuses each of a wrong type, and a refresh with a trigger timed to a swap
  or settle that never comes; a payload JSON cannot encode is refused when it
  is sent. The default answer is unchanged, and a post without htmx is
  redirected as before.
- **The formset page edits an existing set.** `SpecFormSetView` renders the
  Validator's `formset_class` where it declares one, so the rule over the
  whole set, its `clean()`, is declared once and its refusal is the
  formset's non-form errors. A `BaseModelFormSet` there is built with
  `queryset=` the collection the spec's `collection_selector_spec` resolves:
  GET renders one prefilled form a row, each carrying its key, and
  `INITIAL_FORMS` follows the set; a post sends each row's form whole, so the
  service reads an update, a create (no key) and a deleted row (its key and
  `DELETE` true), and a row left out is left alone. An extra form with only
  its `DELETE` box ticked sends no row. `as_view()` refuses a model formset
  on a spec with no `collection_selector_spec`, and still refuses
  `display_target`. A page whose Validator declares no `formset_class` is as
  before.

### Changed
- **The kernel floor is 0.33.0.** Its `FormValidator` binds the form to a
  `QueryDict` of the spellings a browser posts, so a form or widget written for
  HTML that reads `self.data.getlist(...)` now validates a page's post where it
  raised `AttributeError`; a boolean reaches such a form as `"True"` or
  `"False"`. An `Affordance` may declare a lazy `reason`, and a `SelectorSpec`
  may name its `row_object`, which the selector page's row answers read through.
  The floor also carries `FilePresenter`, `FormValidator(..., formset_class=...)`
  and the `many` spec's `collection_selector_spec`, which this release's pages
  build on.
- **A route capture the shape check refuses is a 404 on every page.**
  `/folders/7/reorder/sideways/`, where `direction` is a choice of `up` or
  `down`, names nothing, so the form, formset, confirmation and selector pages
  raise `Http404` for it, as a URL converter that did not match would. The route's
  arguments are checked apart from the post's, before anything posted is read,
  on GET and POST alike, except the submit button that chooses the action on
  a page serving `actions`; a refused posted argument is answered as before. The
  old answers were a 400 on GET (Django's `BadRequest` for a value whose type
  does not parse; a choice went unchecked and the page rendered) and on POST
  the page's refusal, `"direction: Select a valid choice. ..."` prefixed on the
  form, or under a confirmation's `refusal_redirect` that message and a
  redirect; the selector page answered 400 with it in `errors`. Set
  `route_refusal_404 = False` to keep them.
- **The walkthrough prose of the docs examples is on the pages**, beside the
  snippet each one belongs to, where it was a comment inside the example. The
  examples' comments are cut to the repository's comment budget; no behaviour
  changes.
- **The API reference's docstrings are restored**: the ones a `:::` page
  renders are the full text again, where the comment budget had cut them to one
  line. No behaviour changes.
- **The pages say what they leave out and how to adapt.** Multi-step flows
  (wizards, pay then poll) are out of scope, with what a project does instead;
  a tested recipe chooses the htmx fragment by `HX-Target`; and a note for
  hosts coming from Django's `FormView` says a refused post answers 400 where
  `FormView` answers 200.

### Fixed
- **A post-only confirmation that redirects its refusals needs no page template.**
  `as_view()` checked the shipped template even for a `SpecConfirmView` with
  `http_method_names = ["post"]` and `refusal_redirect = True`, which renders
  nothing but in the fallback where messages are unavailable. It now skips the
  check, and that fallback answers the refusal's status with an empty body,
  where a page not found was a 500. A page that serves GET or HEAD, or does
  not redirect its refusals, is still checked.
- **A row condition's lazy reason reaches the template as text.** The form and
  confirmation pages put the declared affordance in `unavailable` when a
  condition on the row refuses it; a lazy `reason` is now a copy carrying it
  resolved in the active language, as every other answer the kernel hands out.
- **A plain form that declares `instance` is built with the page's target** on
  every render, as the kernel's bind builds it to validate a post: the target
  itself, and `None` for a create. It was built without it, so it saw `None` on
  the page and the target only while the post validated.

## [0.12.0] — 2026-11-09

### Changed
- **The kernel floor is 0.31.0**, the release that exports `seeded_pool`;
  below it the package fails at import. The page's pool, which its
  affordances and its display read, is now built by the kernel's
  `seeded_pool` from the call's own seeds and context, where this package
  built it from the kernel's base pool and removed the context key itself.
  The pool is the same, so nothing a page answers changes.

### Fixed
- **A `<uuid:pk>` route on a `string` parameter is accepted.** Django's
  `uuid` converter hands the view a `uuid.UUID`, and a parameter declared
  `string` answered `Expected a string.` (a 400). The kernel's `coerce_flat`,
  which reads every route capture here, now spells a `UUID` as its string
  where the parameter declares `string`, so the service is handed the string.
  The fix is the kernel's, from this floor.
- **A filter's choice group held in a mapping offers its values.** A
  `ChoiceFilter` whose choices name a group in a mapping, `{"Open": {"draft":
  "Draft"}}`, `{"Open": [("draft", "Draft")]}` or `[("Open", {"draft":
  "Draft"})]`, offered the group's name as a value and refused `draft`, a 400
  on the list page and on the JSON view. From Django 5.0 it offers `draft`;
  Django 4.2 reads only a list or tuple as a group, so there the behaviour is
  as before. The fix is the kernel's, from this floor.

## [0.11.0] — 2026-11-08

### Added
- **Every call context this package builds is stamped `"html"`.**
  `HTML_TRANSPORT`, exported from the package root, is that plain string, and
  a callable reads it under the kernel's `TRANSPORT_KEY` with the kernel's
  `call_transport`. The JSON views, `dispatch_request`, `adispatch_request`,
  the four pages and the admin's offer of an action build their context
  through the kernel's `build_call_context`, which writes the stamp last, so a
  check, the validator, the service, the presenter and what asks them ahead of
  the call (a list page's rows, an affordance, the admin's offer, the spec's
  `parameters(call_context=...)`) read one value. The value has no seam here:
  a host passes `request` and `view` and nothing else. See
  [what a callable reads](https://artui.github.io/django-spec-html/http/#what-a-callable-reads-about-the-transport).

### Changed
- **The kernel floor is 0.29.0**, the release that adds `build_call_context`;
  below it the package fails at import. The context now also holds `format`
  and `action`, both `None` (this package has neither). They are no call
  seeds, so a callable naming either is handed nothing from the context, as
  before; one reading `call_context` finds them as `None` where it found no
  key, and `"format" in call_context` is now true.

## [0.10.3] — 2026-11-04

### Fixed
- **`adispatch_request` checks a request for input off the event loop.** A
  refusal asking for input is held against the spec's parameters before it is
  answered 422, and that read ran on the loop. A Validator whose `parameters`
  queries - a model-backed one, or one reading the request's tenant - raised
  `SynchronousOnlyOperation` there, so `AsyncSpecView` answered 500 where it
  meant 422. The check now runs in its own `sync_to_async` hop, as reading the
  request does.

## [0.10.2] — 2026-11-04

### Changed
- **The kernel floor is 0.26.0, and the kernel's binding and question checks
  read the spec as it declares itself to the request.** Every per-request call
  of `apply_server_arguments` and `check_requested_input` - in
  `dispatch_request`, `adispatch_request` and the pages - now hands it the
  request's call context, the dict dispatch is handed. A Validator declaring
  `parameters(self, *, call_context=None)` differently to a request is read
  as that request declares it:
  - **A bound value is checked against the request's declaration.** One the
    declaration made to no call takes and the request's refuses is the host's
    `ImproperlyConfigured`, where it was laid over the arguments and refused as
    the client's 400, or as a refusal on the page's form.
  - **A service may ask for a key the spec declares to the request alone**,
    answered 422 from the JSON views and as the page's question, where it was
    raised as `ImproperlyConfigured`.

  A spec whose parameters ignore the call context answers these two checks as
  before. What `as_view()` checks - `route_kwargs`, `server_arguments` - still
  runs with no request, so a bound name is declared to no call as well.
- **The floor brings the kernel's 0.25.0 rule that a read a `kwargs` or
  `input_data` provider requires itself is demanded of the caller.** A
  provider is handed its seat's reads, never another provider's answer, so
  such a read can only come from the caller:
  - a call to the JSON views leaving it out is the client's 400 naming the
    read, where the provider was called without it and raised `TypeError`, a
    500;
  - `as_view()` refuses a `server_arguments` withholding it, with the kernel's
    `ImproperlyConfigured`, where every call raised that `TypeError`;
  - `SpecConfirmView.as_view()` refuses a spec no source supplies it to, as
    for any required read, since no post to a confirmation carries one: name
    it in `route_kwargs`, or fill it from a seed or a value bound in
    `server_arguments`.

  So a URLconf serving such a spec can fail at import on this release where it
  imported before. The floor brings 0.25.0's other breaking change too: a
  `PydanticValidator` hands the service the model instance as `data`, where
  it handed a dict, so a service the JSON views serve through one reads
  `data.title` rather than `data["title"]`. The pages take a `FormValidator`
  or no Validator, so it does not reach them.

## [0.10.1] — 2026-11-03

### Changed
- **The kernel floor is 0.24.0, and the status map names
  `PermissionCheckDenied`**, the refusal a declared permission check's denial
  raises from kernel 0.24.0. It is a `NotPermitted`, and its row answers as
  that one does: 403 from the JSON views, `PermissionDenied` from the pages,
  outcome `denied`. No response changes, and an anonymous caller a check
  refuses is still a 403, never a sign-in redirect. The row is there so the
  map names every kernel refusal; the status tables in the HTTP and pages
  docs list it too.
- **The pages docs show 0.10.0's validated refresh at work.** The
  `editions/new/checked/` example's form has a `copies` count of its own, and
  "Show their books" with copies that do not parse and a number the book
  already has shows the shape check's refusal of the one beside the form's
  `clean()` error on the other.

## [0.10.0] — 2026-11-03

### Changed
- **A validated refresh shows the form's own errors beside a shape-check
  refusal, as a refused commit does.** Under `validate_on_refresh`, a post the
  kernel's shape check refused - a required field left blank, a number that
  does not parse - showed that refusal alone, so a field's own request named
  no error of its own and a refresh button showed less than the same post's
  commit refused: a blank name and an invalid email showed the name's
  `required` and not the email's error. The refresh now places its refusal
  through the commit's own path, the page's form validated beside it on a
  whole call, and `HX-Trigger-Name` keeps that field's errors from both,
  never a `clean()`'s non-field error. This reverses 0.8.0's documented "the
  shape check answers before the form": a field's `clean_<field>()` no
  longer waits until the rest of the form is well formed. A partial page's
  form is still not validated beside the refusal.
- **The pages and the JSON views read a spec's parameters with the request's
  call context**, the dict every other stage of the request is handed. A
  Validator whose `parameters` declares `call_context` (kernel 0.23.0) was
  asked with none by the route's check and the post's reading, and with the
  call's dict by dispatch, so it could declare one set of arguments to the
  page and another to the run: a count it declared a string to the call was
  read as the integer it declared to no call, and refused. The form,
  formset, confirmation and selector pages, `dispatch_request` and
  `adispatch_request` now read it with the call's dict, which
  `dispatch_request` and `adispatch_request` make before reading the request
  and hand on to dispatch. The checks `as_view()` makes have no request, and
  still read the parameters with no context.

## [0.9.0] — 2026-11-02

### Changed
- **A request resolves the seeds its spec's checks name once, and every check
  and the run see one value of each.** The form, formset and selector pages
  resolve them with the kernel's `resolve_seeds` once the route is read and
  before the class-level check, and hand its `CallSeeds` to that check, to
  the target's lookup and its object-level or scope check, and to dispatch,
  so from the class-level check to the service or selector nothing a check
  names resolves again. A resolver answering a fresh object answered each of
  those steps a different one. A seed no check names still resolves from the
  request's seeds; the form's `form_kwargs`, the affordances' pool and a
  validated refresh's `bind_arguments` take no carrier and resolve the seeds
  on their own. Every seed a check
  names now resolves ahead of the class-level check, as dispatch resolves
  them, so a resolver for a seed only the object-level or scope check names
  runs even for a principal the class-level check then refuses, and a
  `PrincipalUnavailable` it raises is the 403 that principal is answered.
  Such a resolver now runs for every principal, anonymous included: one that
  reads something only an admitted principal has should raise
  `PrincipalUnavailable` for anyone else, or its error reaches the host as a
  server error where the class-level check used to answer a 403.
- **Requires `django-service-specs>=0.23.0`**, for `resolve_seeds`, the
  `CallSeeds` that `authorize`, `authorize_scope`, `resolve_target` and
  `dispatch` take.

## [0.8.0] — 2026-10-30

### Added
- **`validate_on_refresh` on `SpecFormView`: a post that does not commit
  shows what its commit would refuse.** `False` by default, which shows no
  error, as before. Set, such a post is read as a commit reads it, the
  server's binding laid over it, and bound through the kernel's
  `bind_arguments` with the principal admitted, the target the page found,
  the request's seeds and its call context, so a `form_kwargs` naming a seed
  is handed it. Nothing is dispatched and no `success_message` is sent; the
  refusal is placed on the form by `add_argument_errors`, at 200 with the page
  or the fragment, and `refreshed` in the context as before.
  - **`HX-Trigger-Name` decides which errors.** Where it names one of the
    form's fields, matched against its `html_name`, the name it posts under,
    only that field's errors are placed and no non-field error; every other
    refresh places the whole refusal.
  - **No provider runs**, as `bind_arguments` runs none: a field the spec's
    `input_data` fills is judged as posted, so a required one left blank is
    refused by the refresh and accepted by the commit.
  - The confirmation and formset pages are unchanged.
- **The package ships its source catalog.**
  `django_spec_html/locale/en/LC_MESSAGES/django.po` lists every msgid the
  package marks, untranslated: the Python `gettext` calls and the templates'
  `{% translate %}` and `{% blocktranslate %}` text. It is what a contributed
  language starts from, and it loads for a project that lists `django_spec_html`
  in `INSTALLED_APPS`, as the shipped templates require. No translated language
  ships. `make messages` regenerates it (it needs GNU gettext) and `make
  messages-check`, which CI runs, fails when it is stale. The new
  [translations page](https://artui.github.io/django-spec-html/translations/)
  covers loading it, the kernel's catalog beside it, and merging both into a
  project's own.
  - `UnsupportedMediaType`'s default message was a bare string that
    `makemessages` never extracted. It is now marked, so it is in the catalog,
    and is still looked up in the active language each time the refusal is built
    with no message of its own.

### Changed
- **Requires `django-service-specs>=0.21.1`**, for `bind_arguments` taking
  the call's `pool_seeds`, which validating a refresh binds with, and for a
  form whose class sets a `prefix` being bound under it, so its filled fields
  are read on a commit as on a refresh.

## [0.7.0] — 2026-10-30

### Added
- **`redirect_field_name` on `SpecFormView`, `SpecFormSetView` and
  `SpecConfirmView`: a page returns where it was opened from.** `None` by
  default, which reads nothing. Named - `"next"`, as Django's `LoginView`
  names it - the URL the post or its query carries under that key is read as
  `LoginView` reads it, the post's value first, and used only where
  `url_has_allowed_host_and_scheme` allows it against the request's own host,
  with `https` required on a secure request. A success redirects there in
  place of `get_success_url(result)`, an override included, and under htmx
  answers `HX-Redirect` to it; a `spec-result` fragment still answers in
  place. An unsafe URL is ignored, and the success goes where it went before.
  `get_redirect_url()` answers the safe URL, or `""`.
  - **It survives a refused post.** The context carries
    `redirect_field_name` and `next`, the safe URL, and the shipped
    templates post them back as a hidden input; neither key is there without
    a safe URL. The key is never an argument: a form page's arguments are its
    fields and its route, and the confirmation page reads nothing posted.
  - `as_view()` refuses a name that is not a non-empty string, one that is
    the `commit_button`, on `SpecFormView` one the form declares as a field,
    and on `SpecFormSetView` one that is the `add_button` or sits under the
    formset's `form-` prefix.
- **`refusal_redirect` on `SpecConfirmView`: a refusal sent back to the page
  the button was posted from.** `False` by default. Set, an invalid, failed or
  needs-input refusal sends each message the page would show in `errors`
  through `messages.error`, with the refusal's `code` as `extra_tags` where it
  has one, and redirects to `get_refusal_url(refused)`: the safe URL
  `redirect_field_name` reads, else `success_url`. Under htmx it answers
  `HX-Redirect`. A denial is raised as before. Without the messages middleware
  Django raises `MessageFailure`, and the page is rendered as it is without
  `refusal_redirect`, so the refusal is never lost; a refusal with no message
  to send is the page again too. A refusal sent back counts and presents no
  target. `as_view()` refuses it on a
  page with no `success_url` that does not override `get_refusal_url`.
- **The `unavailable` template filter: why a row's action is unavailable.**
  `{% with why=row|unavailable:"withdraw" %}{% if why %}{{ why.reason }}{% endif %}{% endwith %}`
  returns the row's answer, with the `code` and `reason` of the first
  condition the row does not meet, when the action is unavailable, and
  `None` when it is available. It reads the answers `available` reads, so it
  costs no query, and raises the same `TemplateSyntaxError` for a name the
  spec does not declare or a row the page did not serve. A condition on the
  row asked of a row that no longer exists answers with no code and no
  reason, so `{% if why %}` holds and `{{ why.reason }}` renders empty. The
  answer is a fresh `dict` per read, so `json_script` takes it, whose `clear`
  and `popitem` are marked `alters_data`, so no template can empty it. The
  example's table shows the reason where a row has no Withdraw button.
  - **The docs read a negated or combined condition through `{% with %}`**,
    for both filters, where they said to use `available` only as a bare
    `{% if %}` condition: Django's `{% if %}` reads an error inside `not`,
    `and`, `or` or a comparison as the condition being false, so a misspelt
    name there draws nothing and raises nothing, and
    `{% with ok=row|available:"withdraw" %}{% if not ok %}` resolves the filter
    outside `{% if %}`, where a misspelt name raises.
- **`SpecSelectorView.get_query(request)`, the query string a page reads.**
  It answers `request.GET` unless a subclass answers another `QueryDict`, and
  the page asks it once a request. On a list page the paging keys, the filter
  form, the spec's arguments and the previous and next links all read its
  answer; an instance page, which is not paged, reads the spec's arguments
  from it. The template is handed a `request` whose `GET` is that answer, so a
  django-tables2 table's header sort links keep it. A list that opens where
  the last visit left it answers a query kept in the session on a bare visit;
  the selector guide shows one, with a `?reset=1` that forgets a saved query
  the spec refuses. Like every request hook it is a plain `def`, and
  `as_view()` refuses an `async def` one; an answer that is not a `QueryDict`
  raises `TypeError` naming the hook.

### Changed
- **The htmx handler example answers an anonymous visitor with the login page
  whether or not htmx asked, and gains a `handler404`.** Without htmx, a
  visitor who is not signed in is redirected to the login page and back to the
  page they asked for, where the 403 page used to be shown; a signed-in
  visitor still gets Django's 403 page. The new `handler404` answers an htmx
  request with `HX-Refresh`, since htmx swaps no 4xx body and a stale row's
  action would otherwise do nothing visible, and a browser with Django's 404
  page. The pages state that the same handlers answer a list row's and a
  confirmation's denial, and that the sync pages serve under ASGI, with the
  reason there is no async page.
- **`SpecSelectorView` ignores a query key its spec does not declare.**
  `unknown_arguments` defaults to `UnknownArguments.IGNORE` on the list and
  instance pages, so `?utm_source=x`, or a bookmark from before a filter was
  renamed, is answered 200 with the rows the rest of the query selects, where
  it was a 400 with `utm_source: Unknown argument.` A declared key's value is
  read and refused as before, a route kwarg the spec does not declare is
  still the host's misconfiguration, and the JSON views still refuse an
  undeclared key. The form, formset and confirmation pages keep `REJECT` for
  what they dispatch, their form's fields and the route. Set
  `unknown_arguments = UnknownArguments.REJECT` on a list whose query only
  code builds to keep the refusal. A list page and a JSON list now read each
  value of one query string the same way, rather than answering it the same.

## [0.6.0] — 2026-10-29

### Added
- **`SpecSelectorView`: a selector spec served as a page to read.** It
  answers `GET` and `HEAD`, admits the request as every page does, reads the
  query string as the spec's arguments and runs `dispatch`. A `LIST` spec is a
  list page, a `RETRIEVE` spec one row's page, and a row the selector does not
  find is `Http404`. The template is handed the selector's own rows, as
  `rows` and, on an instance page, `row`; the shipped `spec_selector.html`
  shows each as its Output marks it, so `as_view()` refuses a spec whose
  Output it cannot display unless `table_class` is set or
  `display_rows = False`.
  - **Paging** by the kernel's `paginate_output`, one `COUNT` and the page:
    `page_kwarg`, `paginate_by`, `max_page_size`, and an opt-in
    `page_size_kwarg` a client chooses the size with, bounded by
    `max_page_size`. The paging keys are taken off the query before the spec
    reads it, so `?page=2` is never refused as an undeclared argument, and
    `as_view()` refuses a list spec declaring a parameter under a paging key.
    A page or size that is not a whole number is the default; the context's
    `page`, `previous_page_query` and `next_page_query` keep every filter.
  - **Filters**: the spec's `filter_set`, as `filter`, bound to the query for
    display and never validated by the page. Dispatch's refusal is placed on
    its form, and the page renders at the refusal's status with every
    message in `errors`; an htmx request is answered with the results alone,
    a refusal at 200.
  - **django-tables2, composed and never imported.** `table_class` builds a
    host's `Table` over the page's rows with no request and `order_by=()`,
    so the table never pages or reorders what the spec returned.
    `table_order_by_field` names the spec's own ordering parameter for the
    header links, and `as_view()` refuses one the spec does not declare.
- **The `available` template filter**, `{% load django_spec_html %}` and
  `{% if row|available:"withdraw" %}`. It reads the answers the page
  attached to each row it served, from the flags dispatch annotated on the
  page's one query, so asking costs no query and a page costs the same
  number of queries for three rows as for thirty. A name the row's spec does
  not declare raises `TemplateSyntaxError`, naming those it does.
- `docs/selectors.md` and a runnable example, `docs/examples/spec_selector.py`:
  a list page, a table page with a column asking each row what it offers, an
  instance page and the confirmation page a row links to.

### Changed
- **A query string and a form are read by the kernel's `flat_arguments`.**
  `request_arguments` reads one through the kernel's reader rather than this
  package's own copy of it, with the same rules: the comma split for typed
  arrays, a blank as absent unless `""` is a value the parameter takes, an
  array read no further than one past its cap, and the CSRF field dropped.
- **Requires `django-service-specs>=0.20.0`**, the release carrying that
  reader; the list pages need 0.19.0's `row_affordance_answers`.

### Fixed
- **A changelist action's selection is read by the same flat rules.** The
  admin page read its selected keys with `getlist` alone, so `?pks=1,2` was
  one key the parameter refused rather than two, and a blank selection was a
  malformed key rather than none.

## [0.5.0] — 2026-10-27

### Added
- **The admin face: a spec's page served as a `ModelAdmin`'s action.**
  `SpecActionsMixin` reads a `spec_actions` tuple of `SpecAction` entries and
  serves each through the pages this package already ships: `SpecFormView`
  for a spec with a `FormValidator`, `SpecConfirmView` for one without, each
  at an admin URL of its own from `get_urls()`, wrapped in
  `admin_site.admin_view()` and named `admin:<app>_<model>_<name>`.
  - A spec with an `instance_selector_spec` is an **object action**, linked
    from the change form's object tools; the change URL's object id fills the
    parameter the entry names.
  - A spec with a `collection_selector_spec` is a **changelist action**,
    offered in the action dropdown; it redirects to its page with the selected
    keys in the query string, bound as a server argument so a posted value
    cannot replace them. The selector still decides the set: a ticked row it
    does not return is not acted on.
  - **The admin's own scope comes first.** Each page needs the admin's view
    or change permission, as the changelist and the change form do, and reads
    only rows the `ModelAdmin`'s `get_queryset` returns: a changelist action's
    keys are narrowed to them before the selector sees them, and an object
    action on a row outside them is a 404. A key edited into the query string
    or the URL reaches nothing the admin would not show.
  - **An action is offered only to a principal the spec's class-level check
    admits**, the link and the dropdown entry alike, and the page's own checks
    remain the gate on its post. A staff member the spec refuses who reaches
    the URL directly gets the page's denial.
  - The mixin sets `change_form_template` to
    `django_spec_html/admin/change_form.html`, which adds the object-tools
    links. A `ModelAdmin` with a change form template of its own extends that
    one to keep them.
  - Admin templates under `django_spec_html/admin/`: the admin's chrome,
    breadcrumbs and messages around the same `spec-form` fragment, so an htmx
    request is answered as on the plain pages. A success redirects to the
    change page or the changelist with the page's `success_message`.
  - **Refused when the admin is built**, naming the admin and the entry: a
    label that does not format with the model's names (write `%%` for a
    literal percent sign), a `many` spec or one with no target, a name that is not a slug, repeats
    another or is one of the admin's own URL names, a parameter the selector
    does not read (or, for a changelist action, does not read as an array, or
    reads with a `min_length` an empty selection fails), and a page keyword
    the mixin sets itself.
  - The confirmation an admin page asks gates the form route only; the agent
    route beside it, where the admin carries an agent sidebar, is gated by the
    agent runtime. The new docs page, "In the admin", says so.
- `SpecAction` and `SpecActionsMixin` are importable from the package root,
  and `import django_spec_html` still works in a project without
  `django.contrib.admin` installed.

## [0.4.0] — 2026-10-27

### Added
- **A spec callable naming `request` or `view` is handed this request and the
  view serving it**, on both halves. `dispatch_request` and
  `adispatch_request` dispatch with a call context holding `request` and
  `view`, and the pages start their one call context per request with
  `request` and the page itself. The kernel hands each to any stage that
  names it - a seed's resolver, a selector, a permission check, an affordance
  condition, a `FormValidator`'s `form_kwargs`, the service - so a callable
  written for HTTP binds here rather than receiving `None`. The pages also
  resolve their own pool, the one their affordances and target display read,
  against that context, so a `get_pool_seeds` resolver naming `request`
  binds on a page's GET and on a refused post. No `request` seed is
  registered: `SpecView.pool_seeds.reserved` is unchanged.
- **`view=` on `dispatch_request` and `adispatch_request`**, keyword-only and
  `None` by default, for a host's own view to pass itself. `SpecView` and
  `AsyncSpecView` pass `view=self`.

### Changed
- **The kernel refuses a spec that declares `request` or `view` itself**, now
  that the two are the call's: a parameter or a `kwargs` provider key of
  either name raises `ImproperlyConfigured` on the first request, a page's GET
  included; `as_view()` does not refuse it.
  A Validator field of either name is not refused; it validates into `data`,
  and a service naming `request` or `view` beside it is handed the call's
  object, where this package used to hand it the submitted value. Read the
  field from `data`.
- The `django-service-specs` floor is `>=0.18.0`, the release that reads
  `request` and `view` off the call context for every callable it binds.

## [0.3.0] — 2026-10-26

### Added
- **A page's template is optional.** `SpecFormView`, `SpecFormSetView` and
  `SpecConfirmView` default `template_name` to a template this package ships:
  `django_spec_html/spec_form.html`, `spec_form_set.html` and
  `spec_confirm.html`, each extending `django_spec_html/base.html`. They are
  plain, escaped documents with no stylesheet, script or htmx attribute. They
  render the target pane, an unmet affordance's reason with the form disabled,
  the form or formset with its errors, a question's message, a refusal's
  `code`, and a submit button posting `commit_button`'s name. Each page's form
  is a file of its own (`*_fragment.html`), which an htmx request is answered
  with on every Django. The templates are found as any app's are, so list
  `django_spec_html` in `INSTALLED_APPS` with `APP_DIRS` on; `as_view()` raises
  `ImproperlyConfigured` when the view's engine finds no page or fragment it
  would render. Override any of them the
  Django way, or set `template_name` as before.
- **`SpecFormSetView` serves a `many` spec as a formset of its form**: each form
  a row, sent as one list under `many_argument`, a form left blank sending no
  row, and a refusal of row *i* placed on the form that sent it. The page shows
  the spec's `many_min_length` forms, which are always sent, then `extra`
  blank ones (1 by default), never past `many_max_length`; with
  `commit_button` set, `add_button` names a second submit that re-renders the
  formset with one more form and dispatches nothing. Its scope check is asked
  of no target, on GET and before any post refused before dispatch reaches it
  shows its forms - one the page's reading refuses, or a list the shape check
  finds too long or too short - so a principal it refuses is denied, and
  `as_view()` refuses a formset page displaying a target, an `extra` that is
  not a non-negative int, and an `add_button` that is not a button's name.
- **`SpecConfirmView` serves a spec with no Validator** as a page showing its
  target and a submit button, with nothing posted becoming an argument. A
  refused post re-renders the confirmation page at the refusal's status, with
  its messages as `errors`. A question is shown by its message, and is answered
  on a form page instead. `as_view()` refuses a spec with a Validator, and a
  required parameter that the route (named in `route_kwargs`), a declared seed,
  a provider or the binding does not supply. `success_message` is formatted
  with the target.
- **`SpecFormView` renders a service's `AdditionalInputRequired` as a
  confirmation page.** The refusal's schema is checked first by the kernel's
  `check_requested_input`, with the request's seeds, and a question no route
  could hear answered raises `ImproperlyConfigured` on the page and in the
  fragment alike. Otherwise the bound form is re-rendered with every value
  posted, at 422 on the page and at 200 in place as the fragment, with no
  `HX-Retarget` or `HX-Reswap`, and the context carries `requested_input`: the
  message, the schema and the form's bound fields it names. The answer is a
  field the spec's form declares, and the new `asked_fields` attribute, checked
  at `as_view()`, holds those fields back from every GET and every other
  refusal until a question names them, and shows them empty when asked. The
  docs show the question landing in an out-of-band dialog, and say why it is no
  gate on an agent route.
- **The page shows its target beside the form.** On GET and on every refused
  post it re-renders, the context carries `target`: the row an instance
  selector found, or the set a `collection_selector_spec` resolved. It is
  absent for a create and for a missing row `allow_none` lets through.
- **A bulk page counts its set and says when.** `target_count` and
  `target_counted_at` come from one `COUNT` on a fresh clone, never by reading
  the rows, so a template says "117 rows selected, counted at 14:02" rather
  than promising a number. An empty set is counted 0 and is no refusal; its
  scope check is still asked. The confirming post re-runs the service on the
  set it finds, and a successful post counts nothing.
- **`target_display`**, on a page that sets the new `display_target` (off by
  default), is the target projected for a person by its Output's
  `FieldMarking`s, presented through the spec's presenter with the context
  dispatch hands it. `HIDDEN` and `HANDLE` fields are dropped, choices are
  spoken as their displays, and the field marked `LABEL` names the row. A row
  carries its `fields` and the same fields as `pairs`, the one a template loops
  over, since `fields.items` reads a field named `items`. A set's
  display covers at most `target_display_limit` rows (10 by default), read in
  one bounded query. `as_view()` refuses a page displaying its target whose
  spec has no Output, marks none of its own fields, or carries markings the
  projection refuses, and a `target_display_limit` that is not a positive int.
- **A post that does not commit.** `commit_button` names the submit button
  whose post commits; any other post - a dependent choice refreshed, a row
  added - is the page again with its form bound to the post, built through
  `form_kwargs`, with no dispatch, no validation and `refreshed` in the
  context, at 200 on the page and in the fragment. Under htmx 2, an
  `HX-Trigger-Name` naming another posted control does not commit either.
  `None`, the default, commits every post as before; `commits(request)` is the
  rule to override, and `as_view()` refuses a name that is not a button's.
- **`success_message`**, sent through `django.contrib.messages` on every
  success - the redirect, `HX-Redirect` and the result fragment - formatted
  with the form's cleaned data as Django's `SuccessMessageMixin` formats it,
  through an overridable `get_success_message(result)`. Without the messages
  middleware it is skipped, never raising `MessageFailure`; a refusal, a
  confirmation page and a post that does not commit send none.
- **`SpecFormView` builds its form with the Validator's `form_kwargs`**,
  through the kernel's `form_keywords`: the principal, the request's seeds, the
  row and one call context per request, which dispatch is handed too. A form
  whose `__init__` takes a keyword is served on GET and on POST.

### Changed
- **The kernel is floored at 0.17.0**, for `form_keywords` and a seeded
  `authorize`.
- **A partial spec's page renders no HTML `required` attribute**, so a person
  can post the subset the spec takes.

### Fixed
- **The page's class-level check is asked with the seeds it names**, through
  `authorize(..., pool_seeds=...)`, instead of raising `TypeError`.
- **A refusal of the arguments shows every error in one post**: the page's form
  is validated under `clean_held_to_their_columns` and its errors are merged
  without duplicates, except on a partial page or a refused route.
- **The JSON views check a service's asked schema against the seeds the call
  ran with.** `dispatch_request`, `adispatch_request` and so `SpecView` and
  `AsyncSpecView` checked an `AdditionalInputRequired` schema with no pool
  seeds, so a key a seed fills - one declared in `pool_seeds` or one
  `get_pool_seeds(request)` adds - was written into a 422 body as a question
  the client could not answer. It now raises `ImproperlyConfigured`, as the
  page half already did.

## [0.2.0] — 2026-10-26

### Added
- **An htmx request to `SpecFormView` is answered with a fragment of the page.**
  The view decides a request's outcome once and then chooses the answer: the
  page, unless `wants_fragment(request)` says htmx asked for less, which it does
  for an `HX-Request` that is neither boosted nor a history restore, read from
  django-htmx's `request.htmx` where its middleware set it and from the headers
  where it did not. The fragment renders `get_fragment_template_names()`,
  which is `fragment_template_name` or, by default, the page's own
  `<template_name>#spec-form`, a `{% partialdef %}` that Django 6.0 resolves;
  below 6.0, django-template-partials 23.3 or later does, with its tag named as
  a `TEMPLATES` builtin and its loader around the project's own. GET answers
  the form fragment, and every refusal the page re-renders answers it at 200
  rather than the page's 4xx, since htmx swaps no 4xx by default. A success is
  `fragment_success(result)`: `HX-Redirect` to `get_success_url(result)`, never
  a 302, encoded and checked as the page's redirect is, so an unsafe scheme
  raises `DisallowedRedirect` in both modes; or the template's `spec-result`
  fragment rendered in place, with `result` in its context, and
  `HX-Trigger: spec-succeeded`. A denial is raised in both modes, for the
  host's handlers. A template with no fragment at the address is Django's
  `TemplateDoesNotExist` naming it, never the page. Every answer varies on
  `HX-Request`, `HX-Boosted` and `HX-History-Restore-Request`, and no htmx
  header reaches dispatch.
- **`Outcome`**, the five ways a page's post ends (`ok`, `invalid`,
  `needs_input`, `denied`, `failed`), exported from the root. The one status
  map gains each refusal's outcome as its third column, so the page and the
  JSON views still read a single table.
- **The request reaches the spec on the JSON views.** `SpecView` and
  `AsyncSpecView` gain two hooks, each defaulting to the attribute of its name:
  `get_pool_seeds(request)`, so a tenant, a locale or a team the request
  carries reaches a permission check, a selector or a Validator; and
  `get_server_arguments(request)`, the kernel's `ServerArguments` the server
  answers for, whose values outrank whatever the client sent. The declared
  `server_arguments` is checked by `check_server_arguments` at `as_view()`,
  against the declared `pool_seeds`; a per-call binding may vary the values,
  and one that binds or withholds other names raises `ImproperlyConfigured`,
  as does a seed `get_pool_seeds` adds per request under a name the binding
  binds or withholds. Every name the server answers for is dropped from what
  the client sent before the request is coerced, so a client's malformed value
  for it is never refused. Both hooks are plain `def`, and `as_view()` refuses
  an `async def` one; `AsyncSpecView` runs them off the event loop. No
  `request` seed is registered: a spec callable requiring one raises
  `TypeError` on every reader that has no request.
- **`route_kwargs` serves a route whose kwargs are not all the spec's**, as an
  `include()` prefix such as `teams/<team>/` is. On both JSON views, and as a
  keyword of `route_arguments`, `request_arguments`, `dispatch_request` and
  `adispatch_request`: a mapping from a captured kwarg to the parameter it
  fills, or to `None` to drop it, or a tuple of names as an allow-list. The
  default is the strict rule, unchanged, and a kwarg a mapping does not name
  is still held to it. On a view, `as_view()` refuses a bare string, and a
  target or allowed name the spec does not declare or the server binding
  answers for, when the URLconf is imported. Two kwargs filling one parameter
  are refused on the request that captures both.
- **A route kwarg that fills a name the server answers for is refused** as
  `ImproperlyConfigured`, naming the captured kwarg and pointing at
  `route_kwargs={name: None}`, which drops it explicitly: the route is the
  host's, and may not contradict the host's own binding.
- `dispatch_request` and `adispatch_request` take `server_arguments=` and apply
  it with `apply_server_arguments` before dispatch; `request_arguments` takes
  it to drop those names from what the client sent before coercion.
- **`SpecFormView` takes the same attributes and hooks as the JSON views**:
  `route_kwargs`, `get_pool_seeds(request)`, `server_arguments` and
  `get_server_arguments(request)`, checked by the same code as `SpecView`'s at
  `as_view()` and on each request. The binding applies wherever the page reads
  arguments: a field of the page's form the binding binds renders disabled with
  the server's value, one it withholds disabled and empty, on GET and on a
  refused post, and neither is read from the post; the server's values are
  laid over the route's before the target is found and over the post's before
  dispatch, so the page's form, the target's lookup and dispatch read the
  server's value. The per-call seeds reach the target's lookup, its
  object-level and scope checks, the affordances and dispatch. The page's
  class-level permission check is still asked with no seed, its own
  `pool_seeds` included, so one naming a seed raises `TypeError` on the page,
  where the JSON views hand it the call's seeds.
- **The page asks a spec's affordances on GET.** Once the target is found, the
  callable conditions are asked through the kernel's
  `unmet_operation_affordance`, on a pool built from the call's seeds, and,
  with none of those unmet and a row to ask about, the conditions on the row
  as dispatch asks them. On a GET with a row, each callable condition is
  therefore asked, and each seed resolved, twice. The first unmet `Affordance`
  is in the context as `unavailable`, in the page and the fragment alike; it
  is absent when every condition is met. The post is unchanged, and
  dispatch's 409 stays the authority.
- **A refused post's context carries the refusal's `code`**, for an
  `ActionUnavailable`, as `error_response` puts it in the JSON body.

### Changed
- **An htmx post to the page is no longer answered as any other.** A success
  is `HX-Redirect` rather than a 302, and a refusal is the form fragment at 200
  rather than the whole page at its 4xx; a request with no htmx header is
  answered as before.
- **The kernel floor is now `django-service-specs>=0.15.0`.** The request
  hooks need a permission check offered a registered seed by name, which
  0.14.0 added, and a top-level Validator field named like a seed staying the
  caller's, which 0.15.0 did.
- The request-hook checks `SpecViewBase` made are shared helpers in
  `http/utils.py`, which `SpecFormView` calls too; `SpecView` and
  `AsyncSpecView` answer exactly as before.

## [0.1.2] — 2026-10-21

### Fixed
- **The documentation and the package summary no longer claim htmx support
  the page does not have.** `SpecFormView` reads no htmx header, so an htmx
  post is answered as any other: a success is the redirect, which the request
  follows itself, and a refusal is the whole page at its 4xx status, which htmx
  does not swap by default. The PyPI summary called the page htmx-capable and
  listed htmx among its keywords, the README and the documentation site named
  htmx as a client of the JSON views, and the page's documentation and the
  view's docstring named htmx as a client that reads a refused post's status.
  They now say what the page does, and that a fragment answer for htmx is
  planned for 0.2.0. The JSON views are described as serving a script or a
  `fetch()`, since htmx swaps HTML. Two tests hold the page's answer to an htmx
  post. No behaviour changed.

## [0.1.1] — 2026-10-21

### Changed
- **The kernel floor is now `django-service-specs>=0.12.0`, the first release
  without its own copy of these views.** Until then the kernel's root still
  exported the ten JSON names as classes and functions of its own, so
  `from django_service_specs import SpecView` resolved to a second, different
  class beside this package's, and an `isinstance` check against either missed
  the other. From 0.12.0 those names are imported from `django_spec_html`
  alone.

## [0.1.0] — 2026-10-21

### Added
- **`django-spec-html`: a `django-service-specs` spec served over plain Django,
  as a page and as JSON, the kernel's two HTTP halves moved out.** The JSON
  views are the kernel's `http/` subpackage as it shipped in
  `django-service-specs` 0.11.0, and `SpecFormView` is the page the kernel last
  shipped in 0.5.1, each moved with its history, tests and documentation so
  the kernel can carry no transport. `SpecFormView` serves a spec whose
  Validator is a `FormValidator` as the page that form is: GET renders it,
  showing the row an update targets; a valid POST dispatches and redirects;
  a refused one re-renders the form with the refusal placed on it. `SpecView`,
  `AsyncSpecView`, `dispatch_request` and `adispatch_request` serve a spec as
  JSON, and `error_response`, `request_arguments`, `route_arguments`,
  `request_principal`, `add_argument_errors` and `UnsupportedMediaType` come
  with them. The behaviour is unchanged but for the one change below; the
  import paths are this package's,
  `django_spec_html` at the root, with `django_spec_html.http` and
  `django_spec_html.views` where each name is defined. `UnsupportedMediaType`
  is this package's own refusal, answered 415 by its own `error_response`,
  and the array cap keeps the kernel's `SERVICE_SPECS_MAX_ARRAY_LENGTH` key.
  Until the kernel removes its own copy of the JSON views, the kernel's root
  still exports those ten names as the kernel's own classes and functions,
  not this package's: import them from `django_spec_html`. Neither
  package needs an entry in `INSTALLED_APPS`. Floors: Python 3.10, Django 4.2
  and `django-service-specs>=0.10.0`, the first kernel release with every
  name these views read at its root.

### Changed
- **`SpecFormView` answers an `UnsupportedMediaType` an operation raises at
  415**, re-rendering the form, where the kernel's page answered it 400. The
  page and the JSON views now read one map from each refusal to its status,
  so a refused post answers at the status a JSON client reads for the same
  refusal.

[Unreleased]: https://github.com/Artui/django-spec-html/compare/v0.23.0...HEAD
[0.23.0]: https://github.com/Artui/django-spec-html/compare/v0.22.0...v0.23.0
[0.22.0]: https://github.com/Artui/django-spec-html/compare/v0.21.0...v0.22.0
[0.21.0]: https://github.com/Artui/django-spec-html/compare/v0.20.0...v0.21.0
[0.20.0]: https://github.com/Artui/django-spec-html/compare/v0.19.0...v0.20.0
[0.19.0]: https://github.com/Artui/django-spec-html/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/Artui/django-spec-html/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/Artui/django-spec-html/compare/v0.16.0...v0.17.0
[0.16.0]: https://github.com/Artui/django-spec-html/compare/v0.15.0...v0.16.0
[0.15.0]: https://github.com/Artui/django-spec-html/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/Artui/django-spec-html/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/Artui/django-spec-html/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/Artui/django-spec-html/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/Artui/django-spec-html/compare/v0.10.3...v0.11.0
[0.10.3]: https://github.com/Artui/django-spec-html/compare/v0.10.2...v0.10.3
[0.10.2]: https://github.com/Artui/django-spec-html/compare/v0.10.1...v0.10.2
[0.10.1]: https://github.com/Artui/django-spec-html/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/Artui/django-spec-html/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/Artui/django-spec-html/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/Artui/django-spec-html/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/Artui/django-spec-html/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/Artui/django-spec-html/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/Artui/django-spec-html/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/Artui/django-spec-html/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/Artui/django-spec-html/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Artui/django-spec-html/compare/v0.1.2...v0.2.0
[0.1.2]: https://github.com/Artui/django-spec-html/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/Artui/django-spec-html/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/Artui/django-spec-html/compare/v0.0.0...v0.1.0
