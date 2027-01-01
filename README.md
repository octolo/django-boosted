# django-boosted

Lightweight helpers to extend Django’s admin with extra views, custom forms, and the matching UI affordances (object tools, permissions, standard responses).

## Features

- **`@admin_boost_view` decorator** – fetches the target object, checks permissions, and builds the default context before rendering your template.
- **`AdminBoostModel`** – registers custom URLs, protects them with `admin_site.admin_view`, and injects extra object-tool buttons into the change form.
- **`AuditMixin`** – adds `created_by`, `updated_by`, `created_at`, `updated_at` with automatic user tracking via middleware.
- **Additional templates** – a change form template that renders the injected buttons plus a simple “Hello” view as a teaching aid.
- **Icons** – `self.icon("unicode", "★")` and other icon systems rendered from configurable templates.
- **Nested admin inlines** – edit stacked and tabular inline trees on one change page. See [Nested admin inlines](docs/nested-inlines.md).

## Installation

```bash
pip install django-boosted
```

## Quick start

```python
# app/admin.py
from django.contrib import admin
from django_boosted import AdminBoostModel, admin_boost_view
from .models import Client


class ClientAdmin(AdminBoostModel):
    @admin_boost_view("message", "Say hello")
    def hello_view(self, request, obj):
        return {"message": f"Hello {obj}!"}


admin.site.register(Client, ClientAdmin)
```

With `APP_DIRS=True`, Django discovers the packaged templates automatically.

## List views with native admin filters

Return a queryset, display columns, and Django `list_filter` definitions from
a list view. No application-specific template is needed:

```python
class CityAdmin(AdminBoostModel):
    @admin_boost_view("list", "Cities by country")
    def cities_by_country(self, request):
        return {
            "queryset": City.objects.select_related("country"),
            "list_display": ["name", "country"],
            "list_filter": ["country"],
            "list_per_page": 50,
            "show_full_result_count": False,
        }
```

Both field filters and `admin.SimpleListFilter` subclasses are supported.
Filters operate on the injected queryset, retaining its scope, annotations,
and ordering. The standard admin sidebar, active-filter indicators, clear
links, pagination, and optional facets use Django's filter definitions.
Invalid lookup parameters return HTTP 400.

Like `adminform` payloads, list payloads override configuration directly.
Supported options are `list_display`, `list_display_links`, `list_filter`,
`search_fields`, `list_per_page`, `list_max_show_all`,
`show_full_result_count`, `actions`, `actions_on_top`, and
`actions_on_bottom`. The overrides apply to a view-local copy of the
hosting `ModelAdmin`; ordinary admin pages and other requests are unchanged.
Search uses the payload's `search_fields` on the injected queryset.

For a queryset whose model differs from the hosting admin, filter fields are
resolved against the queryset's model while breadcrumbs retain the hosting
admin's model. Existing target-model permission checks still apply.
Lists without filters or search fields return the injected queryset unchanged.

In the sample application, open **Countries → Filtered list example** to
try a native field filter and a `SimpleListFilter` on an annotation alongside
search, a ten-row page size, and disabled full-result counting.

## Direct admin links

Use `@admin_boost_link` to add an object-tool button that points directly to an
existing URL, without creating an intermediate view:

```python
from django.urls import reverse
from django_boosted import AdminBoostModel, admin_boost_link


class CountryAdmin(AdminBoostModel):
    @admin_boost_link("Cities", permission="locations.view_city")
    def city_list_link(self, request, obj):
        url = reverse("admin:locations_city_changelist")
        return f"{url}?country__id__exact={obj.pk}"
```

Set `requires_object=False` to place a direct link in changelist tools instead.
The decorated method then receives only `request`.

## Dropdown object tools

Set `dropdown=True` on individual `@admin_boost_view` or `@admin_boost_link`
decorators to group those actions under an **Actions** button. Pass a string
or a lazy translation such as `_("Export")` to use another button name; every
tool with the same name reuses that menu.
Object actions and changelist actions are grouped separately; other tools
remain inline. For example:

