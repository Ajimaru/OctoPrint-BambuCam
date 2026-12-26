"""The plugin tab has to stay readable on dark themes."""

import re
from pathlib import Path

import octoprint_bambucam as plugin_module

STYLES = Path(plugin_module.__file__).parent / "static/css/BambuCam.css"


def css_rule(selector):
    """Return the declarations of the rule with this selector."""
    styles = STYLES.read_text(encoding="utf-8")
    match = re.search(re.escape(selector) + r"[^{}]*\{([^}]*)\}", styles)
    assert match, selector
    return match.group(1)


def test_subtab_buttons_keep_their_contrast():
    subtabs = ".bambucam_tab_content .bambucam_subtabs > "

    assert "background-color: rgb(" in css_rule(subtabs + "li:not(.active) > a:hover")
    assert "color: #fff" in css_rule(subtabs + ".active > a")
