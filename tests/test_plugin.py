"""Tests for octoprint_bambucam.BambucamPlugin."""

# pylint: disable=protected-access
# pylint: disable=import-outside-toplevel
# pylint: disable=too-few-public-methods

import logging
from unittest.mock import MagicMock, patch

import flask
import pytest
from werkzeug.exceptions import Forbidden

from octoprint_bambucam.daemon import WebcamdManager

# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------


class TestInit:
    """BambucamPlugin default state after __new__ + fixture injection."""

    def test_defaults(self, plugin):
        """Manager is None and webcam name is 'bambucam' at construction."""
        assert plugin._manager is None
        assert plugin._webcam_name == "bambucam"


# ---------------------------------------------------------------------------
# initialize
# ---------------------------------------------------------------------------


class TestInitialize:
    """initialize() wires up the WebcamdManager and HTTP logger."""

    def test_creates_manager(self, plugin):
        """A WebcamdManager instance is assigned to plugin._manager."""
        with patch("octoprint_bambucam.WebcamdManager", autospec=True) as mock_mgr_cls:
            mock_mgr = MagicMock()
            mock_mgr_cls.return_value = mock_mgr
            with patch.object(plugin, "_setup_http_logger", return_value=MagicMock()):
                plugin.initialize()
        assert plugin._manager is mock_mgr

    def test_setup_http_logger_called(self, plugin):
        """_setup_http_logger is invoked exactly once during initialize()."""
        with patch("octoprint_bambucam.WebcamdManager"):
            with patch.object(
                plugin, "_setup_http_logger", return_value=MagicMock()
            ) as mock_setup:
                plugin.initialize()
        mock_setup.assert_called_once()


# ---------------------------------------------------------------------------
# _setup_http_logger
# ---------------------------------------------------------------------------


class TestSetupHttpLogger:
    """_setup_http_logger returns a named Logger with a file handler."""

    def test_returns_logger(self, plugin):
        """Return value is a Logger with the expected name."""
        with patch("logging.handlers.RotatingFileHandler"):
            log = plugin._setup_http_logger()
        assert isinstance(log, logging.Logger)
        assert log.name == "octoprint.plugins.bambucam.http"

    def test_no_duplicate_handlers(self, plugin):
        """Calling twice must not attach more than one handler."""
        with patch("logging.handlers.RotatingFileHandler") as mock_handler:
            plugin._setup_http_logger()
            log = plugin._setup_http_logger()
        # Count only handlers the code itself attached (the mocked
        # RotatingFileHandler instances). The named logger is process-global,
        # so pytest's own LogCaptureHandlers may also be attached when log
        # capturing is active — those must not count toward this assertion.
        own_handlers = [h for h in log.handlers if h is mock_handler.return_value]
        assert len(own_handlers) <= 1

    def test_file_creation_is_deferred(self, plugin):
        """The handler is created with delay=True so the log file only
        appears once the first HTTP line is actually logged."""
        # the named logger is process-global; drop handlers earlier tests
        # may have attached so _setup_http_logger creates one again
        logging.getLogger("octoprint.plugins.bambucam.http").handlers = []
        with patch("logging.handlers.RotatingFileHandler") as mock_handler:
            plugin._setup_http_logger()
        assert mock_handler.call_args.kwargs.get("delay") is True


# ---------------------------------------------------------------------------
# on_after_startup
# ---------------------------------------------------------------------------


