import secrets

import pytest
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.db.models.functions import Length
from django.template.response import TemplateResponse
from django.test import Client as DjangoClient
from django.test import RequestFactory
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from django_boosted.admin.views import ViewGenerator
from django_boosted.decorators import (
    AdminBoostViewConfig,
    admin_boost_link,
    admin_boost_view,
)
from tests.app.admin.country import CountryAdmin
from tests.app.models import Campus, City, Country


@pytest.fixture()
def superuser(db):
    User = get_user_model()
    return User.objects.create_superuser(  # type: ignore[attr-defined]
        username="admin",
        email="admin@example.com",
        password=secrets.token_urlsafe(16),
    )


@pytest.fixture()
def admin_client(superuser):
    client = DjangoClient()
    client.force_login(superuser)
    return client


@pytest.fixture()
def staff_user(db):
    User = get_user_model()
    return User.objects.create_user(  # type: ignore[attr-defined]
        username="staff",
        email="staff@example.com",
        password=secrets.token_urlsafe(16),
        is_staff=True,
    )


@pytest.fixture()
def plain_user(db):
    User = get_user_model()
    return User.objects.create_user(  # type: ignore[attr-defined]
        username="joe",
        email="joe@example.com",
        password=secrets.token_urlsafe(16),
    )


def _client(user):
    client = DjangoClient()
    client.force_login(user)
    return client


@pytest.mark.django_db()
def test_boost_view_renders_context(admin_client):
    country_obj = Country.objects.create(name="Alice")
    url = reverse(
        "admin:tests_app_country_custom_message_object_view", args=[country_obj.pk]
    )

    response = admin_client.get(url)

    assert response.status_code == 200
    content = response.content.decode()
    assert f"This is a custom message object view for {country_obj}" in content


@pytest.mark.django_db()
def test_json_object_view_returns_json(admin_client):
    country = Country.objects.create(name="France")
    url = reverse("admin:tests_app_country_custom_json_object_view", args=[country.pk])

    response = admin_client.get(url)

    assert response.status_code == 200
    assert response.json() == {"object_json": {"name": "Custom 1", "id": 1}}


@pytest.mark.django_db()
def test_form_object_view_renders_form(admin_client):
    country = Country.objects.create(name="France")
    url = reverse("admin:tests_app_country_custom_form_object_view", args=[country.pk])

    response = admin_client.get(url)

    assert response.status_code == 200
    assert 'name="name"' in response.content.decode()


@pytest.mark.django_db()
def test_list_object_view_renders_queryset(admin_client):
    country = Country.objects.create(name="France")
    url = reverse("admin:tests_app_country_custom_list_object_view", args=[country.pk])

    response = admin_client.get(url)

    assert response.status_code == 200
    assert "France" in response.content.decode()


@pytest.mark.django_db()
def test_list_filters_apply_to_injected_annotations_and_preserve_scope(superuser):
    class MinimumLengthFilter(admin.SimpleListFilter):
        title = "Minimum name length"
        parameter_name = "minimum_length"

        def lookups(self, request, model_admin):
            return [("6", "At least six characters")]

        def queryset(self, request, queryset):
            value = self.value()
            if value is None:
                return queryset
            return queryset.filter(name_length__gte=int(value))

    france = Country.objects.create(name="France")
    italy = Country.objects.create(name="Italy")
    Country.objects.create(name="Germany")
    model_admin = admin.site._registry[Country]
    queryset = (
        Country.objects.filter(pk__in=[france.pk, italy.pk])
        .annotate(name_length=Length("name"))
        .order_by("-pk")
    )
    view = ViewGenerator(model_admin).generate_admin_custom_list_view(
        lambda request: {
            "queryset": queryset,
            "list_display": ["name"],
            "list_filter": [MinimumLengthFilter],
        },
        "Filtered countries",
    )
    request = RequestFactory().get("/", {"minimum_length": "6"})
    request.user = superuser

    response = view(request)
    response.render()

    changelist = response.context_data["cl"]
    assert changelist.result_count == 1
    assert changelist.full_result_count == 2
    assert list(changelist.result_list) == [france]
    assert changelist.has_active_filters
    assert 'id="changelist-filter"' in response.content.decode()
    assert "At least six characters" in response.content.decode()

    request = RequestFactory().get("/")
    request.user = superuser
    response = view(request)
    assert list(response.context_data["cl"].result_list) == [italy, france]
    assert not response.context_data["cl"].has_active_filters