```python
from django.utils.translation import gettext_lazy as _


@admin_boost_view("message", "Say hello", dropdown=True)
def hello_view(self, request, obj):
    return {"message": f"Hello {obj}!"}


@admin_boost_link("Cities", permission="locations.view_city", dropdown=True)
def city_list_link(self, request, obj):
    return reverse("admin:locations_city_changelist") + f"?country__id__exact={obj.pk}"


@admin_boost_view("message", "Export CSV", dropdown=_("Export"))
def export_csv_view(self, request, obj):
    return {"message": f"CSV export for {obj}"}


@admin_boost_link("Export JSON", dropdown=_("Export"))
def export_json_link(self, request, obj):
    return reverse("admin:locations_country_export_json", args=[obj.pk])
```

`AdminBoostViewConfig(dropdown=True)` and
`AdminBoostViewConfig(dropdown=_("Export"))` are also supported. Existing
permission checks still apply, and no button is shown if no dropdown actions
are allowed for that name.
The bundled local js-overlay 0.6.1 assets follow Django's light/dark theme
automatically. If JavaScript is unavailable, the actions remain ordinary links.

## Icons

`AdminBoostModel.icon(system, name, **kwargs)` renders HTML from a template
registered for that icon system. Built-in systems are `unicode` and `html`.
Other systems such as `material` are registered in `DJANGO_BOOSTED_ICONS`:

```python
from django.contrib import admin
from django_boosted import AdminBoostModel


class CountryAdmin(AdminBoostModel):
    @admin.display(description="Flag")
    def flag_icon(self, obj):
        return self.icon("unicode", "&#127757;", title=obj.name)

    @admin.display(description="Map")
    def map_icon(self, obj):
        return self.icon("material", "public", class_="md-18", style="color:#205067")
```

`unicode` accepts a character or an HTML code such as `&#127757;`. `html`
inserts trusted markup. Keyword arguments are available in the template
context. Use `class_` or `css_class` for the HTML class, because `class` is a
Python keyword. Extra kwargs become HTML attributes.

The sample admin registers Material and Font Awesome in
`DJANGO_BOOSTED_ICONS` and shows Unicode, Material, and Font Awesome icons
on the Countries changelist.

Override a built-in template or add another system in settings. Values can be
an inline Django template or a template name:

```python
DJANGO_BOOSTED_ICONS = {
    "material": (
        '<span class="material-icons'
        '{% if class %} {{ class }}{% endif %}"'
        '{% if style %} style="{{ style }}"{% endif %}'
        '{% if title %} title="{{ title }}"{% endif %}'
        ' aria-hidden="true"{{ attrs }}>{{ icon }}</span>'
    ),
    "fa": '<i class="fa-solid fa-{{ icon }} {{ class }}"{% if style %} style="{{ style }}"{% endif %}{{ attrs }}></i>',
}
```

The same renderer is available as `django_boosted.icon()` and as the
`{% boost_icon %}` template tag:

```django
{% load boosted_tags %}
{% boost_icon "material" "search" class="md-18" %}
```

Load the matching webfont in the project; django-boosted only emits the HTML.

Pass the rendered icon to `format_label()`, `format_text()`, or
`format_with_help_text()`. `format_text()` uses the same color names as
`format_label()`, without the badge background:

```python
icon = self.icon("material", "check_circle")
return self.format_label("Success", "success", size="small", icon=icon)

return self.format_text("France", "success", icon=self.icon("material", "place"))

icon = self.icon("fa", "flag")
return self.format_with_help_text(obj.name, obj.code, icon=icon)

return self.format_with_help_text(
    self.format_label("Active", "success", icon=self.icon("material", "check_circle")),
    self.format_label(obj.code, "info", icon=self.icon("material", "public")),
    icon=self.icon("fa", "flag"),
)
```

`format_progress(done, total)` shows how far a long task is. Without a total, the bar
moves without a position:

```python
return self.format_progress(obj.done, obj.total)
return self.format_progress(obj.done, obj.total, text="about 5 min left")
```

## Nested admin inlines

`AdminBoostModel` can edit inline trees of any finite depth. A class that owns
other inlines inherits `NestedStackedInline` or `NestedTabularInline`. A leaf
can stay a normal Django inline:

```python
from django.contrib import admin
from django_boosted import AdminBoostModel, NestedStackedInline, NestedTabularInline


class RoomInline(admin.TabularInline):
    model = Room
    extra = 0


class BuildingInline(NestedStackedInline):
    model = Building
    inlines = [RoomInline]
    extra = 0


class CityInline(NestedTabularInline):
    model = City
    inlines = [BuildingInline]
    extra = 0


class CountryAdmin(AdminBoostModel):
    inlines = [CityInline]
```