class TestOnAfterStartup:
    """on_after_startup conditionally starts the daemon based on settings."""

    def test_disabled_skips_start(self, plugin):
        """start() is not called when the plugin is disabled in settings."""
        plugin._settings.get_boolean = MagicMock(return_value=False)
        plugin._manager = MagicMock()
        plugin.on_after_startup()
        plugin._manager.start.assert_not_called()

    def test_no_hostname_skips_start(self, plugin):
        """start() is not called when hostname is empty."""
        plugin._settings.get_boolean = MagicMock(return_value=True)
        plugin._settings.get = MagicMock(return_value="")
        plugin._manager = MagicMock()
        plugin.on_after_startup()
        plugin._manager.start.assert_not_called()

    def test_no_access_code_skips_start(self, plugin):
        """start() is not called when access_code is empty."""
        plugin._settings.get_boolean = MagicMock(return_value=True)
        plugin._settings.get = MagicMock(
            side_effect=lambda keys: "printer" if keys == ["hostname"] else ""
        )
        plugin._manager = MagicMock()
        plugin.on_after_startup()
        plugin._manager.start.assert_not_called()

    def test_configured_calls_start(self, plugin):
        """start() is called when enabled, hostname and access_code are set."""
        plugin._settings.get_boolean = MagicMock(return_value=True)
        plugin._settings.get = MagicMock(
            side_effect=lambda keys: "printer" if keys == ["hostname"] else "secret"
        )
        plugin._manager = MagicMock()
        plugin._manager.start.return_value = (True, None)
        with patch.object(plugin, "_daemon_config", return_value={}):
            plugin.on_after_startup()
        plugin._manager.start.assert_called_once()

    def test_start_failure_logs_error(self, plugin):
        """A failed start() is handled gracefully without raising."""
        plugin._settings.get_boolean = MagicMock(return_value=True)
        plugin._settings.get = MagicMock(return_value="value")
        plugin._manager = MagicMock()
        plugin._manager.start.return_value = (False, "port in use")
        with patch.object(plugin, "_daemon_config", return_value={}):
            plugin.on_after_startup()  # must not raise


# ---------------------------------------------------------------------------
# on_shutdown
# ---------------------------------------------------------------------------


class TestOnShutdown:
    """on_shutdown() stops the daemon if one is running."""

    def test_stop_called_when_manager_set(self, plugin):
        """stop() is called on the manager when it exists."""
        plugin._manager = MagicMock()
        plugin.on_shutdown()
        plugin._manager.stop.assert_called_once()

    def test_no_error_when_manager_none(self, plugin):
        """on_shutdown() is a no-op (no raise) when manager is None."""
        plugin._manager = None
        plugin.on_shutdown()  # must not raise


# ---------------------------------------------------------------------------
# get_settings_defaults
# ---------------------------------------------------------------------------


class TestGetSettingsDefaults:
    """get_settings_defaults() returns a complete set of typed defaults."""

    def test_all_keys_present(self, plugin):
        """All expected setting keys are returned."""
        defaults = plugin.get_settings_defaults()
        expected = {
            "enabled",
            "config_source",
            "hostname",
            "access_code",
            "port",
            "bind_address",
            "stream_url_override",
            "override_resolution",
            "width",
            "height",
            "rotate",
            "flashred",
            "showfps",
            "loghttp",
            "encodewait",
            "autorestart",
            "max_restarts",
            "restart_window",
            "download_suffix",
            "prefix_job_name",
            "transcode_to_mp4",
            "sd_thumb_from_gcode",
            "auto_sync",
            "auto_sync_delay",
            "auto_sync_action",
            "auto_led",
            "auto_led_on_delay",
            "auto_led_off_delay",
            "print_dates",
            "print_jobs",
            "render_enabled",
            "render_tab_visible",
            "auto_download_ipcam",
            "auto_render_new_groups",
            "render_only_when_idle",
            "default_preset",
            "ffmpeg_path",
            "ffprobe_path",
            "ffmpeg_threads",
            "render_timeout",
            "max_queue_size",
            "stale_lock_timeout",
            "chunks_retention_days",
            "move_to_trash",
            "raw_thumb_from_gcode",
        }
        assert set(defaults.keys()) == expected

    def test_default_values(self, plugin):
        """Key defaults are set to sensible out-of-box values."""
        d = plugin.get_settings_defaults()
        assert d["enabled"] is True
        assert d["port"] == 8181
        assert d["bind_address"] == "127.0.0.1"
        assert d["override_resolution"] is False
        assert d["width"] == 1920
        assert d["height"] == 1080
        assert d["auto_led"] is False
        assert d["auto_led_on_delay"] == 0
        assert d["auto_led_off_delay"] == 0

    def test_auto_led_keys_do_not_restart_the_daemon(self):
        """The auto-LED keys must stay out of DAEMON_SETTINGS.

        They do not affect webcamd's command line; listing them would restart
        the stream on every settings save.
        """
        from octoprint_bambucam import DAEMON_SETTINGS

        for key in ("auto_led", "auto_led_on_delay", "auto_led_off_delay"):
            assert key not in DAEMON_SETTINGS