@pytest.mark.django_db()
def test_cross_model_list_uses_injected_model_for_field_filters(superuser):
    france = Country.objects.create(name="France")
    germany = Country.objects.create(name="Germany")
    paris = City.objects.create(name="Paris", country=france)
    City.objects.create(name="Berlin", country=germany)
    model_admin = admin.site._registry[Country]
    view = ViewGenerator(model_admin).generate_admin_custom_list_view(
        lambda request: {
            "queryset": City.objects.all(),
            "list_display": ["name"],
            "list_filter": ["country"],
        },
        "Filtered cities",
    )
    request = RequestFactory().get("/", {"country__id__exact": str(france.pk)})
    request.user = superuser

    response = view(request)
    response.render()

    changelist = response.context_data["cl"]
    assert changelist.result_count == 1
    assert list(changelist.result_list) == [paris]
    assert changelist.opts is Country._meta
    assert changelist.lookup_opts is City._meta
    assert "Berlin" not in response.content.decode()

    request = RequestFactory().get("/", {"country__id__exact": "invalid"})
    request.user = superuser
    assert view(request).status_code == 400


@pytest.mark.django_db()
def test_list_configuration_is_local_and_search_uses_payload_fields(superuser):
    class IdSearchAdmin(admin.ModelAdmin):
        search_fields = ["id"]

    france = Country.objects.create(name="France")
    finland = Country.objects.create(name="Finland")
    italy = Country.objects.create(name="Italy")
    Country.objects.create(name="Faraway outside scope")
    model_admin = IdSearchAdmin(Country, admin.site)
    original_page_size = model_admin.list_per_page
    original_search_fields = model_admin.search_fields
    original_display_links = model_admin.list_display_links
    view = ViewGenerator(model_admin).generate_admin_custom_list_view(
        lambda request: {
            "queryset": Country.objects.filter(
                pk__in=[france.pk, finland.pk, italy.pk]
            ).order_by("-pk"),
            "list_display": ["name"],
            "list_display_links": None,
            "search_fields": ["name"],
            "list_per_page": 1,
            "show_full_result_count": False,
        },
        "Searchable countries",
    )
    request = RequestFactory().get("/", {"q": "F"})
    request.user = superuser

    response = view(request)
    response.render()

    changelist = response.context_data["cl"]
    assert changelist.result_count == 2
    assert changelist.full_result_count is None
    assert changelist.multi_page
    assert changelist.list_display_links == ("name",)
    assert list(changelist.result_list) == [finland]
    assert changelist.model_admin is not model_admin
    assert model_admin.list_per_page == original_page_size
    assert model_admin.search_fields == original_search_fields
    assert model_admin.list_display_links == original_display_links
    assert model_admin.show_full_result_count

    request = RequestFactory().get("/", {"q": "F", "p": "2"})
    request.user = superuser
    assert list(view(request).context_data["cl"].result_list) == [france]


@pytest.mark.django_db()
def test_list_configuration_can_publish_actions(superuser):
    Country.objects.create(name="France")
    model_admin = admin.site._registry[Country]

    @admin.action(description="Save all")
    def save_all(modeladmin, request, queryset):
        return None

    view = ViewGenerator(model_admin).generate_admin_custom_list_view(
        lambda request: {
            "queryset": Country.objects.all(),
            "list_display": ["name"],
            "actions": [save_all],
            "actions_on_top": True,
            "actions_on_bottom": False,
        },
        "Countries",
    )
    request = RequestFactory().get("/")
    request.user = superuser

    response = view(request)
    response.render()

    html = response.content.decode()
    changelist = response.context_data["cl"]
    assert "save_all" in changelist.model_admin.get_actions(request)
    assert "delete_selected" not in changelist.model_admin.get_actions(request)
    assert response.context_data["actions_on_top"] is True
    assert "Save all" in html
    assert "Delete selected" not in html
    assert "save_all" not in model_admin.get_actions(request)