Child permissions receive the direct parent object. Set `extra` explicitly at
each level so the initial form tree stays small. Generic inlines are not
supported. This is a separate API from `django-nested-admin`.

[Nested admin inlines](docs/nested-inlines.md) documents dynamic children,
saving, widgets, and the current limits.

The sample admin demonstrates both layouts: faculties are tabular, departments
are stacked inside each faculty, and each department contains a tabular course
inline beside a stacked seminar inline. On the campus changelist, **Generate
sample data** creates one tree and opens its change page.

## Object forms

```python
# app/admin.py
from django import forms
from django.contrib import admin
from django_boosted import AdminBoostModel, admin_boost_view
from .models import Company


class SyncFullGroupForm(forms.Form):
    group = forms.ModelChoiceField(queryset=Company.objects.all())
    option = forms.ChoiceField(
        label="sync method",
        choices=[("method1", "Method 1"), ("method2", "Method 2")],
    )


class CompanyAdmin(AdminBoostModel):
    @admin_boost_view(
        "adminform",
        "Sync Full Group",
    )
    def sync_full_group_view(self, request, obj, form=None):
        if form is not None:
            group = form.cleaned_data["group"]
            option = form.cleaned_data["option"]
            # Process the validated values.
            return {"redirect_url": request.path}
        return {"form": SyncFullGroupForm()}


admin.site.register(Company, CompanyAdmin)
```

On GET, return a form. On a valid POST, the same function is called with the
bound form in the `form` argument. Model views require `change` permission for
POST requests unless a dedicated `permission` is configured.

## Global admin views & index panel

Register object-less admin views that reuse the existing view generators
(`adminform`, `form`, `confirm`, `message`, `list`, `json`, `redirect`) — you only
write the useful code that returns a form or a context dict, no template needed.
Registered views are listed in a "Boosted" box on the admin index page, right
before "Recent actions".

```python
# app/boosted_views.py  (or app/admin.py)
from django import forms
from django.contrib import messages
from django.urls import reverse
from django_boosted import admin_boost_global_view


class ResyncForm(forms.Form):
    mode = forms.ChoiceField(choices=[("fast", "Fast"), ("full", "Full")])


@admin_boost_global_view("adminform", "Resync all")
def resync_all(request, form=None):
    if form is not None:  # valid POST
        # ... global logic ...
        messages.success(request, "Resync started")
        return {"redirect_url": reverse("admin:index")}
    return {"form": ResyncForm()}
```

Discovery — the decorator runs only if its module is imported. django-boosted
imports, at startup:
- a conventional `boosted_views.py` module in each installed app (auto), and
- every module listed in `DJANGO_BOOSTED_VIEW_MODULES` (for files outside an app).

```python
# settings.py
DJANGO_BOOSTED_VIEW_MODULES = ["myproject.ops.boosted_views"]
```

Views defined in an app's `admin.py` also work, since Django already imports it.

Options: `path_fragment`, `template_name`, `permission` (a permission codename,
a `callable(request) -> bool`, or `None` for any staff user), `order`,
`show_in_index`. Use `register_index_view(label, url, ...)` to add a plain link
(e.g. `reverse_lazy(...)` to an existing admin view).

`adminform` views render the standard admin change-form "Save" button. To rename
it, return `save_label` in the context dict:

```python
@admin_boost_global_view("adminform", "Resync all")
def resync_all(request, form=None):
    if form is not None:
        return {"redirect_url": reverse("admin:index")}
    return {"form": ResyncForm(), "save_label": "Run resync"}
```

To render fields as Django admin readonly (plain text, not an input), return
`readonly_fields`. Works with a regular `Form` or a `ModelForm`. Include the
key on every return that still shows the form:

```python
@admin_boost_global_view("adminform", "Generate token")
def generate_token(request, form=None):
    if form is not None:
        return {
            "form": ResultForm(initial={"token": token, "url": url}),
            "readonly_fields": ["token", "url"],
        }
    return {"form": GenerateForm(), "readonly_fields": ["token", "url"]}
```

For several buttons (with a color class each), return `save_buttons`; inspect
`request.POST` to know which one was pressed. Available classes: `default`,
`success`, `info`, `warning`, `danger`, `primary`, `secondary`.

