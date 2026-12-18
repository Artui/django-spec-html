from __future__ import annotations

import json
from collections.abc import Mapping
from io import BytesIO
from typing import Any, NoReturn

from django.http import HttpRequest, QueryDict
from django.http.multipartparser import MultiPartParser
from django.utils.datastructures import MultiValueDict
from django.utils.translation import gettext
from django_service_specs import (
    NON_FIELD_ERRORS,
    CodedMessage,
    InvalidArguments,
    Parameters,
    SelectorSpec,
    ServerArguments,
    ServiceSpec,
    SpecSource,
    expected_type_refusal,
    flat_arguments,
    kernel_spec,
    merge_sources,
)

from django_spec_html.http.route_arguments import route_arguments
from django_spec_html.http.unsupported_media_type import UnsupportedMediaType
from django_spec_html.http.utils import check_route_sources, server_names

_URLENCODED = "application/x-www-form-urlencoded"
_MULTIPART = "multipart/form-data"


def request_arguments(
    request: HttpRequest,
    spec: ServiceSpec | SelectorSpec | SpecSource,
    *,
    url_kwargs: Mapping[str, Any] | None = None,
    route_kwargs: Mapping[str, str | None] | tuple[str, ...] | None = None,
    server_arguments: ServerArguments | None = None,
    call_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The arguments a request carries for ``spec``, typed as a JSON caller would send them.

    They are read by ``spec``'s parameters, ``spec.parameters(call_context=call_context)``.

    Where they are read from depends on the method and the body:

    - **GET and HEAD**: the query string, which is flat. Any body is ignored.
    - **Any other method, with an** ``application/json`` **body**: the body,
      read as it is. It must be a JSON object; an empty body is no arguments,
      as DRF's parser reads one. Its values are not coerced here: a ``"5"``
      sent for an integer is the shape check's to read, as it reads one from
      any caller.
    - **Any other method, with a form body** (``application/x-www-form-urlencoded``
      or ``multipart/form-data``): the fields, which are flat. Django parses
      one into ``request.POST`` for POST alone, so a PUT, PATCH or DELETE
      body is parsed here the same way rather than arriving empty. Any other
      body is refused as
      [`UnsupportedMediaType`][django_spec_html.http.unsupported_media_type.UnsupportedMediaType]
      rather than read as none, since an operation whose parameters are all
      optional would then run with nothing; a request with no body carries no
      arguments, whatever its ``Content-Type`` says.

    **A flat source** is read by the declaration, through the kernel's
    [`flat_arguments`][django_service_specs.flat.flat_arguments.flat_arguments]. A parameter of type
    ``array`` takes every value its key was sent with, and anything else takes
    the last, as ``QueryDict`` reads a repeated key. **An array of numbers,
    integers, booleans or decimal strings also reads a value holding commas
    as its elements**, ``?ids=1,2`` as ``[1, 2]`` with the space around a
    part trimmed, because a comma cannot be part of such a value and it is
    the spelling a django-filter CSV filter advertises; repeated keys and
    commas may mix. A decimal element stays the string it spells. An
    empty part (``?ids=1,,2``) is not dropped as a blank element is: it is
    refused at its index as any malformed element is. A string array is
    split only where its choices hold no comma, as an ordering's do, so
    ``?o=title,-pk`` is ``["title", "-pk"]``; otherwise it is never split,
    since a comma is part of a string. **An array is read no further than one
    element past the most it takes** - its ``max_length``, or the
    ``SERVICE_SPECS_MAX_ARRAY_LENGTH`` setting's default - so a list over it is
    refused at its name as a whole, without a million commas becoming a
    million elements first; Django's ``DATA_UPLOAD_MAX_NUMBER_FIELDS`` counts
    keys, and a comma list is one. **A blank value is
    absent unless** ``""`` **is one the parameter can take**: a plain string
    can, and a number, a boolean, a date, a decimal, or a string whose
    choices leave the blank out cannot. A flat wire has no other spelling of
    "left blank", and an empty ``?count=`` or ``?since=`` from a filter form is
    not a refusal to count or a malformed date. Each blank element of an array
    is read by the same rule, the whole array absent once nothing is left. Django's
    ``csrfmiddlewaretoken`` is dropped. What remains goes through
    [`coerce_flat`][django_service_specs.parameters.coerce_flat.coerce_flat],
    which leaves an undeclared key as it is, so the closed argument set in
    dispatch stays the one place that refuses it, under the caller's policy.

    **An upload is an argument**, under the name its part carries, as each
    field is: the upload itself, Django's ``UploadedFile``, for a parameter of
    type ``file``, every upload under the name for an array, and the last
    of repeated ones for anything else. It replaces a field of the same name,
    since a browser sends a file input only as a file: a single value reads as
    the upload in DRF's merged data too, where an array there would hold the
    field and the uploads together. A POST's uploads are Django's own ``request.FILES``; those in a
    PUT, PATCH or DELETE body are parsed here with its fields. An upload under
    a name ``spec``'s parameters do not declare passes through like an undeclared
    field, for the closed argument set to refuse, and a file input left empty
    is no upload, so it is absent. Only a multipart body carries one.

    **URL kwargs and the sent arguments are merged by the kernel's**
    [`merge_sources`][django_service_specs.sources.merge_sources.merge_sources],
    the route's kwargs through ``coerce_flat`` as well since a path segment
    with no converter is a string. A capture the spec does not declare is
    dropped, not refused. **A capture and a sent value of the same name that
    differ after coercion are refused** as
    ``ConflictingArguments``,
    a 400 naming the argument, so ``/notes/4/`` with ``pk=9`` in its body is
    about neither; equal values agree, and the route's is the one kept. On a
    flat request the two are coerced together, so every refusal comes back at
    once. **A kwarg named like a field of the spec's Validator is no
    argument**, so the field is the one the body sent: a converter's
    ``to_python()`` value is not what the field reads. ``route_kwargs`` says
    which URL kwargs fill which parameters, renaming or dropping the rest, as
    [`route_arguments`][django_spec_html.http.route_arguments.route_arguments]
    reads it.

    **Every name** ``server_arguments`` **answers for is dropped** from what
    the client sent, before anything is coerced, so a client's ``?owner=abc``
    for a bound integer is never refused as the client's 400 for a name it was
    never offered. **A URL kwarg filling one is refused** instead, as the
    host's misconfiguration: the route is the host's, and it may not
    contradict the host's own binding, so a capture the spec should not read
    is dropped explicitly, with ``route_kwargs={name: None}``; a field-named
    capture fills nothing, so it is never refused. Only the names are read
    here: the values are laid by the kernel's
    [`apply_server_arguments`][django_service_specs.dispatch.apply_server_arguments.apply_server_arguments],
    which needs the spec to check them, so a host's own view passes the result
    through it, as ``dispatch_request`` does.

    Raises:
        InvalidArguments: a JSON body that does not parse or is not an object,
            under ``non_field_errors``; or ``coerce_flat``'s refusals, each at
            its parameter's name.
        UnsupportedMediaType: a body that is neither JSON nor a form.
        ConflictingArguments: a capture and a sent value that differ.
        ImproperlyConfigured: a ``route_kwargs`` naming a parameter ``spec``'s
            parameters do not declare or a Validator field, or a URL
            kwarg filling a name ``server_arguments`` answers for, which is
            the host's route rather than the client's request; see
            [`route_arguments`][django_spec_html.http.route_arguments.route_arguments].
    """
    spec = kernel_spec(spec)
    parameters = spec.parameters(call_context=call_context)
    route = route_arguments(spec, url_kwargs, route_kwargs=route_kwargs, call_context=call_context)
    owned = server_names(server_arguments)
    check_route_sources(spec, url_kwargs, route_kwargs, owned, call_context=call_context)
    if request.method in ("GET", "HEAD"):
        sent, flat = flat_arguments(parameters, request.GET), True
    elif request.content_type == "application/json":
        sent, flat = _json_object(request), False
    else:
        fields, uploads = _form(request)
        sent = {**flat_arguments(parameters, fields), **_uploads(parameters, uploads)}
        flat = True
    return merge_sources(
        spec, route=route, sent=sent, server_owned=owned, flat=flat, call_context=call_context
    )


def _uploads(parameters: Parameters, source: MultiValueDict) -> dict[str, Any]:
    """A body's uploads, by name: every one for an array, the last for anything else."""
    return {
        key: source.getlist(key)
        if (param := parameters.get(key)) is not None and param.type == "array"
        else source[key]
        for key in source
    }


def _form(request: HttpRequest) -> tuple[QueryDict, MultiValueDict]:
    """The form fields and the uploads a request's body carries, whatever its method."""
    if request.content_type not in (_URLENCODED, _MULTIPART):
        if request.body:
            raise UnsupportedMediaType(
                gettext('Unsupported media type "%(media_type)s" in request.')
                % {"media_type": request.content_type}
            )
        return QueryDict(encoding=request.encoding), MultiValueDict()
    if request.method == "POST":
        return request.POST, request.FILES
    if request.content_type == _URLENCODED:
        return QueryDict(request.body, encoding=request.encoding), MultiValueDict()
    started: bool = request._read_started  # ty: ignore[missing-attribute]
    stream = BytesIO(request.body) if started else request
    return MultiPartParser(request.META, stream, request.upload_handlers, request.encoding).parse()


def _json_object(request: HttpRequest) -> dict[str, Any]:
    """A JSON body as the object it must be, or the refusal a malformed one is."""
    if not request.body:
        return {}
    try:
        decoded = json.loads(request.body, parse_constant=_refuse_constant)
    except (ValueError, RecursionError):
        raise InvalidArguments(
            {
                NON_FIELD_ERRORS: [
                    CodedMessage(gettext("The request body is not valid JSON."), "parse_error")
                ]
            }
        ) from None
    if not isinstance(decoded, dict):
        raise InvalidArguments({NON_FIELD_ERRORS: [expected_type_refusal("object")]})
    return decoded


def _refuse_constant(constant: str) -> NoReturn:
    """Refuse ``NaN`` and the infinities, which Python's decoder takes and JSON does not have."""
    raise ValueError(f"{constant} is not JSON.")