@pytest.mark.django_db()
def test_sample_filtered_list_view_exposes_native_configuration(admin_client):
    france = Country.objects.create(name="France")
    Country.objects.create(name="Germany")
    Country.objects.create(name="Fiji")
    url = reverse("admin:tests_app_country_filtered_list_view")

    response = admin_client.get(url, {"country_name_length": "5", "q": "F"})

    assert response.status_code == 200
    changelist = response.context["cl"]
    assert list(changelist.result_list) == [france]
    assert changelist.result_count == 1
    assert changelist.list_per_page == 10
    assert changelist.full_result_count is None
    assert len(changelist.filter_specs) == 2
    content = response.content.decode()
    assert "At least five characters" in content
    assert "Name length" in content
    assert admin.site._registry[Country].show_full_result_count
    changelist_response = admin_client.get(
        reverse("admin:tests_app_country_changelist")
    )
    assert "Filtered list example" in changelist_response.content.decode()

    assert admin_client.get(url, {"country_name_length": "invalid"}).status_code == 400


@pytest.mark.django_db()
def test_redirect_view(admin_client):
    """Redirect view returns 302 and redirects to the expected URL."""
    country_obj = Country.objects.create(name="Bob")
    url = reverse(
        "admin:tests_app_country_custom_redirect_object_view", args=[country_obj.pk]
    )

    response = admin_client.get(url)

    assert response.status_code == 302
    changelist_url = reverse("admin:tests_app_country_changelist")
    assert response.url == changelist_url


@pytest.mark.django_db()
def test_object_tools_button_is_visible(admin_client):
    country_obj = Country.objects.create(name="Bob")
    change_url = reverse("admin:tests_app_country_change", args=[country_obj.pk])

    response = admin_client.get(change_url)

    assert response.status_code == 200
    content = response.content.decode()
    assert "Redirect to changelist" in content


@pytest.mark.django_db()
def test_change_form_breadcrumb_matches_django_markup(admin_client):
    import django

    country_obj = Country.objects.create(name="Breadcrumb")
    change_url = reverse("admin:tests_app_country_change", args=[country_obj.pk])
    content = admin_client.get(change_url).content.decode()

    if django.VERSION >= (6, 1):
        assert '<ol class="breadcrumbs">' in content
        assert 'aria-current="page"' in content
        assert '<div class="breadcrumbs">' not in content
    else:
        assert '<div class="breadcrumbs">' in content
        assert '<ol class="breadcrumbs">' not in content
    assert "Breadcrumb" in content


@pytest.mark.django_db()
def test_direct_object_link_filters_related_admin_list(admin_client):
    france = Country.objects.create(name="France")
    germany = Country.objects.create(name="Germany")
    City.objects.create(name="Paris", country=france)
    City.objects.create(name="Berlin", country=germany)
    change_url = reverse("admin:tests_app_country_change", args=[france.pk])

    response = admin_client.get(change_url)

    city_url = reverse("admin:tests_app_city_changelist")
    filtered_url = f"{city_url}?country__id__exact={france.pk}"
    assert filtered_url in response.content.decode()

    city_response = admin_client.get(filtered_url)
    content = city_response.content.decode()
    assert "Paris" in content
    assert "Berlin" not in content


@pytest.mark.django_db()
@pytest.mark.parametrize(
    ("page", "grouped", "inline"),
    [
        (
            "changelist",
            {"Custom Message View", "All cities", "JSON export", "List export"},
            "Custom JSON View",
        ),
        (
            "change",
            {
                "Custom Message Object View",
                "Cities",
                "JSON export",
                "List export",
            },
            "Custom Json Object View",
        ),
    ],
)
def test_dropdown_tools_are_grouped_with_visible_fallback(
    admin_client, page, grouped, inline
):
    country = Country.objects.create(name="France")
    args = [country.pk] if page == "change" else []
    response = admin_client.get(reverse(f"admin:tests_app_country_{page}", args=args))

    assert {
        item["label"] for item in response.context["boost_dropdown_items"]
    } == grouped
    assert inline in {item["label"] for item in response.context["object_tools_items"]}
    content = response.content.decode()
    assert "data-boost-dropdown-trigger" in content
    assert content.count("data-boost-dropdown-trigger") == 2
    assert content.count("data-boost-dropdown-item") == len(grouped)
    assert [group["label"] for group in response.context["boost_dropdown_groups"]] == [
        "Actions",
        "Export",
    ]
    assert "admin_boost/vendor/js-overlay/js-overlay.js" in content
    for item in response.context["boost_dropdown_items"]:
        assert f'href="{item["url"]}"' in content
        assert item["label"] in content