# ---------------------------------------------------------------------------
# get_settings_restricted_paths
# ---------------------------------------------------------------------------


class TestGetSettingsRestrictedPaths:
    """get_settings_restricted_paths() guards sensitive settings."""

    def test_access_code_is_admin_only(self, plugin):
        """The access_code path requires admin permission."""
        paths = plugin.get_settings_restricted_paths()
        assert ["access_code"] in paths.get("admin", [])


# ---------------------------------------------------------------------------
# on_settings_save
# ---------------------------------------------------------------------------


class TestOnSettingsSave:
    """on_settings_save() restarts or stops the daemon when settings change."""

    def test_no_change_no_restart(self, plugin):
        """Saving unchanged values does not trigger a restart or stop."""
        plugin._settings.get = MagicMock(return_value="same")
        plugin._settings.get_boolean = MagicMock(return_value=True)
        plugin._manager = MagicMock()
        import octoprint.plugin as op_plugin

        with patch.object(
            op_plugin.SettingsPlugin, "on_settings_save", return_value=None
        ):
            plugin.on_settings_save({})
        plugin._manager.restart.assert_not_called()
        plugin._manager.stop.assert_not_called()

    def test_change_enabled_triggers_restart(self, plugin):
        """Changing a setting value when enabled triggers a daemon restart."""
        call_count = [0]

        def fake_get(_):
            call_count[0] += 1
            if call_count[0] <= 15:
                return "old"
            return "new"

        plugin._settings.get = fake_get
        plugin._settings.get_boolean = MagicMock(return_value=True)
        plugin._manager = MagicMock()
        plugin._manager.restart.return_value = (True, None)
        import octoprint.plugin as op_plugin

        ss_patch = patch.object(
            op_plugin.SettingsPlugin,
            "on_settings_save",
            return_value=None,
        )
        with ss_patch:
            with patch.object(plugin, "_daemon_config", return_value={}):
                plugin.on_settings_save({"hostname": "new"})
        plugin._manager.restart.assert_called_once()

    def test_change_disabled_calls_stop(self, plugin):
        """Changing a setting when disabled stops the daemon."""
        call_count = [0]

        def fake_get(_):
            call_count[0] += 1
            if call_count[0] <= 15:
                return "old"
            return "new"

        plugin._settings.get = fake_get
        plugin._settings.get_boolean = MagicMock(return_value=False)
        plugin._manager = MagicMock()
        import octoprint.plugin as op_plugin

        with patch.object(
            op_plugin.SettingsPlugin, "on_settings_save", return_value=None
        ):
            plugin.on_settings_save({"enabled": False})
        plugin._manager.stop.assert_called_once()


# ---------------------------------------------------------------------------
# is_template_autoescaped
# ---------------------------------------------------------------------------


class TestIsTemplateAutoescaped:
    """is_template_autoescaped() must return True for security."""

    def test_returns_true(self, plugin):
        """Autoescaping is always enabled in Jinja2 templates."""
        assert plugin.is_template_autoescaped() is True


# ---------------------------------------------------------------------------
# get_template_configs
# ---------------------------------------------------------------------------


class TestGetTemplateConfigs:
    """get_template_configs() advertises OctoPrint template extensions."""

    def test_three_templates(self, plugin):
        """Settings, webcam and the single tab are registered."""
        configs = plugin.get_template_configs()
        assert len(configs) == 3

    def test_raw_template_is_not_registered_separately(self, plugin):
        """The raw template is included by the tab, never registered twice.

        A second registration would render ``bambucam_raw.jinja2`` outside
        ``#tab_plugin_bambucam``, where the view model is not bound.
        """
        configs = plugin.get_template_configs()
        templates = [c.get("template") for c in configs]
        assert templates.count("bambucam_raw.jinja2") == 0
        tabs = [c for c in configs if c["type"] == "tab"]
        assert len(tabs) == 1
        assert tabs[0]["name"] == "Bambu Cam"

    def test_raw_thumb_is_only_requested_once_it_exists(self):
        """The raw preview image gets its URL only when the group has a thumb.

        Thumbs are made in the background after a scan; a hidden ``<img>`` still
        loads its ``src``, which asked for every new group's thumb too early and
        got a 404.
        """
        import os

        import octoprint_bambucam

        template = os.path.join(
            os.path.dirname(octoprint_bambucam.__file__),
            "templates",
            "bambucam_raw.jinja2",
        )
        with open(template, encoding="utf-8") as fh:
            html = fh.read()
        assert "attr: { src: hasThumb() ? thumbUrl : null }" in html
        assert "attr: { src: thumbUrl }" not in html

    def test_settings_template(self, plugin):
        """'settings', 'webcam' and 'tab' template types are advertised."""
        types_ = [c["type"] for c in plugin.get_template_configs()]
        assert "settings" in types_
        assert "webcam" in types_
        assert "tab" in types_


