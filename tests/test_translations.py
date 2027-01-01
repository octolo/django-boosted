import gettext
from pathlib import Path

from django.utils.translation import override

import django_boosted
from django_boosted.models import AuditMixin

FIELDS = {field.name: field for field in AuditMixin._meta.local_fields}
LOCALE = Path(django_boosted.__file__).parent / "locale"


class Note(AuditMixin):
    class Meta:
        app_label = "app"
        managed = False


def test_english_is_the_default_and_french_is_available():
    label = FIELDS["created_at"].verbose_name

    assert str(label) == "created at"
    with override("fr"):
        assert str(label) == "créé le"


def test_audit_labels_need_no_migration():
    fields = {field.name: field for field in Note._meta.local_fields}
    for name in FIELDS:
        field = fields[name]
        assert str(field.verbose_name) == name.replace("_", " ")
        assert "verbose_name" not in field.deconstruct()[3]


def test_every_text_has_a_compiled_translation():
    folder = LOCALE / "fr" / "LC_MESSAGES"
    source = (folder / "django.po").read_text(encoding="utf-8")
    with (folder / "django.mo").open("rb") as compiled:
        catalog = gettext.GNUTranslations(compiled)

    texts = [block for block in source.split("\n\n")[1:] if "msgid" in block]
    assert texts
    for text in texts:
        assert not text.rstrip().endswith('msgstr ""'), text
        assert "#, fuzzy" not in text, text
    assert len(catalog._catalog) == len(texts) + 1  # type: ignore[attr-defined]
