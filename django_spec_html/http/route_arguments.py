from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from django.core.exceptions import ImproperlyConfigured
from django_service_specs import SelectorSpec, ServiceSpec, SpecSource, kernel_spec, route_captures


def route_arguments(
    spec: ServiceSpec | SelectorSpec | SpecSource,
    url_kwargs: Mapping[str, Any] | None,
    *,
    route_kwargs: Mapping[str, str | None] | tuple[str, ...] | None = None,
    call_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The kwargs a route captured, as arguments, each one a parameter ``spec`` declares.

    How ``request_arguments`` reads the route, public so that a host's own
    view reading the rest of its arguments some other way - a bound form, a
    page's own fields - merges the route by the same rule and refuses the
    same misconfiguration.

    A URL kwarg is an argument when the spec declares a parameter of its name,
    by the kernel's
    [`route_captures`][django_service_specs.specs.route_captures.route_captures]:
    a capture the spec does not declare is no argument and no error, it stays
    on ``view.kwargs`` for a provider to read, and one named like a field of
    the spec's Validator is a namesake, since a capture holds the converter's
    ``to_python()`` value and a field reads what the caller sent
    (``test_the_field_is_the_body_s_through_a_value_changing_converter``).

    **``route_kwargs`` says which kwargs fill which parameters**, for a route
    whose kwargs are not all the spec's, as an ``include()`` prefix such as
    ``<org>/`` reaches every view under it:

    - ``None``, the default, is the rule above, unchanged.
    - A mapping from a captured name to the parameter it fills, or to
      ``None`` to drop it: ``{"note": "pk", "org": None}``. A captured name
      the mapping does not mention is read by the rule above.
    - A tuple of names is an allow-list: each passes under its own name, and
      every other captured kwarg is dropped.

    Every target a mapping names, and every name an allow-list lists, is a
    parameter the spec declares, no Validator field and no ``many`` spec's
    list, checked whatever the route captured: the setting is the host's, the
    same on every route the view is mounted on, and no rename can make a URL
    value the caller's.
    Two kwargs filling one parameter, a rename onto a name the route also
    captures, are refused as well, since neither could win honestly. A route
    kwarg is never a server value, whatever it fills: the client's URL chose
    it, so a malformed one is the client's 400, as anything a client sent is
    (``test_a_renamed_kwarg_that_does_not_parse_is_the_clients_400``).

    Returned as a plain copy and uncoerced, so each caller merges it last,
    where the route wins a clash, and coerces it beside what the client sent:
    ``coerce_flat(parameters, {**read, **route_arguments(spec, url_kwargs)})``,
    so one refusal carries every problem with either. ``call_context``
    reaches the spec's parameters and its Validator, as in dispatch.

    Raises:
        ImproperlyConfigured: naming every undeclared target or allowed name,
            in order; a target or allowed name that is a Validator field, with
            the kernel's message; one that is a ``many`` spec's list, naming
            each capture; or a parameter more than one kwarg fills.
        TypeError: ``route_kwargs`` is a bare string, which would otherwise
            be read as a tuple of its characters.
    """
    if isinstance(route_kwargs, str):
        raise TypeError(
            f"route_kwargs is a tuple of names or a mapping, not one string: "
            f"write ({route_kwargs!r},)."
        )
    spec = kernel_spec(spec)
    mapped = _as_mapping(route_kwargs)
    _refuse_the_list(spec, mapped)
    filled = {target for name in url_kwargs or {} if (target := mapped.get(name, name)) is not None}
    if isinstance(route_kwargs, tuple):
        filled &= set(route_kwargs)
    _, namesakes = route_captures(spec, filled, mapped=mapped, call_context=call_context)
    captured = {name: value for name, value in (url_kwargs or {}).items() if name not in namesakes}
    declared = spec.parameters(call_context=call_context).names()
    if route_kwargs is None:
        return _declared(captured, declared)
    if isinstance(route_kwargs, Mapping):
        return _declared(_mapped(captured, declared, route_kwargs), declared)
    allowed = sorted(set(route_kwargs) - declared)
    if allowed:
        raise ImproperlyConfigured(
            f"route_kwargs allows {', '.join(allowed)}, which the spec does not declare. "
            "Every name it allows passes under that name: declare each one as a parameter, "
            "or leave it out of route_kwargs."
        )
    return {name: value for name, value in captured.items() if name in route_kwargs}


def _as_mapping(
    route_kwargs: Mapping[str, str | None] | tuple[str, ...] | None,
) -> Mapping[str, str | None]:
    """``route_kwargs`` as the kernel reads a renaming: an allow-list maps each name to itself."""
    if isinstance(route_kwargs, Mapping):
        return route_kwargs
    return {name: name for name in route_kwargs or ()}


def _refuse_the_list(spec: ServiceSpec | SelectorSpec, mapped: Mapping[str, str | None]) -> None:
    """Refuse ``route_kwargs`` filling a ``many`` spec's list, naming each capture that would."""
    if not isinstance(spec, ServiceSpec) or not spec.many:
        return
    onto = sorted(name for name, target in mapped.items() if target == spec.many_argument)
    if onto:
        raise ImproperlyConfigured(
            f"route_kwargs fills {spec.many_argument}, the caller's list on a many spec, "
            f"from {', '.join(onto)}. The list is the body's: map each to a read, or to None "
            "to drop it."
        )


def _declared(route: Mapping[str, Any], declared: frozenset[str]) -> dict[str, Any]:
    """``route`` less every kwarg no parameter the spec declares names: no argument."""
    return {name: value for name, value in route.items() if name in declared}


def _mapped(
    captured: Mapping[str, Any],
    declared: frozenset[str],
    route_kwargs: Mapping[str, str | None],
) -> dict[str, Any]:
    """``captured`` under the names ``route_kwargs`` maps, the rest held to the strict rule."""
    targets = sorted({target for target in route_kwargs.values() if target is not None} - declared)
    if targets:
        raise ImproperlyConfigured(
            f"route_kwargs maps a kwarg to {', '.join(targets)}, which the spec does not "
            "declare. Each target is the parameter the kwarg fills: declare it, or map the "
            "kwarg to None to drop it."
        )
    route: dict[str, Any] = {}
    clashing: set[str] = set()
    for name, value in captured.items():
        target = route_kwargs.get(name, name)
        if target is None:
            continue
        if target in route:
            clashing.add(target)
        route[target] = value
    if clashing:
        raise ImproperlyConfigured(
            f"The route fills {', '.join(sorted(clashing))} from more than one kwarg, so "
            "neither value could be the one it means. Map all but one of them to None, or "
            "to a parameter of its own."
        )
    return route
