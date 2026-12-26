"""Tests for the "Info" tab in the settings dialog."""

import re
from pathlib import Path

import octoprint_bambucam as plugin_module

PACKAGE_DIR = Path(plugin_module.__file__).parent
TEMPLATE = PACKAGE_DIR / "templates" / "bambucam_settings.jinja2"
PANE = "bambucam_tab_info"
WIKI = "https://github.com/Ajimaru/OctoPrint-BambuCam/wiki"


def read_pane():
    html = TEMPLATE.read_text(encoding="utf-8")
    return html[html.index(f'id="{PANE}"') :]


def test_info_is_the_last_settings_tab():
    html = TEMPLATE.read_text(encoding="utf-8")
    tabs = re.findall(r'<a href="#([^"]+)"\s+data-toggle="tab">(.*?)</a>', html)

    assert tabs[-1] == (PANE, '{{ _("Info") }}')
    for pane, _label in tabs:
        assert html.count(f'id="{pane}"') == 1


def test_info_links_to_the_wiki():
    pane = read_pane()

    assert f'href="{WIKI}/Configuration"' in pane
    assert f'href="{WIKI}/User-Guide"' in pane


def test_info_names_the_used_projects():
    pane = read_pane()

    for name in ("webcamd-bambu",):
        assert name in pane