class TestTimelapseExtensionsHook:
    """get_timelapse_extensions() teaches the native tab to list .avi."""

    def test_returns_avi(self, plugin):
        """The hook adds 'avi' so copied Bambu timelapses show in the tab."""
        exts = plugin.get_timelapse_extensions()
        assert isinstance(exts, list)
        assert "avi" in exts


class TestBackupExcludesHook:
    """get_additional_backup_excludes() keeps bulky render dirs out."""

    @pytest.mark.parametrize("excludes", [[], None])
    def test_default_excludes_bulky_dirs(self, plugin, excludes):
        """Chunks/work/trash excluded; thumbs/metadata stay in backup."""
        paths = plugin.get_additional_backup_excludes(excludes)
        assert sorted(paths) == [
            "render/raw/chunks",
            "render/trash",
            "render/work",
        ]

    def test_timelapse_excluded_drops_whole_render_tree(self, plugin):
        """Without the rendered videos, thumbs/metadata are useless too."""
        paths = plugin.get_additional_backup_excludes(["timelapse"])
        assert paths == ["render"]

    def test_hook_registered(self):
        """__plugin_hooks__ wires the backup exclude callback."""
        import octoprint_bambucam as mod

        hook = mod.__plugin_hooks__["octoprint.plugin.backup.additional_excludes"]
        assert hook == (mod.__plugin_implementation__.get_additional_backup_excludes)


# ---------------------------------------------------------------------------
# get_assets
# ---------------------------------------------------------------------------


class TestGetAssets:
    """get_assets() advertises JavaScript and CSS bundles."""

    def test_js_and_css(self, plugin):
        """BambuCam.js and BambuCam.css are included in the asset manifest."""
        assets = plugin.get_assets()
        assert "js" in assets
        assert "css" in assets
        assert any("BambuCam.js" in f for f in assets["js"])
        assert any("BambuCam.css" in f for f in assets["css"])


# ---------------------------------------------------------------------------
# _loopback_url
# ---------------------------------------------------------------------------


class TestLoopbackUrl:
    """_loopback_url() builds http://127.0.0.1:<port>/?<action> URLs."""

    def test_format(self, plugin):
        """snapshot action produces the correct loopback URL."""
        plugin._settings.get_int = MagicMock(return_value=8181)
        url = plugin._loopback_url("snapshot")
        assert url == "http://127.0.0.1:8181/?snapshot"

    def test_stream_action(self, plugin):
        """stream action produces the correct loopback URL."""
        plugin._settings.get_int = MagicMock(return_value=8181)
        url = plugin._loopback_url("stream")
        assert url == "http://127.0.0.1:8181/?stream"


# ---------------------------------------------------------------------------
# _stream_url
# ---------------------------------------------------------------------------


class TestStreamUrl:
    """_stream_url() returns the override URL or falls back to loopback."""

    def test_override_wins(self, plugin):
        """A non-empty stream_url_override is returned as-is."""
        override = "http://override.example/stream"
        plugin._settings.get = MagicMock(return_value=override)
        url = plugin._stream_url()
        assert url == override

    def test_default_loopback(self, plugin):
        """Empty override falls back to the loopback stream URL."""
        plugin._settings.get = MagicMock(return_value="")
        plugin._settings.get_int = MagicMock(return_value=8181)
        url = plugin._stream_url()
        assert "127.0.0.1" in url
        assert "stream" in url


# ---------------------------------------------------------------------------
# _daemon_config
# ---------------------------------------------------------------------------