@pytest.mark.django_db()
def test_dropdown_excludes_links_without_permission_and_is_absent_when_empty(
    staff_user,
):
    country = Country.objects.create(name="France")
    content_type = ContentType.objects.get_for_model(Country)
    staff_user.user_permissions.add(
        Permission.objects.get(content_type=content_type, codename="view_country")
    )
    client = _client(staff_user)
    response = client.get(reverse("admin:tests_app_country_change", args=[country.pk]))
    assert {item["label"] for item in response.context["boost_dropdown_items"]} == {
        "Custom Message Object View",
        "JSON export",
        "List export",
    }

    staff_user.user_permissions.clear()
    city_type = ContentType.objects.get_for_model(City)
    staff_user.user_permissions.add(
        Permission.objects.get(content_type=city_type, codename="view_city")
    )
    response = client.get(reverse("admin:tests_app_city_changelist"))
    assert response.status_code == 200
    assert not response.context.get("boost_dropdown_items")
    assert not response.context.get("boost_dropdown_groups")
    assert b"object_tools_dropdown.js" not in response.content


@pytest.mark.django_db()
def test_dropdown_config_and_extra_context_are_preserved(superuser):
    class ConfigAdmin(CountryAdmin):
        @admin_boost_view(
            "message", "Configured", config=AdminBoostViewConfig(dropdown=True)
        )
        def configured_view(self, request):
            return {"message": "Configured"}

        @admin_boost_view("message", "Hidden", hidden=True, dropdown=True)
        def hidden_view(self, request):
            return {"message": "Hidden"}

        @admin_boost_link("Inline link", requires_object=False)
        def inline_link(self, request):
            return "/inline/"

    model_admin = ConfigAdmin(Country, admin.site)
    config = model_admin.get_boost_view_config("configured_view")
    assert config is not None
    assert config["dropdown"] is True

    request = RequestFactory().get("/")
    request.user = superuser
    assert {"label": "Inline link", "url": "/inline/"} in (
        model_admin.get_boost_list_links(request)
    )
    model_admin.boost_views = ("hidden_view",)
    assert "Hidden" not in {
        item["label"] for item in model_admin.get_boost_list_tools(request)
    }
    response = admin.site._registry[Country].changelist_view(
        request,
        extra_context={
            "object_tools_items": [
                {
                    "label": '<img src=x onerror="alert(1)">',
                    "url": "/?a=1&b=2",
                    "dropdown": True,
                },
                {"label": "Extra link", "url": "/extra/"},
            ]
        },
    )
    assert isinstance(response, TemplateResponse)
    response.render()
    html = response.content.decode()
    assert "&lt;img src=x onerror=&quot;alert(1)&quot;&gt;" in html
    assert 'href="/?a=1&amp;b=2"' in html
    assert response.context_data is not None
    assert {"label": "Extra link", "url": "/extra/"} in response.context_data[
        "object_tools_items"
    ]


