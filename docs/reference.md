# API reference

Everything below is exported from `django_spec_html` directly, and from the
subpackage it is listed under. Import from the package root in application
code; the subpackage paths are where each name is defined. Kernel names these
views read - `ServiceSpec`, `dispatch`, the refusals - are documented on
[the kernel's site](https://artui.github.io/django-service-specs/reference/).

## Settings

This package defines none. The argument reader reads one of the kernel's:

- **`SERVICE_SPECS_MAX_ARRAY_LENGTH`**: the longest list an array parameter
  with no `max_length` of its own takes. It is the kernel's
  key, read by the kernel, and keeps its name here. See
  [how long a list may be](https://artui.github.io/django-service-specs/arguments/#how-long-a-list-may-be).

## Pages

::: django_spec_html.views.spec_form_view.SpecFormView
    options:
      inherited_members:
        - as_view
        - dispatch
        - get
        - post
        - get_context_data
        - get_success_url
        - get_redirect_url
        - get_success_message
        - get_principal
        - handed_principal
        - get_pool_seeds
        - get_server_arguments
        - wants_fragment
        - commits
        - get_fragment_template_names
        - get_success_trigger
        - fragment_success
        - served_spec
::: django_spec_html.views.spec_confirm_view.SpecConfirmView
    options:
      inherited_members:
        - as_view
        - dispatch
        - get
        - post
        - get_context_data
        - get_success_url
        - get_redirect_url
        - get_principal
        - handed_principal
        - get_pool_seeds
        - get_server_arguments
        - wants_fragment
        - commits
        - get_fragment_template_names
        - get_success_trigger
        - fragment_success
        - served_spec
::: django_spec_html.views.spec_form_set_view.SpecFormSetView
    options:
      inherited_members:
        - as_view
        - dispatch
        - get
        - post
        - get_context_data
        - get_success_url
        - get_redirect_url
        - get_principal
        - handed_principal
        - get_pool_seeds
        - get_server_arguments
        - wants_fragment
        - commits
        - get_fragment_template_names
        - get_success_trigger
        - fragment_success
        - served_spec
::: django_spec_html.views.spec_selector_view.SpecSelectorView
    options:
      inherited_members:
        - as_view
        - dispatch
        - get
        - get_context_data
        - get_principal
        - handed_principal
        - get_pool_seeds
        - get_server_arguments
        - wants_fragment
        - get_fragment_template_names
        - served_spec
::: django_spec_html.types.outcome.Outcome

## Template filters and tags

`{% load django_spec_html %}` loads them: the library is named for the
package, so a template reads which package it loads.

::: django_spec_html.templatetags.django_spec_html.available
::: django_spec_html.templatetags.django_spec_html.unavailable
::: django_spec_html.templatetags.django_spec_html.spec_link

## The admin

::: django_spec_html.model_admin.spec_actions_mixin.SpecActionsMixin
    options:
      members:
        - get_urls
        - get_actions
        - change_view
::: django_spec_html.types.spec_action.SpecAction

## JSON views

::: django_spec_html.http.spec_view.SpecView
    options:
      inherited_members:
        - get_principal
        - handed_principal
        - served_spec
::: django_spec_html.http.async_spec_view.AsyncSpecView
    options:
      inherited_members:
        - get_principal
        - handed_principal
        - served_spec
::: django_spec_html.http.dispatch_request.dispatch_request
::: django_spec_html.http.adispatch_request.adispatch_request
::: django_spec_html.http.error_response.error_response

## Reading a request

::: django_spec_html.http.request_arguments.request_arguments
::: django_spec_html.http.route_arguments.route_arguments
::: django_spec_html.http.request_principal.request_principal
::: django_spec_html.http.add_argument_errors.add_argument_errors

## Transport

::: django_spec_html.types.html_transport.HTML_TRANSPORT

## Refusals

::: django_spec_html.http.unsupported_media_type.UnsupportedMediaType