class TestDaemonConfig:
    """_daemon_config() assembles the full daemon configuration dict."""

    def test_all_keys_present(self, plugin):
        """All required config keys are present in the returned dict."""
        plugin._settings.get = MagicMock(return_value="val")
        plugin._settings.get_int = MagicMock(return_value=1)
        plugin._settings.get_boolean = MagicMock(return_value=False)
        plugin._settings.get_float = MagicMock(return_value=0.5)
        cfg = plugin._daemon_config()
        expected_keys = {
            "hostname",
            "access_code",
            "port",
            "bind_address",
            "override_resolution",
            "width",
            "height",
            "rotate",
            "flashred",
            "showfps",
            "loghttp",
            "encodewait",
            "autorestart",
            "max_restarts",
            "restart_window",
        }
        assert set(cfg.keys()) == expected_keys


# ---------------------------------------------------------------------------
# get_webcam_configurations
# ---------------------------------------------------------------------------


class TestGetWebcamConfigurations:
    """get_webcam_configurations() advertises the BambuCam webcam."""

    def test_returns_list_with_one_webcam(self, plugin):
        """Exactly one webcam is returned."""
        plugin._settings.get = MagicMock(return_value="")
        plugin._settings.get_int = MagicMock(return_value=8181)
        cams = plugin.get_webcam_configurations()
        assert len(cams) == 1

    def test_webcam_name(self, plugin):
        """The webcam is identified by the 'bambucam' name."""
        plugin._settings.get = MagicMock(return_value="")
        plugin._settings.get_int = MagicMock(return_value=8181)
        cam = plugin.get_webcam_configurations()[0]
        assert cam.name == "bambucam"


# ---------------------------------------------------------------------------
# take_webcam_snapshot
# ---------------------------------------------------------------------------


class TestTakeWebcamSnapshot:
    """take_webcam_snapshot() fetches a JPEG from the local daemon."""

    def _snap_exc(self):
        """Return the WebcamNotAbleToTakeSnapshotException class."""
        import sys

        return sys.modules["octoprint.webcams"].WebcamNotAbleToTakeSnapshotException

    def test_raises_when_not_running(self, plugin):
        """Raises WebcamNotAbleToTakeSnapshotException when manager is None."""
        plugin._manager = None
        with pytest.raises(self._snap_exc()):
            list(plugin.take_webcam_snapshot("bambucam"))

    def test_raises_when_manager_not_running(self, plugin):
        """Raises when the daemon process is not running."""
        exc_cls = self._snap_exc()
        plugin._manager = MagicMock()
        plugin._manager.is_running.return_value = False
        with pytest.raises(exc_cls):
            list(plugin.take_webcam_snapshot("bambucam"))

    def test_yields_bytes(self, plugin):
        """Returns JPEG bytes fetched from the local webcam endpoint."""
        plugin._manager = MagicMock()
        plugin._manager.is_running.return_value = True
        plugin._settings.get_int = MagicMock(return_value=8181)

        mock_resp = MagicMock()
        mock_resp.read.return_value = b"\xff\xd8\xff"
        mock_resp.__enter__ = MagicMock(return_value=mock_resp)
        mock_resp.__exit__ = MagicMock(return_value=False)

        with patch("urllib.request.urlopen", return_value=mock_resp):
            result = list(plugin.take_webcam_snapshot("bambucam"))

        assert result == [b"\xff\xd8\xff"]


# ---------------------------------------------------------------------------
# get_api_commands / is_api_protected
# ---------------------------------------------------------------------------


class TestApiMeta:
    """API metadata: command registry and protection flag."""

    def test_get_api_commands(self, plugin):
        """restart, test_connection and fetch_info commands are registered."""
        cmds = plugin.get_api_commands()
        assert "restart" in cmds
        assert "test_connection" in cmds
        assert "fetch_info" in cmds

    def test_is_api_protected(self, plugin):
        """API endpoints are protected (require authentication)."""
        assert plugin.is_api_protected() is True


# ---------------------------------------------------------------------------
# on_api_get
# ---------------------------------------------------------------------------