@pytest.mark.django_db()
def test_named_dropdown_groups_reuse_the_same_button(superuser):
    class GroupedAdmin(CountryAdmin):
        @admin_boost_view("message", "Export CSV", dropdown=_("Export"))
        def export_csv_view(self, request):
            return {"message": "CSV"}

        @admin_boost_link("Export JSON", requires_object=False, dropdown=_("Export"))
        def export_json_link(self, request):
            return "/export.json"

        @admin_boost_view(
            "message",
            "Configured export",
            config=AdminBoostViewConfig(dropdown=_("Export")),
        )
        def configured_export_view(self, request):
            return {"message": "Configured export"}

        @admin_boost_link("Reports", requires_object=False, dropdown="Reports")
        def reports_link(self, request):
            return "/reports/"

        @admin_boost_view("message", "Default alias", dropdown="actions")
        def default_alias_view(self, request):
            return {"message": "Default alias"}

    model_admin = GroupedAdmin(Country, admin.site)
    request = RequestFactory().get("/")
    request.user = superuser
    export_config = model_admin.get_boost_view_config("export_csv_view")
    configured_config = model_admin.get_boost_view_config("configured_export_view")
    assert export_config is not None
    assert configured_config is not None
    assert str(export_config["dropdown"]) == "Export"
    assert str(configured_config["dropdown"]) == "Export"
    assert {
        item["label"]: str(item["dropdown"])
        for item in model_admin.get_boost_list_links(request)
        if item["label"] in {"Export JSON", "Reports"}
    } == {"Export JSON": "Export", "Reports": "Reports"}

    response = admin.site._registry[Country].changelist_view(
        request,
        extra_context={
            "object_tools_items": [
                {"label": "Export CSV", "url": "/export.csv", "dropdown": _("Export")},
                {
                    "label": "Export JSON",
                    "url": "/export.json",
                    "dropdown": _("Export"),
                },
                {"label": "Reports", "url": "/reports/", "dropdown": "Reports"},
                {"label": "Default alias", "url": "/alias/", "dropdown": "actions"},
            ]
        },
    )
    assert isinstance(response, TemplateResponse)
    response.render()
    assert response.context_data is not None

    groups = {
        group["label"]: {item["label"] for item in group["items"]}
        for group in response.context_data["boost_dropdown_groups"]
    }
    assert groups["Actions"] == {
        "Custom Message View",
        "All cities",
        "Default alias",
    }
    assert groups["Export"] == {
        "JSON export",
        "List export",
        "Export CSV",
        "Export JSON",
    }
    assert groups["Reports"] == {"Reports"}
    html = response.content.decode()
    assert html.count("data-boost-dropdown-trigger") == 3
    assert ">Export</button>" in html
    assert ">Reports</button>" in html


@pytest.mark.django_db()
def test_index_panel_lists_global_views(superuser):
    response = _client(superuser).get(reverse("admin:index"))

    assert response.status_code == 200
    content = response.content.decode()
    assert 'id="boosted-index-views-module"' in content
    assert "Global action" in content
    assert "Global countries" in content
    assert "Global hello" in content  # discovered via boosted_views.py convention


@pytest.mark.django_db()
def test_global_adminform_view_renders_raw_id_fields(superuser):
    url = reverse("admin:django_boosted_boostedview_global_action_view")

    response = _client(superuser).get(url)

    assert response.status_code == 200
    content = response.content.decode()
    assert "vForeignKeyRawIdAdminField" in content
    assert 'id="lookup_id_user"' in content
    assert 'id="lookup_id_country"' in content


@pytest.mark.django_db()
def test_global_adminform_shows_default_save_button(superuser):
    url = reverse("admin:django_boosted_boostedview_global_action_view")

    response = _client(superuser).get(url)

    assert response.status_code == 200
    assert 'name="_save"' in response.content.decode()


@pytest.mark.django_db()
def test_global_adminform_can_rename_save_button(superuser):
    url = reverse("admin:django_boosted_boostedview_global_renamed_view")

    response = _client(superuser).get(url)

    assert response.status_code == 200
    assert 'value="Run it"' in response.content.decode()


@pytest.mark.django_db()
def test_global_adminform_supports_multiple_colored_buttons(superuser):
    url = reverse("admin:django_boosted_boostedview_global_multi_view")

    response = _client(superuser).get(url)

    assert response.status_code == 200
    content = response.content.decode()
    assert 'name="_apply"' in content
    assert 'class="success"' in content
    assert 'name="_danger"' in content
    assert 'class="danger"' in content


@pytest.mark.django_db()
def test_global_adminform_all_button_colors(superuser):
    url = reverse("admin:django_boosted_boostedview_global_colors_view")

    response = _client(superuser).get(url)

    assert response.status_code == 200
    content = response.content.decode()
    colors = ("default", "success", "info", "warning", "danger", "primary", "secondary")
    for color in colors:
        assert f'class="{color}"' in content


@pytest.mark.django_db()
def test_global_adminform_honors_readonly_fields(superuser):
    url = reverse("admin:django_boosted_boostedview_global_readonly_view")

    response = _client(superuser).get(url)

    assert response.status_code == 200
    assert response.context["adminform"].readonly_fields == ("token", "url")
    html = response.content.decode()
    assert 'name="token"' not in html
    assert 'name="url"' not in html
    assert 'name="name"' in html