```python
@admin_boost_global_view("adminform", "Resync all")
def resync_all(request, form=None):
    if form is not None:
        if "_full" in request.POST:
            ...  # full resync
        return {"redirect_url": reverse("admin:index")}
    return {
        "form": ResyncForm(),
        "save_buttons": [
            {"name": "_fast", "label": "Fast", "class": "success"},
            {"name": "_full", "label": "Full", "class": "danger"},
        ],
    }
```

The box is wired via `admin.site.index_template`. If you use a custom `AdminSite`,
set `index_template = "admin_boost/index.html"` on it.

## Audit (created_by / updated_by)

1. Add `CurrentUserMiddleware` to `MIDDLEWARE` (after `AuthenticationMiddleware`):

```python
MIDDLEWARE = [
    ...
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    ...
    "django_boosted.middleware.CurrentUserMiddleware",
]
```

2. Use `AuditMixin` on your models:

```python
from django.db import models
from django_boosted import AuditMixin


class Article(AuditMixin, models.Model):
    title = models.CharField(max_length=200)
```

The mixin automatically sets `created_by` on first save and `updated_by` on each save when a user is authenticated.

`created_by` and `updated_by` use `AuditUserField`: auto-filled with configurable concatenation. Default: `('pk', 'username')` joined with `_`. Override `audit_user_format` and `audit_user_separator` on the model, or use the field directly:

```python
# Via mixin
class Article(AuditMixin, models.Model):
    audit_user_format = ("pk", "email")
    audit_user_separator = "-"


# Or use AuditUserField standalone
from django_boosted import AuditUserField


class Log(models.Model):
    editor = AuditUserField(format_fields=("pk", "username"), mode="updated")
```

**Settings**:
- `DJANGO_BOOSTED_AUDIT_USER_FALLBACK` — default value when no request user (migrations, commands, scripts). Example: `"robot_octolo"`. If not set, default is `None`.
- `DJANGO_BOOSTED_AUDIT_USER_FORMAT_FIELDS` — tuple of user attributes for the stored value. Default: `("pk", "username")`.
- `DJANGO_BOOSTED_AUDIT_USER_SEPARATOR` — separator between format fields. Default: `"_"`.

In templates or Python, `created_by` and `updated_by` return `AuditUserValue` (str subclass) with `admin_url`:

```python
obj.created_by  # "42-johndoe"
obj.created_by.admin_url  # "/admin/auth/user/42/change/"
```

## Settings inspection and secret fields

The settings admin is disabled by default because Django settings commonly
contain credentials. Superusers can opt in explicitly:

```python
DJANGO_BOOSTED_ENABLE_SETTINGS_ADMIN = True
```

Sensitive setting names are still excluded. `SecretCharField`,
`SecretTextField`, and `SecretJsonField` only mask values in the interface;
they do not encrypt data at rest or prevent a browser from reading an editable
field value.

## Translations

The admin texts are in English, with a French translation. Django chooses the
language as usual, from `LANGUAGE_CODE` or `LocaleMiddleware`.

After changing a text, update the translation with gettext installed, fill in the
new entries of `django.po`, then compile it:

```bash
cd src/django_boosted
django-admin makemessages -l fr --add-location file --no-wrap --no-obsolete
django-admin compilemessages
```

## Development commands

```bash
python -m pip install -e ".[dev]"
python -m ruff check .
python -m ruff format --check .
python -m mypy src tests
python -m pytest --cov
python -m bandit -r src -c pyproject.toml
python -m pip_audit
```

## License

MIT — see the `LICENSE` file. Contributions welcome!

## CI packaging check

CI also installs the built wheel(s) in a clean environment and checks their
dependencies and imports without publishing. This installation check is
non-blocking during the initial rollout.

## Local audit

Install the project's development/test dependencies (including both local
packages where applicable), plus the audit tools:

```bash
python -m pip install ruff mypy bandit pip-audit vulture radon xenon pytest pytest-django pytest-cov build twine
make audit
```

Use the activated environment's Python, or pass `make audit PYTHON=/path/to/python`.
On systems without Make, run `python scripts/audit.py` directly. Git is required;
the geoaddress widget tests also require Node.js. The audit reports missing test
suites and runs all available checks even when earlier checks fail.
Xenon checks the absolute C, module B, and average A complexity thresholds. Existing
lint, typing, security, dependency, or test findings can make the audit fail.
CI also runs this audit as a non-blocking job and separately reports Radon maintainability without imposing a threshold.