class TestOnApiGet:
    """on_api_get() returns daemon status enriched with the stream URL."""

    def _ctx(self):
        """Return a Flask test request context."""
        app = flask.Flask(__name__)
        return app.test_request_context()

    def test_returns_status(self, plugin):
        """JSON response includes running flag and stream_url."""
        plugin._manager = MagicMock()
        plugin._manager.status.return_value = {"running": True}
        plugin._settings.get = MagicMock(return_value="")
        plugin._settings.get_int = MagicMock(return_value=8181)

        perms_mod = __import__("octoprint.access.permissions", fromlist=["Permissions"])
        perms_mod.Permissions.SETTINGS.can = MagicMock(return_value=True)

        with self._ctx():
            response = plugin.on_api_get(flask.request)
        data = response.get_json()
        assert data["running"] is True
        assert "stream_url" in data

    def test_403_without_permission(self, plugin):
        """Raises an exception when the caller lacks SETTINGS permission."""
        perms_mod = __import__("octoprint.access.permissions", fromlist=["Permissions"])
        perms_mod.Permissions.SETTINGS.can = MagicMock(return_value=False)
        plugin._manager = MagicMock()

        with self._ctx():
            with pytest.raises(Forbidden):
                plugin.on_api_get(MagicMock())


# ---------------------------------------------------------------------------
# on_api_command
# ---------------------------------------------------------------------------


class TestOnApiCommand:
    """on_api_command() dispatches restart, test_connection, fetch_info."""

    def _ctx(self):
        """Return a Flask test request context."""
        app = flask.Flask(__name__)
        return app.test_request_context()

    def test_restart_command(self, plugin):
        """restart command returns ok=True on success."""
        plugin._manager = MagicMock()
        plugin._manager.restart.return_value = (True, None)
        perms_mod = __import__("octoprint.access.permissions", fromlist=["Permissions"])
        perms_mod.Permissions.ADMIN.can = MagicMock(return_value=True)

        with self._ctx():
            with patch.object(plugin, "_daemon_config", return_value={}):
                resp = plugin.on_api_command("restart", {})
        assert resp.get_json()["ok"] is True

    def test_restart_requires_admin(self, plugin):
        """restart command raises when the caller lacks ADMIN permission."""
        plugin._manager = MagicMock()
        perms_mod = __import__("octoprint.access.permissions", fromlist=["Permissions"])
        perms_mod.Permissions.ADMIN.can = MagicMock(return_value=False)

        with self._ctx():
            with pytest.raises(Forbidden):
                plugin.on_api_command("restart", {})

    def test_fetch_info_command(self, plugin):
        """fetch_info returns ok=True and the info dict on success."""
        plugin._manager = MagicMock()
        plugin._manager.fetch_info.return_value = {"version": "1.0"}
        perms_mod = __import__("octoprint.access.permissions", fromlist=["Permissions"])
        perms_mod.Permissions.SETTINGS.can = MagicMock(return_value=True)

        with self._ctx():
            resp = plugin.on_api_command("fetch_info", {})
        data = resp.get_json()
        assert data["ok"] is True
        assert data["info"] == {"version": "1.0"}

    def test_fetch_info_unreachable(self, plugin):
        """fetch_info returns ok=False with reason 'unreachable' on None."""
        plugin._manager = MagicMock()
        plugin._manager.fetch_info.return_value = None
        perms_mod = __import__("octoprint.access.permissions", fromlist=["Permissions"])
        perms_mod.Permissions.SETTINGS.can = MagicMock(return_value=True)

        with self._ctx():
            resp = plugin.on_api_command("fetch_info", {})
        data = resp.get_json()
        assert data["ok"] is False
        assert data["reason"] == "unreachable"

    def test_fetch_info_requires_settings_perm(self, plugin):
        """fetch_info raises when caller lacks SETTINGS permission."""
        plugin._manager = MagicMock()
        perms_mod = __import__("octoprint.access.permissions", fromlist=["Permissions"])
        perms_mod.Permissions.SETTINGS.can = MagicMock(return_value=False)

        with self._ctx():
            with pytest.raises(Forbidden):
                plugin.on_api_command("fetch_info", {})

    def test_test_connection_command_success(self, plugin):
        """test_connection returns ok=True and reason 'ok' on success."""
        plugin._manager = MagicMock()
        perms_mod = __import__("octoprint.access.permissions", fromlist=["Permissions"])
        perms_mod.Permissions.ADMIN.can = MagicMock(return_value=True)

        tc_patch = patch.object(
            WebcamdManager,
            "test_connection",
            return_value=(True, "ok"),
        )
        with self._ctx():
            with tc_patch:
                resp = plugin.on_api_command(
                    "test_connection",
                    {
                        "hostname": "printer.local",
                        "access_code": "secret",
                    },
                )
        data = resp.get_json()
        assert data["ok"] is True
        assert data["reason"] == "ok"

    def test_test_connection_timeout(self, plugin):
        """test_connection returns ok=False, reason 'timeout' on timeout."""
        plugin._manager = MagicMock()
        perms_mod = __import__("octoprint.access.permissions", fromlist=["Permissions"])
        perms_mod.Permissions.ADMIN.can = MagicMock(return_value=True)

        mock_event = MagicMock()
        mock_event.wait.return_value = False  # simulate timeout

        mock_thread = MagicMock()
        mock_thread.start.return_value = None

        ev_patch = patch(
            "octoprint_bambucam.threading.Event",
            return_value=mock_event,
        )
        th_patch = patch(
            "octoprint_bambucam.threading.Thread",
            return_value=mock_thread,
        )
        with self._ctx():
            with ev_patch:
                with th_patch:
                    resp = plugin.on_api_command(
                        "test_connection",
                        {
                            "hostname": "printer.local",
                            "access_code": "secret",
                        },
                    )
        data = resp.get_json()
        assert data["ok"] is False
        assert data["reason"] == "timeout"


