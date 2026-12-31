from django_boosted.admin.format import (
    format_label,
    format_progress,
    format_text,
    format_with_help_text,
)
from django_boosted.admin.icons import icon


def test_format_label_without_icon_keeps_existing_markup():
    rendered = format_label("Success", "success", size="small")

    assert rendered == '<span class="boost-label success small">Success</span>'


def test_format_label_renders_icon_before_text():
    rendered = format_label(
        "Success",
        "success",
        size="small",
        icon=icon("material", "check_circle"),
    )

    assert rendered.startswith('<span class="boost-label success small">')
    assert 'class="material-icons"' in rendered
    assert ">check_circle</span>Success</span>" in rendered


def test_format_label_link_keeps_icon_inside_anchor():
    rendered = format_label(
        "Open",
        "info",
        link="/admin/",
        icon=icon("unicode", "→"),
    )

    assert rendered.startswith('<a href="/admin/" class="boost-label info link">')
    assert "→" in rendered
    assert rendered.endswith("Open</a>")


def test_format_text_renders_color_and_icon():
    rendered = format_text(
        "France",
        "success",
        icon=icon("material", "place"),
    )

    assert rendered.startswith('<span class="boost-text success">')
    assert 'class="material-icons"' in rendered
    assert ">place</span>France</span>" in rendered


def test_format_text_link_keeps_icon_inside_anchor():
    rendered = format_text("Open", "danger", link="/admin/", icon=icon("unicode", "→"))

    assert rendered.startswith('<a href="/admin/" class="boost-text danger link">')
    assert "→" in rendered
    assert rendered.endswith("Open</a>")


def test_format_with_help_text_renders_icon_before_content():
    rendered = format_with_help_text(
        format_label("Default", "default"),
        "France",
        icon=icon("fa", "flag"),
    )

    assert 'class="boost-with-help"' in rendered
    assert 'class="fa-solid fa-flag"' in rendered
    assert '<span class="boost-label default">Default</span>' in rendered
    assert '<small class="help">France</small>' in rendered
    assert rendered.index("fa-flag") < rendered.index("Default")
    assert rendered.index("Default") < rendered.index("France")


def test_format_with_help_text_without_icon_keeps_existing_markup():
    rendered = format_with_help_text("Title", "Subtitle")

    assert rendered == 'Title<br><small class="help">Subtitle</small>'


def test_format_with_help_text_accepts_label_html_on_both_lines():
    rendered = format_with_help_text(
        format_label("France", "success", icon=icon("material", "place")),
        format_label("Country", "info", icon=icon("material", "public")),
        icon=icon("fa", "flag"),
    )

    assert 'class="boost-with-help"' in rendered
    assert 'class="fa-solid fa-flag"' in rendered
    assert '<span class="boost-label success">' in rendered
    assert '<small class="help"><span class="boost-label info">' in rendered
    assert rendered.index("fa-flag") < rendered.index("place")
    assert rendered.index("France") < rendered.index("public")


def test_format_progress_shows_the_bar_and_its_figures():
    assert format_progress(3, 10) == (
        '<progress class="boost-progress" max="10" value="3"></progress> 3 / 10'
    )
    # A total that was too low does not break the bar.
    assert 'value="10"' in format_progress(12, 10)


def test_format_progress_without_a_total_has_no_position():
    assert format_progress(0, 0) == '<progress class="boost-progress"></progress>'
    assert "value=" not in format_progress(0, 0, text="starting")


def test_format_progress_escapes_its_text():
    assert "&lt;b&gt;" in format_progress(1, 2, text="<b>")
