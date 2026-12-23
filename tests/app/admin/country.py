from django.contrib import admin, messages
from django.core.exceptions import SuspiciousOperation
from django.db.models.functions import Length
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from django_boosted import AdminBoostModel, admin_boost_link, admin_boost_view

from ..forms import AlphabetForm, CountryForm
from ..models import Country
from .city import CityInline


class CountryNameLengthFilter(admin.SimpleListFilter):
    title = "Minimum name length"
    parameter_name = "country_name_length"

    def lookups(self, request, model_admin):
        return [("5", "At least five characters"), ("8", "At least eight characters")]

    def queryset(self, request, queryset):
        value = self.value()
        if value is None:
            return queryset
        if value not in {"5", "8"}:
            raise SuspiciousOperation("Invalid minimum name length.")
        return queryset.filter(name_length__gte=int(value))


class CountryAdmin(AdminBoostModel):
    inlines = [CityInline]
    search_fields = ["name"]

    class Media:
        css = {
            "all": (
                "https://fonts.googleapis.com/icon?family=Material+Icons",
                "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.7.2/css/all.min.css",
            ),
        }

    list_display = [
        "name",
        "icon_preview",
        "colored_text",
        "text_with_help_text",
        "text_with_help_text_icons",
        "label_with_help_text",
        "label_with_help_text_and_icons",
        "label_link_success_small",
        "label_link_info_small",
        "label_link_warning_default",
        "label_link_danger_default",
        "label_link_primary_big",
        "label_link_secondary_big",
        "label_link_default_big",
    ]

    @admin_boost_link("Cities", permission="tests_app.view_city", dropdown=True)
    def city_list_link(self, request, obj):
        url = reverse("admin:tests_app_city_changelist")
        return f"{url}?country__id__exact={obj.pk}"

    @admin_boost_link("JSON export", dropdown=_("Export"))
    def object_json_export_link(self, request, obj):
        return reverse("admin:tests_app_country_custom_json_object_view", args=[obj.pk])

    @admin_boost_link("List export", dropdown=_("Export"))
    def object_list_export_link(self, request, obj):
        return reverse("admin:tests_app_country_custom_list_object_view", args=[obj.pk])

    @admin_boost_link(
        "All cities",
        permission="tests_app.view_city",
        requires_object=False,
        dropdown=True,
    )
    def all_cities_link(self, request):
        return reverse("admin:tests_app_city_changelist")

    @admin_boost_link("JSON export", requires_object=False, dropdown=_("Export"))
    def json_export_link(self, request):
        return reverse("admin:tests_app_country_custom_json_view")

    @admin_boost_link("List export", requires_object=False, dropdown=_("Export"))
    def list_export_link(self, request):
        return reverse("admin:tests_app_country_custom_list_view")

    @admin.display(description="Colored text")
    def colored_text(self, obj):
        return self.format_text(
            obj.name,
            "success",
            icon=self.icon("material", "place", title=obj.name),
        )

    @admin.display(description="Text help")
    def text_with_help_text(self, obj):
        return self.format_with_help_text(obj.name, "Country")

    @admin.display(description="Both icons")
    def text_with_help_text_icons(self, obj):
        return self.format_with_help_text(
            self.format_label(
                obj.name,
                "success",
                size="small",
                icon=self.icon("material", "place", title=obj.name),
            ),
            self.format_label(
                "Country",
                "info",
                size="small",
                icon=self.icon("material", "public", title="Country"),
            ),
        )

    @admin.display(description="Help text")
    def label_with_help_text(self, obj):
        icon = self.icon("material", "place", title=obj.name)
        icon2 = self.icon("material", "public", title="Country")
        return self.format_with_help_text(
            self.format_text(obj.name, icon=icon2), "Country", icon=icon
        )

    @admin.display(description="Label help")
    def label_with_help_text_and_icons(self, obj):
        label = self.format_label(
            "Active",
            "success",
            size="small",
            icon=self.icon("material", "check_circle", title="Active"),
        )
        return self.format_with_help_text(
            label,
            obj.name,
            icon=self.icon("fa", "flag", title=obj.name),
        )

    @admin.display(description="Success Small")
    def label_link_success_small(self, obj):
        icon = self.icon("material", "check_circle", title="Success")
        return self.format_label("Success", "success", size="small", icon=icon)

    @admin.display(description="Info Small")
    def label_link_info_small(self, obj):
        return self.format_label(
            "Message",
            "info",
            size="small",
            link=reverse(
                "admin:tests_app_country_custom_message_object_view", args=[obj.pk]
            ),
        )

    @admin.display(description="Warning Default")
    def label_link_warning_default(self, obj):
        return self.format_label(
            "Json",
            "warning",
            link=reverse(
                "admin:tests_app_country_custom_json_object_view", args=[obj.pk]
            ),
        )

    @admin.display(description="Danger Default")
    def label_link_danger_default(self, obj):
        return self.format_label(
            "List",
            "danger",
            link=reverse(
                "admin:tests_app_country_custom_list_object_view", args=[obj.pk]
            ),
        )

    @admin.display(description="Primary Big")
    def label_link_primary_big(self, obj):
        return self.format_label(
            "Form",
            "primary",
            size="big",
            link=reverse(
                "admin:tests_app_country_custom_form_object_view", args=[obj.pk]
            ),
        )

    @admin.display(description="Secondary Big")
    def label_link_secondary_big(self, obj):
        return self.format_label("Secondary", "secondary", size="big")

    @admin.display(description="Default Big")
    def label_link_default_big(self, obj):
        return self.format_label("Default", "default", size="big")

    @admin.display(description="Icon")
    def icon_preview(self, obj):
        return format_html(
            '<span style="white-space:nowrap">{} {} {}</span>',
            self.icon("unicode", "&#127757;", title=obj.name),
            self.icon("material", "public", title=obj.name),
            self.icon("fa", "globe", title=obj.name),
        )

    @admin_boost_view("message", "Custom Message View", dropdown=True)
    def custom_message_view(self, request):
        return {"message": "This is a custom message view"}

    @admin_boost_view("json", "Custom JSON View")
    def custom_json_view(self, request):
        return {
            "json_custom": [
                {"name": "Custom 1", "id": 1},
                {"name": "Custom 2", "id": 2},
                {"name": "Custom 3", "id": 3},
            ]
        }

    @admin_boost_view("list", "Custom List View")
    def custom_list_view(self, request):
        queryset = Country.objects.all()
        return {
            "queryset": queryset,
            "list_display": ["name"],
            "search_fields": ["name"],
        }

    @admin.display(description="Name length")
    def country_name_length(self, obj):
        return obj.name_length

    @admin_boost_view("list", "Filtered list example")
    def filtered_list_view(self, request):
        return {
            "queryset": Country.objects.annotate(name_length=Length("name")),
            "list_display": ["name", "country_name_length"],
            "list_filter": [CountryNameLengthFilter, "name"],
            "search_fields": ["name"],
            "list_per_page": 10,
            "show_full_result_count": False,
        }

    @admin_boost_view("form", "Custom Form View")
    def custom_form_view(self, request):
        return {"form": CountryForm()}

    @admin_boost_view("confirm", "Confirm extra actions", requires_object=False)
    def confirm_extra_actions_view(self, request, confirmed=False):
        if not confirmed:
            return {
                "confirm": (
                    "This confirm view shows Confirm, two extra actions, and Cancel."
                ),
                "choices": ["Confirm", "Cancel"],
                "confirm_class": "success",
                "extra_confirms": [
                    {"action": "draft", "label": "Save as draft", "class": "secondary"},
                    {"action": "schedule", "label": "Schedule", "class": "info"},
                ],
            }
        action = request.POST.get("action")
        messages.info(request, f"Confirm action received: {action}")
        return HttpResponseRedirect(reverse("admin:tests_app_country_changelist"))

    @admin_boost_view("json", "Custom Json Object View")
    def custom_json_object_view(self, request, obj):
        return {"object_json": {"name": "Custom 1", "id": 1}}

    @admin_boost_view("message", "Custom Message Object View", dropdown=True)
    def custom_message_object_view(self, request, obj):
        return {"message": f"This is a custom message object view for {obj}"}

    @admin_boost_view("list", "Custom List Object View")
    def custom_list_object_view(self, request, obj):
        queryset = Country.objects.filter(name__icontains="a")
        return {
            "queryset": queryset,
            "list_display": ["name"],
            "search_fields": ["name"],
        }

    @admin_boost_view("form", "Custom Form Object View")
    def custom_form_object_view(self, request, obj):
        return {"form": AlphabetForm()}

    @admin_boost_view("redirect", "Redirect to changelist")
    def custom_redirect_object_view(self, request, obj):
        """Return URL string; redirect view handles the redirect."""
        return reverse("admin:tests_app_country_changelist")
