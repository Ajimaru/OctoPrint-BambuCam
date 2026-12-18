"""Tests for __plugin_check__, which keeps BambuCam off old OctoPrint."""

from unittest.mock import patch

import octoprint_bambucam


class TestPluginCheck:
    """The minimum OctoPrint version is checked at load time, not by pip."""

    def test_supported_octoprint_loads(self):
        """A compatible OctoPrint lets the plugin load."""
        with patch.object(
            octoprint_bambucam, "is_octoprint_compatible", return_value=True
        ):
            assert octoprint_bambucam.__plugin_check__() is True

    def test_old_octoprint_is_rejected(self, caplog):
        """An older OctoPrint disables the plugin and logs why."""
        with (
            patch.object(
                octoprint_bambucam,
                "is_octoprint_compatible",
                return_value=False,
            ),
            patch.object(
                octoprint_bambucam,
                "get_octoprint_version_string",
                return_value="1.9.3",
            ),
        ):
            assert octoprint_bambucam.__plugin_check__() is False
        assert "requires OctoPrint >=1.10.0" in caplog.text
        assert "1.9.3" in caplog.text
