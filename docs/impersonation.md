# Impersonation

A support agent opens a page as the customer who reported it: the customer's
rows, the customer's permissions, and the agent named as who is really there.
The kernel's
[`Impersonating`][django_service_specs.types.impersonating.Impersonating]
is that principal, an `actor` logged in as a `subject`, and `get_principal` is
how a view or a page is handed one.

**Starting and stopping are the host's.** This package ships no page, session
key or banner for either: it reads what `get_principal(request)` answers, on
each request. Three parts are yours, and the kernel holds the fourth.

## Who may impersonate whom

```python
--8<--
docs/examples/impersonation.py:policy
--8<--
```

Name it in the settings, as a dotted path:

```python
SERVICE_SPECS_IMPERSONATION_POLICY = "yourapp.impersonation.may_impersonate"
```

It is asked on every request, before the customer becomes `request.user`, and
by the kernel again on every call. **With no policy set, every impersonation is
refused**, so a hook alone opens nothing. An agent the policy refuses stays
`request.user`, on the project's 403 page too.

## Starting and stopping

```python
--8<--
docs/examples/impersonation.py:session
--8<--
```

Both are POST, behind Django's CSRF check, and neither serves a spec, so their
`request.user` is the agent. The session keeps the agent's own login: only the
customer's key is written, logging out clears it, and stopping removes it.
`start` asks the policy so that a refusal is told at once, and answers a
customer who does not exist as one who may not be impersonated, so the URL
tells no one else which ids are taken. The answer is not remembered, and the calls that follow ask again.

## The hook

```python
--8<--
docs/examples/impersonation.py:hook
--8<--
```

`get_principal(request)` is on the four pages, `SpecView` and `AsyncSpecView`.
It answers whom the request runs as, `request.user` unless overridden, and may
be passed to `as_view(get_principal=...)` as a function of the request:

- **An `Impersonating`** runs the call as its subject. The subject is
  `request.user`, and from Django 5.0 what `await request.auser()` answers,
  from the end of the view's `setup()`: a mixin such as `UserPassesTestMixin`,
  `served_spec()`, the seeds, the form and the service all see the customer.
- **An `ActingFor`** is an agent acting for a person. The call runs as it, and
  `request.user` stays whom the transport authenticated.
- **A user** runs the call as that user, and `request.user` is left alone.
- **`None`** names nobody and is refused with `ImproperlyConfigured`. An
  anonymous visitor is `request.user`, which is what to answer.

Inside the hook `request.user` is still the person who signed in. Read it
there: a user a `setup()` override kept from `request.user` waits for the
hook's own answer, and is refused with `ImproperlyConfigured`. The hook is
asked once per request, when the principal is first needed, so a 405 or an
OPTIONS never asks it. It is a sync method on `AsyncSpecView` too, run off the
event loop, and `as_view()` refuses an `async def` one. Code of your own ahead
of that view reads the user off the loop too,
`await sync_to_async(lambda: request.user.is_staff)()`, or from Django 5.0
`(await request.auser()).is_staff`. A sync mixin reading `request.user` there
runs the hook on the event loop, where Django refuses its queries.

**It may refuse.** `PrincipalUnavailable` and the kernel's `NotPermitted` are a
403: the JSON views answer the body of any other
[refusal](http.md#refusals), and a page raises Django's `PermissionDenied`.
**A deactivated account is refused** the same way, either person's, as the
[request's own user](http.md#the-principal) would be.

A view of your own that calls `dispatch_request` or `adispatch_request` passes
`principal=` for the same effect.

## Naming the actor on the page

A page served to an `Impersonating` has **`impersonator`** in its template
context, the actor, beside Django's `user`, the subject. On any other request
the name is absent:

```html
--8<--
tests/templates/spec_impersonated.html
--8<--
```

A project writes the banner once, in the layout its pages extend. It shows on
the pages of this package only. A page of the project's own, and its 403 page,
are not handed `impersonator`: name the actor there from the session, with a
context processor of the project's.

A service that records who really acted names `impersonator` as a parameter:
the kernel hands it the actor, and `None` on every other call.

## Refusing an operation

```python
--8<--
docs/examples/impersonation.py:opt_out
--8<--
```

`allow_impersonation=False` refuses every impersonation of the spec. **The page
refuses before it shows the form**, on GET as on POST, so the agent is never
shown a form that could not be sent.

Opt out what belongs to the person alone, and **whatever writes the login
session**. A service calling Django's `login()` or
`update_session_auth_hash()` on the request would write the customer into the
agent's session.

## The routes

```python
--8<--
docs/examples/impersonation.py:urls
--8<--
```

## What else reads the request

- **A second call of your own names the principal again.** `request.user` is
  the customer alone, so handing it to the kernel's `dispatch`, or calling
  `dispatch_request` without `principal=`, runs as the customer with the
  opt-out unasked and no `impersonator`. Hand on what the view was answered:
  `request_principal(request, self.handed_principal(request))`, which is
  `request.user` where the view has no hook.
- **`request.user` stays the subject for the rest of the request**, so a
  middleware that reads it after the response, an access log for one, sees the
  customer. One that must record the agent reads `request.user` before it
  calls the view.
- **The admin's spec actions take no hook.** See
  [in the admin](admin.md#the-admins-scope-comes-first).
