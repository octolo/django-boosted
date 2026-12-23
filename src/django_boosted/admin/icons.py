"""Generic icon rendering for django-boosted."""

from __future__ import annotations

from html import unescape
from typing import Any

from django.conf import settings
from django.template import Context, Template
from django.template.loader import get_template
from django.utils.html import format_html, format_html_join
from django.utils.safestring import SafeString, mark_safe

DEFAULT_ICON_TEMPLATES: dict[str, str] = {
    "unicode": (
        '<span class="boost-icon boost-icon-unicode'
        '{% if class %} {{ class }}{% endif %}"'
        '{% if style %} style="{{ style }}"{% endif %}'
        '{% if title %} title="{{ title }}"{% endif %}'
        "{{ attrs }}>{{ icon }}</span>"
    ),
    "html": (
        "{% if class or style or title or attrs %}"
        '<span class="boost-icon boost-icon-html'
        '{% if class %} {{ class }}{% endif %}"'
        '{% if style %} style="{{ style }}"{% endif %}'
        '{% if title %} title="{{ title }}"{% endif %}'
        "{{ attrs }}>{{ icon|safe }}</span>"
        "{% else %}{{ icon|safe }}{% endif %}"
    ),
}

_RESERVED_ATTRS = frozenset({"class", "style", "title", "attrs", "icon", "system"})


def get_icon_templates() -> dict[str, str]:
    """Return built-in icon templates merged with ``DJANGO_BOOSTED_ICONS``.

    Returns:
        Mapping of icon system name to a Django template string or template name.

    Raises:
        TypeError: If ``DJANGO_BOOSTED_ICONS`` is not a mapping.
        ValueError: If a configured system does not define a template.
    """
    templates = dict(DEFAULT_ICON_TEMPLATES)
    configured = getattr(settings, "DJANGO_BOOSTED_ICONS", None) or {}
    if not isinstance(configured, dict):
        raise TypeError(
            "DJANGO_BOOSTED_ICONS must be a mapping of system name to template."
        )
    for name, value in configured.items():
        system = str(name).strip()
        if not system:
            continue
        if isinstance(value, dict):
            template = value.get("template")
            if not template:
                raise ValueError(f"Icon system {system!r} must define a 'template'.")
            templates[system] = str(template)
        else:
            templates[system] = str(value)
    return templates


def _normalize_kwargs(kwargs: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(kwargs)
    class_value = normalized.pop("class_", None)
    css_class = normalized.pop("css_class", None)
    if "class" not in normalized:
        if class_value is not None:
            normalized["class"] = class_value
        elif css_class is not None:
            normalized["class"] = css_class
    return normalized


def _html_attrs(attrs: dict[str, Any]) -> SafeString:
    pairs: list[tuple[str, Any]] = []
    flags: list[str] = []
    for key, value in attrs.items():
        if value is None or value is False:
            continue
        attr_name = str(key).replace("_", "-")
        if value is True:
            flags.append(attr_name)
            continue
        pairs.append((attr_name, value))
    html = format_html_join("", ' {}="{}"', pairs)
    if flags:
        html = format_html(
            "{}{}",
            html,
            format_html_join("", " {}", ((flag,) for flag in flags)),
        )
    return format_html("{}", html)


def _is_inline_template(template_ref: str) -> bool:
    return "{{" in template_ref or "{%" in template_ref or "<" in template_ref


def _render_template(template_ref: str, context: dict[str, Any]) -> str:
    if _is_inline_template(template_ref):
        return Template(template_ref).render(Context(context))
    return get_template(template_ref).render(context)


def icon(system: str, name: object, **kwargs: Any) -> SafeString:
    """Render an icon for the given system.

    Built-in systems are ``unicode`` and ``html``. Extra systems such as
    ``material`` can be registered in ``DJANGO_BOOSTED_ICONS``. Keyword
    arguments become template context values and leftover HTML attributes.
    Use ``class_`` or ``css_class`` for the HTML class.

    Args:
        system: Icon system name, for example ``"unicode"``.
        name: Icon identifier, unicode character, HTML code, or HTML snippet.
        **kwargs: Extra values such as ``class_``, ``style``, or ``title``.

    Returns:
        Safe HTML for the rendered icon.

    Raises:
        ValueError: If ``system`` is unknown.
    """
    system_name = str(system).strip()
    templates = get_icon_templates()
    try:
        template_ref = templates[system_name]
    except KeyError as exc:
        available = ", ".join(sorted(templates))
        raise ValueError(
            f"Unknown icon system {system_name!r}. Available systems: {available}."
        ) from exc

    icon_value = "" if name is None else str(name)
    if system_name == "unicode":
        icon_value = unescape(icon_value)

    normalized = _normalize_kwargs(kwargs)
    extra_attrs = {
        key: value for key, value in normalized.items() if key not in _RESERVED_ATTRS
    }
    context: dict[str, Any] = {
        "icon": icon_value,
        "system": system_name,
        "class": normalized.get("class") or "",
        "style": normalized.get("style") or "",
        "title": normalized.get("title") or "",
        "attrs": _html_attrs(extra_attrs),
    }
    for key, value in extra_attrs.items():
        context[key] = value
    # Context values are escaped by the Django template engine.
    return mark_safe(_render_template(template_ref, context))  # nosec B308 B703