# ---------------------------------------------------------------------------
# get_update_information
# ---------------------------------------------------------------------------


class TestGetUpdateInformation:
    """get_update_information() registers the plugin with update manager."""

    def test_returns_bambucam_key(self, plugin):
        """The returned dict contains the 'bambucam' key."""
        info = plugin.get_update_information()
        assert "bambucam" in info

    def test_github_url_present(self, plugin):
        """The pip URL points to the correct GitHub repository."""
        info = plugin.get_update_information()
        pip = info["bambucam"]["pip"]
        assert pip.startswith("https://github.com/Ajimaru/OctoPrint-BambuCam")

    def test_version_matches(self, plugin):
        """The current version in update info matches the plugin version."""
        info = plugin.get_update_information()
        assert info["bambucam"]["current"] == plugin._plugin_version


# ---------------------------------------------------------------------------
# _on_daemon_state
# ---------------------------------------------------------------------------


class TestOnDaemonState:
    """_on_daemon_state() broadcasts daemon state changes to the frontend."""

    def test_sends_plugin_message(self, plugin):
        """A plugin message with type, state and detail is sent."""
        plugin._on_daemon_state("crashed", {"returncode": 1})
        plugin._plugin_manager.send_plugin_message.assert_called_once_with(
            "bambucam",
            {
                "type": "daemon_state",
                "state": "crashed",
                "detail": {"returncode": 1},
            },
        )


class TestSettingsMigration:
    """on_settings_migrate prunes keys that no longer back anything."""

    @staticmethod
    def _plugin_with(plugin, present):
        """Point the settings mock at a config holding ``present`` keys."""
        plugin._settings.get = MagicMock(
            side_effect=lambda k: True if k[0] in present else None
        )
        plugin._settings.remove = MagicMock()
        return plugin

    def test_removes_obsolete_keys(self, plugin):
        """A config carrying the dead keys has them removed."""
        p = self._plugin_with(plugin, {"use_lockfiles", "recover_on_startup"})
        p.on_settings_migrate(p.get_settings_version(), None)
        removed = [c.args[0][0] for c in p._settings.remove.call_args_list]
        assert sorted(removed) == ["recover_on_startup", "use_lockfiles"]

    def test_skips_keys_that_are_absent(self, plugin):
        """A clean config triggers no removals."""
        p = self._plugin_with(plugin, set())
        p.on_settings_migrate(p.get_settings_version(), None)
        p._settings.remove.assert_not_called()

    def test_already_migrated_config_untouched(self, plugin):
        """A config already at the target version is left alone."""
        p = self._plugin_with(plugin, {"recover_on_startup"})
        p.on_settings_migrate(p.get_settings_version(), 1)
        p._settings.remove.assert_not_called()

    def test_settings_version_is_positive(self, plugin):
        """OctoPrint needs a version for the migrate hook to ever fire."""
        assert plugin.get_settings_version() >= 1


# ---------------------------------------------------------------------------
# event fan-out
# ---------------------------------------------------------------------------


