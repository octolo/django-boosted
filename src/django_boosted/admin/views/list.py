"""List view generator for django-boosted."""

from __future__ import annotations

from collections.abc import Callable
from copy import copy

from django.contrib.admin.options import IncorrectLookupParameters
from django.contrib.admin.utils import build_q_object_from_lookup_parameters
from django.contrib.admin.views.main import ChangeList
from django.core.exceptions import FieldError, PermissionDenied
from django.http import HttpResponse, HttpResponseBadRequest, HttpResponseBase
from django.template.response import TemplateResponse
from django.utils.translation import gettext as _

from .base import ViewGenerator

_LIST_CONFIG_KEYS = (
    "list_display",
    "list_display_links",
    "list_filter",
    "search_fields",
    "list_per_page",
    "list_max_show_all",
    "show_full_result_count",
    "actions",
    "actions_on_top",
    "actions_on_bottom",
)


def _list_admin(model_admin, payload):
    """Apply list configuration to a view-local copy of the hosting admin."""
    configured = copy(model_admin)
    configured.list_filter = payload.get("list_filter", ())
    configured.search_fields = payload.get("search_fields", ())
    for name in _LIST_CONFIG_KEYS:
        if name in payload:
            setattr(configured, name, payload[name])
    if "actions" in payload:
        allowed = {
            action.__name__ if callable(action) else action
            for action in payload["actions"] or ()
        }
        get_actions = configured.get_actions

        def list_actions(request, _allowed=allowed, _get_actions=get_actions):
            return {
                name: value
                for name, value in _get_actions(request).items()
                if name in _allowed
            }

        configured.get_actions = list_actions
    return configured


class CustomChangeList(ChangeList):
    """ChangeList with an injected queryset."""

    def __init__(self, *args, queryset=None, **kwargs):
        self._custom_queryset = queryset
        super().__init__(*args, **kwargs)

    def get_queryset(self, request, exclude_parameters=None):
        if self._custom_queryset is None:
            return super().get_queryset(request, exclude_parameters)
        self.root_queryset = self._custom_queryset
        if not self.list_filter and not self.search_fields:
            return self._custom_queryset
        self.model = self._custom_queryset.model
        self.lookup_opts = self.model._meta
        (
            self.filter_specs,
            self.has_filters,
            remaining_lookup_params,
            may_have_duplicates,
            self.has_active_filters,
        ) = self.get_filters(request)
        queryset = self._apply_filter_specs(request, exclude_parameters)
        if remaining_lookup_params:
            try:
                queryset = queryset.filter(
                    # django-stubs misstates get_filters() lookup value types.
                    build_q_object_from_lookup_parameters(remaining_lookup_params)  # type: ignore[arg-type]
                )
            except (FieldError, TypeError, ValueError) as exc:
                raise IncorrectLookupParameters(exc) from exc
        if self.search_fields:
            queryset, search_duplicates = self.model_admin.get_search_results(
                request, queryset, self.query
            )
            may_have_duplicates |= search_duplicates
        self.clear_all_filters_qs = self.get_query_string(
            new_params=remaining_lookup_params,
            remove=self.get_filters_params(),
        )
        return queryset.distinct() if may_have_duplicates else queryset

    def _apply_filter_specs(self, request, exclude_parameters):
        queryset = self.root_queryset
        for spec in self.filter_specs:
            if spec.expected_parameters() == exclude_parameters:
                continue
            filtered = spec.queryset(request, queryset)
            if filtered is not None:
                queryset = filtered
        return queryset


