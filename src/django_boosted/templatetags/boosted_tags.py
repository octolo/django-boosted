"""Template tags for django_boosted."""

from django import VERSION, template

from django_boosted.admin.icons import icon
from django_boosted.admin.index import get_index_views

register = template.Library()


@register.simple_tag(takes_context=True)
def boosted_index_views(context):
    """Return the admin index panel entries visible to the current user."""
    return get_index_views(context.get("request"))


@register.simple_tag
def boost_icon(system, name, **kwargs):
    """Render an icon with the configured icon system."""
    return icon(system, name, **kwargs)


@register.simple_tag
def boost_breadcrumb_list():
    """Django 6.1 renders admin breadcrumbs as an ordered list."""
    return VERSION >= (6, 1)


@register.filter
def getattr_filter(obj, attr_name):
    """Get attribute from object dynamically."""
    return getattr(obj, attr_name, None)


@register.filter
def get_item(dictionary, key):
    """Get item from dictionary dynamically."""
    if dictionary is None:
        return None
    return dictionary.get(key)
