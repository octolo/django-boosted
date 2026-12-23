"""Confirm view generator for django-boosted."""

from __future__ import annotations

from collections.abc import Callable

from django.http import HttpResponse, HttpResponseBase
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext_lazy as _

from .base import ViewGenerator

_CONFIRM_BUTTON_CLASSES = {
    "default",
    "success",
    "info",
    "warning",
    "danger",
    "primary",
    "secondary",
}


def _sanitize_confirm_class(value: object) -> str:
    name = str(value or "default")
    if name in _CONFIRM_BUTTON_CLASSES:
        return name
    return "default"


def _sanitize_extra_confirms(extras: object) -> list[dict]:
    sanitized: list[dict] = []
    if not isinstance(extras, (list, tuple)):
        return sanitized
    for extra in extras:
        if not isinstance(extra, dict):
            continue
        item = dict(extra)
        item["class"] = _sanitize_confirm_class(item.get("class"))
        sanitized.append(item)
    return sanitized


def _safe_redirect_url(request, fallback: str) -> str:
    referer = request.META.get("HTTP_REFERER")
    if referer:
        url = request.build_absolute_uri(referer)
        if url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}):
            return referer
    return fallback


def _call_confirm_view(
    view_func,
    request,
    obj,
    requires_object,
    args,
    kwargs,
    *,
    confirmed=False,
):
    call_args = (request, obj, *args) if requires_object else (request, *args)
    call_kwargs = dict(kwargs)
    if confirmed:
        call_kwargs["confirmed"] = True
    return view_func(*call_args, **call_kwargs)


class ConfirmViewMixin(ViewGenerator):
    """Mixin for confirm view generation."""

    def generate_admin_custom_confirm_view(
        self,
        view_func: Callable,
        label: str,
        *,
        template_name: str = "admin_boost/confirm.html",
        path_fragment: str | None = None,
        requires_object: bool = False,
        permission: str = "view",
        hidden: bool = False,
    ) -> Callable:

        def wrapper(request, object_id=None, *args, **kwargs):
            obj, redirect_response = self._check_permissions(
                request,
                object_id if requires_object else None,
                permission=permission,
                require_change=request.method == "POST",
            )
            if redirect_response:
                return redirect_response

            if request.method == "POST":
                action = request.POST.get("action")
                opts = self.model_admin.model._meta
                fallback = reverse(
                    f"admin:{opts.app_label}_{opts.model_name}_changelist",
                    current_app=self.model_admin.admin_site.name,
                )
                if action:
                    result = _call_confirm_view(
                        view_func,
                        request,
                        obj,
                        requires_object,
                        args,
                        kwargs,
                        confirmed=True,
                    )
                    if isinstance(result, (HttpResponse, HttpResponseBase)):
                        return result
                return redirect(_safe_redirect_url(request, fallback))

            payload = _call_confirm_view(
                view_func,
                request,
                obj,
                requires_object,
                args,
                kwargs,
            )

            if isinstance(payload, (HttpResponse, HttpResponseBase)):
                return payload

            confirm_message = payload.get("confirm", _("Are you sure?"))
            choices = payload.get("choices", [_("Confirm"), _("Cancel")])
            extra_confirms = _sanitize_extra_confirms(payload.get("extra_confirms"))

            context = self._build_base_context(request, obj)
            context.update(
                {
                    "title": label,
                    "confirm_message": confirm_message,
                    "confirm_choice": choices[0] if len(choices) > 0 else _("Confirm"),
                    "cancel_choice": choices[1] if len(choices) > 1 else _("Cancel"),
                    "confirm_class": _sanitize_confirm_class(
                        payload.get("confirm_class")
                    ),
                    "extra_confirms": extra_confirms,
                    "media": self.model_admin.media,
                }
            )

            if payload:
                excluded = [
                    "confirm",
                    "choices",
                    "confirm_class",
                    "extra_confirms",
                ]
                context.update({k: v for k, v in payload.items() if k not in excluded})

            request.current_app = self.model_admin.admin_site.name
            return TemplateResponse(request, template_name, context)

        path_fragment = path_fragment or view_func.__name__.replace("_", "-")
        wrapper._admin_boost_config = {  # type: ignore[attr-defined]
            "label": label,
            "path_fragment": path_fragment,
            "permission": permission,
            "view_type": "confirm",
            "requires_object": requires_object,
            "show_in_object_tools": not hidden,
        }
        return wrapper