@pytest.mark.django_db()
def test_global_adminform_readonly_fields_show_values_after_post(superuser):
    url = reverse("admin:django_boosted_boostedview_global_readonly_view")

    response = _client(superuser).post(url, {"name": "brevo"})

    assert response.status_code == 200
    html = response.content.decode()
    assert "secret-token" in html
    assert "https://example.com/hook" in html
    assert html.count('class="readonly"') >= 2
    assert 'name="token"' not in html


@pytest.mark.django_db()
def test_global_adminform_readonly_fields_work_on_a_modelform(superuser):
    url = reverse("admin:django_boosted_boostedview_global_readonly_model_view")

    response = _client(superuser).post(url, {"name": "France"})

    assert response.status_code == 200
    assert response.context["adminform"].readonly_fields == ("name",)
    html = response.content.decode()
    assert "France" in html
    assert 'name="name"' not in html
    assert 'class="readonly"' in html


@pytest.mark.django_db()
def test_global_adminform_view_post_redirects(superuser):
    country = Country.objects.create(name="France")
    url = reverse("admin:django_boosted_boostedview_global_action_view")

    response = _client(superuser).post(
        url, {"user": superuser.pk, "country": country.pk}
    )

    assert response.status_code == 302
    assert response.url == reverse("admin:index")


@pytest.mark.django_db()
def test_global_list_view_renders(superuser):
    Country.objects.create(name="Zanzibar")
    url = reverse("admin:django_boosted_boostedview_global_countries_view")

    response = _client(superuser).get(url)

    assert response.status_code == 200
    assert "Zanzibar" in response.content.decode()


@pytest.mark.django_db()
def test_global_list_view_renders_boost_labels(superuser):
    Country.objects.create(name="Zanzibar")
    url = reverse("admin:django_boosted_boostedview_global_labels_view")

    response = _client(superuser).get(url)

    assert response.status_code == 200
    content = response.content.decode()
    assert 'class="boost-label success"' in content
    assert "boost-label danger small" in content


@pytest.mark.django_db()
def test_staff_user_can_access_global_view(staff_user):
    url = reverse("admin:django_boosted_boostedview_global_hello_view")

    response = _client(staff_user).get(url)

    assert response.status_code == 200
    assert "Hello from a global boosted view" in response.content.decode()


@pytest.mark.django_db()
def test_non_staff_cannot_access_global_view(plain_user):
    url = reverse("admin:django_boosted_boostedview_global_action_view")

    response = _client(plain_user).get(url)

    assert response.status_code in (302, 403)


@pytest.mark.django_db()
def test_generate_sample_campus_opens_nested_inlines(admin_client):
    url = reverse("admin:tests_app_campus_generate_sample_data")

    confirmation = admin_client.get(url)
    created = admin_client.post(url, {"action": "confirm"})

    campus = Campus.objects.get()
    change_url = reverse("admin:tests_app_campus_change", args=[campus.pk])
    page = admin_client.get(change_url)
    html = page.content.decode()
    assert confirmation.status_code == 200
    assert "nested inlines" in confirmation.content.decode()
    assert created.status_code == 302
    assert created.url == change_url
    assert page.status_code == 200
    assert campus.faculties.count() == 2
    assert "Computer science" in html
    assert "Ada Lovelace" in html
    assert "cs@example.com" in html
    assert "medieval-europe" in html
    assert "Computer science seminar" in html
    assert "boosted-nested-column-heading" in html
    assert "boosted-nested-inline-row" in html
    assert 'data-inline-type="stacked"' in html
    assert 'data-inline-type="tabular"' in html
    assert "admin_boost/nested_inlines.js" in html


@pytest.mark.django_db()
def test_confirm_view_renders_and_posts_extra_actions(admin_client):
    url = reverse("admin:tests_app_country_confirm_extra_actions_view")

    confirmation = admin_client.get(url)
    html = confirmation.content.decode()
    posted = admin_client.post(url, {"action": "schedule"}, follow=True)

    assert confirmation.status_code == 200
    assert "Save as draft" in html
    assert "Schedule" in html
    assert 'name="action" value="draft"' in html
    assert 'name="action" value="schedule"' in html
    assert 'class="button success"' in html
    assert 'class="button secondary"' in html
    assert 'class="button info"' in html
    assert "admin_boost/admin_boost.css" in html
    assert posted.status_code == 200
    assert "Confirm action received: schedule" in posted.content.decode()
