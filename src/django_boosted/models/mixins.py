"""Model mixins for django-boosted."""

from typing import TypeVar

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from django_boosted.models.fields import AuditUserField

FORMAT_FIELDS = getattr(
    settings, "DJANGO_BOOSTED_AUDIT_USER_FORMAT_FIELDS", ("pk", "username")
)
SEPARATOR = getattr(settings, "DJANGO_BOOSTED_AUDIT_USER_SEPARATOR", "_")


_Field = TypeVar("_Field", bound=models.Field)


def _labelled(field: _Field, label) -> _Field:
    """Give a field a translated label that stays out of the migrations.

    As an argument, ``verbose_name`` would require a migration from every project.
    """
    field.verbose_name = label
    return field


class AuditMixin(models.Model):
    """Add created and updated user and timestamp fields.

    created_by and updated_by store a concatenation of user attributes.
    Default format: ('pk', 'username') joined with '_'.
    Override audit_user_format and audit_user_separator on the model.
    """

    created_by = _labelled(
        AuditUserField(
            format_fields=FORMAT_FIELDS, separator=SEPARATOR, mode="created"
        ),
        _("created by"),
    )
    updated_by = _labelled(
        AuditUserField(
            format_fields=FORMAT_FIELDS, separator=SEPARATOR, mode="updated"
        ),
        _("updated by"),
    )
    created_at = _labelled(
        models.DateTimeField(auto_now_add=True, null=True, blank=True),
        _("created at"),
    )
    updated_at = _labelled(
        models.DateTimeField(auto_now=True, null=True, blank=True), _("updated at")
    )

    class Meta:
        abstract = True