def build_changelist(
    *,
    request,
    model_admin,
    queryset,
    list_display,
    list_filter,
    search_fields,
):
    list_display_links = model_admin.list_display_links
    if list_display_links is None and list_display:
        list_display_links = (list_display[0],)

    # Use model_admin's model for breadcrumbs/URLs; queryset may have a different model
    model = model_admin.model

    cl = CustomChangeList(
        request,
        model,
        list_display,
        list_display_links,
        list_filter,
        model_admin.date_hierarchy,
        search_fields,
        model_admin.list_select_related,
        model_admin.list_per_page,
        model_admin.list_max_show_all,
        model_admin.list_editable,
        model_admin,
        model_admin.sortable_by,
        getattr(model_admin, "search_help_text", None),
        queryset=queryset,
    )

    cl.get_results(request)
    if not hasattr(cl, "formset"):
        cl.formset = None
    return cl


class ListViewMixin(ViewGenerator):
    """Mixin for list view generation."""

    def generate_admin_custom_list_view(
        self,
        view_func: Callable,
        label: str,
        *,
        template_name: str = "admin_boost/change_list.html",
        path_fragment: str | None = None,
        requires_object: bool = False,
        permission: str = "view",
        hidden: bool = False,
    ) -> Callable:
        def render_list_view(request, obj, payload):
            queryset = payload.get("queryset")

            if queryset is None:
                queryset = self.model_admin.model.objects.none()
            elif queryset.model is not self.model_admin.model:
                opts = queryset.model._meta
                if not request.user.has_perm(
                    f"{opts.app_label}.view_{opts.model_name}"
                ):
                    raise PermissionDenied

            list_display = payload.get("list_display", self.model_admin.list_display)
            list_filter = payload.get("list_filter", ())
            search_fields = payload.get("search_fields", ())
            model_admin = _list_admin(self.model_admin, payload)

            try:
                cl = build_changelist(
                    request=request,
                    model_admin=model_admin,
                    queryset=queryset,
                    list_display=list_display,
                    list_filter=list_filter,
                    search_fields=search_fields,
                )
            except IncorrectLookupParameters:
                return HttpResponseBadRequest(_("Invalid list filter parameters."))

            action_form = None
            media = model_admin.media
            if "actions" in payload and model_admin.get_actions(request):
                action_form = model_admin.action_form(auto_id=None)
                action_form.fields["action"].choices = model_admin.get_action_choices(
                    request
                )
                media += action_form.media

            context = self._build_base_context(request, obj)
            context.update(
                {
                    "title": label,
                    "cl": cl,
                    "media": media,
                    "has_filters": bool(cl.has_filters),
                    "has_active_filters": cl.has_active_filters,
                    "preserved_filters": self.model_admin.get_preserved_filters(
                        request
                    ),
                    "action_form": action_form,
                    "actions_on_top": model_admin.actions_on_top,
                    "actions_on_bottom": model_admin.actions_on_bottom,
                    "actions_selection_counter": model_admin.actions_selection_counter,
                    "selection_note": _("0 of %(cnt)s selected")
                    % {"cnt": len(cl.result_list)},
                }
            )

            context.update(
                {
                    k: v
                    for k, v in payload.items()
                    if k != "queryset" and k not in _LIST_CONFIG_KEYS
                }
            )

            request.current_app = self.model_admin.admin_site.name
            return TemplateResponse(request, template_name, context)

        def wrapper(request, object_id=None, *args, **kwargs):
            obj, redirect = self._check_permissions(
                request,
                object_id if requires_object else None,
                permission=permission,
                require_change=request.method == "POST",
            )
            if redirect:
                return redirect

            payload = (
                view_func(request, obj, *args, **kwargs)
                if requires_object
                else view_func(request, *args, **kwargs)
            )

            if isinstance(payload, (HttpResponse, HttpResponseBase)):
                return payload

            return render_list_view(request, obj, payload or {})

        path = path_fragment or view_func.__name__.replace("_", "-")
        wrapper._admin_boost_config = {  # type: ignore[attr-defined]
            "label": label,
            "path_fragment": path,
            "permission": permission,
            "view_type": "list",
            "requires_object": requires_object,
            "show_in_object_tools": not hidden,
        }

        return wrapper
