import pytest
from django.template import Context, Template
from django.test import override_settings
from django.utils.safestring import SafeString

from django_boosted import AdminBoostFormat, icon
from django_boosted.admin.icons import get_icon_templates


def test_unicode_icon_renders_character_and_html_code():
    rendered = icon("unicode", "&#127757;", title="Earth")

    assert isinstance(rendered, SafeString)
    assert "boost-icon-unicode" in rendered
    assert "🌍" in rendered
    assert 'title="Earth"' in rendered
    assert "&#127757;" not in rendered


def test_unicode_icon_escapes_markup():
    rendered = icon("unicode", "<script>alert(1)</script>")

    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered


def test_html_icon_inserts_trusted_markup():
    rendered = icon("html", "<strong>ok</strong>")

    assert rendered == "<strong>ok</strong>"


def test_html_icon_wraps_when_attributes_are_given():
    rendered = icon("html", "&check;", class_="ok", style="color:green")

    assert "boost-icon-html" in rendered
    assert 'class="boost-icon boost-icon-html ok"' in rendered
    assert 'style="color:green"' in rendered
    assert "&check;" in rendered


def test_material_icon_renders_kwargs_and_extra_attributes():
    rendered = icon(
        "material",
        "search",
        class_="md-18",
        style="color:#205067",
        title="Search",
        data_icon="search",
    )

    assert 'class="material-icons md-18"' in rendered
    assert 'style="color:#205067"' in rendered
    assert 'title="Search"' in rendered
    assert 'data-icon="search"' in rendered
    assert ">search</span>" in rendered


def test_css_class_alias_is_accepted():
    rendered = icon("material", "public", css_class="md-18")

    assert 'class="material-icons md-18"' in rendered


def test_admin_boost_format_exposes_icon():
    rendered = AdminBoostFormat.icon("material", "public")

    assert 'class="material-icons"' in rendered
    assert ">public</span>" in rendered


def test_unknown_icon_system_raises():
    with pytest.raises(ValueError, match="Unknown icon system 'missing'"):
        icon("missing", "search")


@override_settings(DJANGO_BOOSTED_ICONS={})
def test_default_icon_systems_exclude_material():
    templates = get_icon_templates()

    assert set(templates) == {"unicode", "html"}
    with pytest.raises(ValueError, match="Unknown icon system 'material'"):
        icon("material", "search")


@override_settings(DJANGO_BOOSTED_ICONS=["material"])
def test_icon_settings_must_be_a_mapping():
    with pytest.raises(TypeError, match="DJANGO_BOOSTED_ICONS must be a mapping"):
        get_icon_templates()


@override_settings(DJANGO_BOOSTED_ICONS={"broken": {}})
def test_icon_system_dict_requires_template():
    with pytest.raises(ValueError, match="must define a 'template'"):
        get_icon_templates()


@override_settings(DJANGO_BOOSTED_ICONS={"": "{{ icon }}", "  ": "{{ icon }}"})
def test_blank_icon_system_names_are_ignored():
    templates = get_icon_templates()

    assert "" not in templates
    assert "unicode" in templates


def test_boolean_and_empty_icon_attributes():
    rendered = icon(
        "material",
        "search",
        hidden=True,
        disabled=False,
        data_empty=None,
    )

    assert " hidden" in rendered
    assert "disabled" not in rendered
    assert "data-empty" not in rendered


@override_settings(DJANGO_BOOSTED_ICONS={"file": "test_icons/unicode.html"})
def test_icon_system_can_use_a_template_name():
    rendered = icon("file", "★")

    assert rendered.strip() == "★"


@override_settings(
    DJANGO_BOOSTED_ICONS={
        "fa": '<i class="fa-solid fa-{{ icon }} {{ class }}"></i>',
        "material": {
            "template": '<span class="material-symbols-outlined">{{ icon }}</span>'
        },
    }
)
def test_settings_can_add_and_override_icon_systems():
    templates = get_icon_templates()
    custom = icon("fa", "check", class_="lg")
    overridden = icon("material", "search")

    assert "unicode" in templates
    assert custom == '<i class="fa-solid fa-check lg"></i>'
    assert overridden == '<span class="material-symbols-outlined">search</span>'


def test_sample_settings_register_font_awesome():
    templates = get_icon_templates()
    rendered = icon("fa", "globe", class_="fa-lg", title="World")

    assert "fa" in templates
    assert 'class="fa-solid fa-globe fa-lg"' in rendered
    assert 'title="World"' in rendered


def test_boost_icon_template_tag():
    rendered = Template(
        '{% load boosted_tags %}{% boost_icon "material" "search" class="md-18" %}'
    ).render(Context())

    assert 'class="material-icons md-18"' in rendered
    assert ">search</span>" in rendered


def test_country_admin_renders_icon_preview():
    from django.contrib.admin.sites import site

    from tests.app.admin.country import CountryAdmin
    from tests.app.models import Country

    model_admin = site._registry[Country]
    assert isinstance(model_admin, CountryAdmin)
    rendered = str(model_admin.icon_preview(Country(name="France")))

    assert "boost-icon-unicode" in rendered
    assert "🌍" in rendered
    assert 'class="material-icons"' in rendered
    assert ">public</span>" in rendered
    assert 'class="fa-solid fa-globe"' in rendered
    assert "white-space:nowrap" in rendered
    assert 'title="France"' in rendered
