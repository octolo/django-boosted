"""Formatting utilities for django-boosted."""

from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

_REVEAL_JS = (
    "const w=this.previousElementSibling,"
    "m=w.querySelector('.boost-secret-mask'),"
    "v=w.querySelector('.boost-secret-value'),"
    "s=v.style.display!=='none';"
    "v.style.display=s?'none':'';"
    "m.style.display=s?'':'none';"
    "this.setAttribute('aria-expanded',String(!s));"
)


def reveal_html(content, mask="••••••••"):
    """Wrap read-only content so it is masked by default with a reveal toggle."""
    return format_html(
        '<span class="boost-reveal">'
        '<span class="boost-secret">'
        '<span class="boost-secret-mask">{}</span>'
        '<span class="boost-secret-value" style="display:none">{}</span>'
        "</span>"
        '<button type="button" class="boost-reveal-toggle" aria-label="{}" '
        'aria-expanded="false" onclick="' + _REVEAL_JS + '">'
        '<img src="{}" alt="">'
        "</button>"
        "</span>",
        mask,
        content,
        _("Reveal"),
        static("admin/img/icon-viewlink.svg"),
    )


def boolean_icon_html(value):
    """Return the HTML image (admin icon) for a boolean value."""
    is_ok = value == "✓" if isinstance(value, str) else bool(value)
    icon = "icon-yes.svg" if is_ok else "icon-no.svg"
    return format_html(
        '<img src="{}" alt="{}">',
        static(f"admin/img/{icon}"),
        _("Yes") if is_ok else _("No"),
    )


def _prepend_icon(icon: str | None, content: str) -> str:
    if not icon:
        return content
    return format_html("{}{}", icon, content)


def format_label(
    text: str,
    label_type: str = "info",
    size: str | None = None,
    link: str | None = None,
    style: str | None = None,
    *,
    icon: str | None = None,
) -> str:
    """Return a colored admin label, optionally prefixed with an icon.

    Args:
        text: Label text.
        label_type: Color name such as ``success`` or ``danger``.
        size: Optional ``small`` or ``big``.
        link: Optional URL that turns the label into a link.
        style: Optional inline CSS.
        icon: Optional HTML from ``icon()`` rendered before the text.
    """
    classes = ["boost-label"]
    valid_types = [
        "success",
        "info",
        "warning",
        "danger",
        "primary",
        "secondary",
        "default",
    ]
    if label_type.lower() in valid_types:
        classes.append(label_type.lower())
    else:
        classes.append("info")
    if size and size.lower() in ["small", "big"]:
        classes.append(size.lower())
    if link:
        classes.append("link")
    css_class = " ".join(classes)
    tag = "a" if link else "span"
    content = _prepend_icon(icon, text)
    if link and style:
        return format_html(
            '<{} href="{}" class="{}" style="{}">{}</{}>',
            tag,
            link,
            css_class,
            style,
            content,
            tag,
        )
    if link:
        return format_html(
            '<{} href="{}" class="{}">{}</{}>', tag, link, css_class, content, tag
        )
    if style:
        return format_html(
            '<{} class="{}" style="{}">{}</{}>', tag, css_class, style, content, tag
        )
    return format_html('<{} class="{}">{}</{}>', tag, css_class, content, tag)


def format_text(
    text: str,
    text_type: str = "info",
    link: str | None = None,
    style: str | None = None,
    *,
    icon: str | None = None,
) -> str:
    """Return colored admin text, optionally prefixed with an icon.

    Args:
        text: Text content.
        text_type: Color name such as ``success`` or ``danger``.
        link: Optional URL that turns the text into a link.
        style: Optional inline CSS.
        icon: Optional HTML from ``icon()`` rendered before the text.
    """
    classes = ["boost-text"]
    valid_types = [
        "success",
        "info",
        "warning",
        "danger",
        "primary",
        "secondary",
        "default",
    ]
    if text_type.lower() in valid_types:
        classes.append(text_type.lower())
    else:
        classes.append("info")
    if link:
        classes.append("link")
    css_class = " ".join(classes)
    tag = "a" if link else "span"
    content = _prepend_icon(icon, text)
    if link and style:
        return format_html(
            '<{} href="{}" class="{}" style="{}">{}</{}>',
            tag,
            link,
            css_class,
            style,
            content,
            tag,
        )
    if link:
        return format_html(
            '<{} href="{}" class="{}">{}</{}>', tag, link, css_class, content, tag
        )
    if style:
        return format_html(
            '<{} class="{}" style="{}">{}</{}>', tag, css_class, style, content, tag
        )
    return format_html('<{} class="{}">{}</{}>', tag, css_class, content, tag)


def format_status(
    name: str, status: bool, style: str | None = None, link: str | None = None
) -> str:
    icon = "✓" if status else "✗"
    status_class = "success" if status else "error"
    content = format_html(
        '<span class="boost-status {}" style="{}">{}</span> <code>{}</code>',
        status_class,
        style,
        icon,
        name,
    )
    if not link:
        return format_html("<span>{}</span>", content)
    return format_html(
        '<a href="{}">{}</a>',
        link,
        content,
    )


def format_progress(done: int, total: int, text: str | None = None) -> str:
    """Return a progress bar, with its figures.

    Args:
        done: How many items are finished.
        total: How many there are. The bar shows no position when it is zero.
        text: Text to show instead of ``3 / 10``.
    """
    if not total:
        bar = format_html('<progress class="{}"></progress>', "boost-progress")
        return format_html("{} {}", bar, text) if text else bar
    return format_html(
        '<progress class="boost-progress" max="{}" value="{}"></progress> {}',
        total,
        min(max(done, 0), total),
        f"{done} / {total}" if text is None else text,
    )


def format_with_help_text(
    html_content: str,
    help_text: str | None = None,
    *,
    icon: str | None = None,
) -> str:
    """Return content with an optional subtitle and leading icon.

    Args:
        html_content: Main HTML or text.
        help_text: Optional subtitle rendered under the main content.
        icon: Optional HTML from ``icon()`` rendered before the main content.
    """
    if icon and help_text:
        return format_html(
            '<span class="boost-with-help">{}'
            '<span class="boost-with-help-content">{}</span>'
            '<small class="help">{}</small></span>',
            icon,
            html_content,
            help_text,
        )
    if icon:
        html_content = format_html(
            '<span class="boost-with-icon">{}{}</span>',
            icon,
            html_content,
        )
    if help_text:
        return format_html(
            '{}<br><small class="help">{}</small>', html_content, help_text
        )
    return html_content