class TestOnEventFanOut:
    """``on_event`` must reach every mixin that consumes printer events."""

    def test_all_consumers_are_called(self, plugin, monkeypatch):
        """Each consumer gets the event exactly once.

        Guards the explicit unbound-call pattern: the mixins each own a
        differently named hook, so a future ``super()`` refactor would silently
        drop consumers.
        """
        from octoprint_bambucam import AutoSyncMixin

        calls = []
        monkeypatch.setattr(
            AutoSyncMixin,
            "on_event",
            lambda _self, e, p: calls.append(("autosync", e)),
        )
        monkeypatch.setattr(
            type(plugin),
            "on_auto_led_event",
            lambda _self, e, p: calls.append(("auto_led", e)),
        )

        plugin.on_event("PrintStarted", {})

        assert [name for name, _ in calls] == ["autosync", "auto_led"]

    @staticmethod
    def _record_starts(plugin, monkeypatch):
        starts = []
        monkeypatch.setattr(type(plugin), "on_auto_led_event", lambda *args: None)
        monkeypatch.setattr(
            "octoprint_bambucam.AutoSyncMixin.on_event",
            lambda _self, e, p: starts.append(p["path"]) if e == "PrintStarted" else None,
        )
        return starts

    def test_the_end_of_the_print_before_starts_no_pipeline(self, plugin, monkeypatch):
        """The connector may report it while it asks for the print options."""
        from octoprint_bambucam import AutoSyncMixin

        synced, led = [], []
        monkeypatch.setattr(
            AutoSyncMixin, "on_event", lambda _self, e, p: synced.append(e)
        )
        monkeypatch.setattr(
            type(plugin), "on_auto_led_event", lambda _self, e, p: led.append(e)
        )

        plugin.on_event("PrintStarted", {})
        plugin.on_event("PrinterStateChanged", {"state_id": "STARTING"})
        plugin.on_event("PrintDone", {})
        assert "PrintDone" not in synced
        # The light still goes off when the options are closed without a print.
        assert "PrintDone" in led

        plugin.on_event("PrinterStateChanged", {"state_id": "OPERATIONAL"})
        plugin.on_event("PrintStarted", {})
        plugin.on_event("PrinterStateChanged", {"state_id": "PRINTING"})
        plugin.on_event("PrintDone", {})
        assert synced.count("PrintDone") == 1

    def test_a_resumed_print_is_no_new_start(self, plugin, monkeypatch):
        """The connector reports a resume as another ``PrintStarted``."""
        starts = self._record_starts(plugin, monkeypatch)

        plugin.on_event("PrintStarted", {"path": "first"})
        plugin.on_event("PrinterStateChanged", {"state_id": "PRINTING"})
        plugin.on_event("PrinterStateChanged", {"state_id": "PAUSED"})
        # Twice, as seen while a lost connection lingered beside the new one.
        for _ in range(2):
            plugin.on_event("PrintStarted", {"path": "resumed"})
            plugin.on_event("PrinterStateChanged", {"state_id": "STARTING"})
        plugin.on_event("PrintDone", {})
        plugin.on_event("PrintStarted", {"path": "second"})

        assert starts == ["first", "second"]

    def test_starts_without_a_pause_in_between_all_count(self, plugin, monkeypatch):
        """The dialog for the print options, and a print cancelled while paused."""
        starts = self._record_starts(plugin, monkeypatch)

        plugin.on_event("PrintStarted", {"path": "dialog"})
        plugin.on_event("PrinterStateChanged", {"state_id": "OPERATIONAL"})
        plugin.on_event("PrintStarted", {"path": "first"})
        plugin.on_event("PrinterStateChanged", {"state_id": "PAUSED"})
        plugin.on_event("PrinterStateChanged", {"state_id": "OPERATIONAL"})
        plugin.on_event("PrintStarted", {"path": "second"})

        assert starts == ["dialog", "first", "second"]

    def test_a_start_seen_first_during_a_pause_counts(self, plugin, monkeypatch):
        """OctoPrint restarted during the pause: there is no baseline yet."""
        starts = self._record_starts(plugin, monkeypatch)

        plugin.on_event("PrinterStateChanged", {"state_id": "PAUSED"})
        plugin.on_event("PrintStarted", {"path": "resumed"})

        assert starts == ["resumed"]
