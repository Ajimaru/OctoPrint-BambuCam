# Development Guide

How Bambu Cam is built and how to work on it. Function-level documentation generated from
the docstrings and JSDoc comments is on the [Code Reference][code-reference] page; the
simple API is on the [HTTP API](HTTP-API.md) page and the raw-footage renderer on the
[Render Pipeline](Render-Pipeline.md) page.

## Setup

This section covers a local **development** setup. End users should install the
plugin through OctoPrint's Plugin Manager — see the
[README](https://github.com/Ajimaru/OctoPrint-BambuCam#installation).

### Prerequisites

- Python 3.9 to 3.15 (each tested in CI)
- An OctoPrint instance (a dedicated venv is recommended)
- A Bambu Lab P1P / P1S / A1 / A1 mini in **LAN mode** with its access code

### Clone & install

```bash
git clone https://github.com/Ajimaru/OctoPrint-BambuCam.git
cd OctoPrint-BambuCam

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# editable install with dev + test extras
pip install -e ".[develop]"
pip install pytest pytest-cov pre-commit

pre-commit install
```

Python lines are limited to 90 characters, comments, docstrings and strings included
(`ruff.toml`, `.flake8` and `.editorconfig` agree). The `ruff-check` hook and CI reject
longer lines, and `ruff format` does not wrap comments or strings, so break those by hand:
long strings by implicit concatenation, long dict values in parentheses. `# noqa: E501` is
only for what cannot be broken, such as URLs, long regexes or hex test data.

Every module, public class, function and method needs a docstring, and every named
JavaScript function, class and method a JSDoc block: they are what the
[Code Reference][code-reference] shows. The `check-code-docs` hook and CI reject code
without them; anonymous callbacks passed as object properties (`success:`, `read:`, ...)
are exempt. Check the whole plugin with `python .github/scripts/check_code_docs.py`.

### Run the tests

```bash
pytest tests/ -v
```

The suite enforces **90 % coverage** (`--cov-fail-under=90`, see
`pyproject.toml`).

### Run inside OctoPrint

Install the plugin into the same environment as an OctoPrint instance and start
OctoPrint. Configure the printer IP and access code under
**Settings → Plugins → Bambu Cam**, then use **Test connection** before saving.
The tests don't need OctoPrint, so the dev venv above does not contain it yet.

```bash
pip install OctoPrint
octoprint serve
```

The plugin starts the bundled daemon automatically after OctoPrint finishes
booting (`on_after_startup`), provided `enabled` is set and both `hostname` and
`access_code` are configured.



## Architecture

Bambu Cam has two functional halves. The **live stream** runs through a
supervised **vendored daemon** (the MJPEG server). The **timelapse and printer
controls** talk to the printer directly from the plugin over FTPS and MQTT. A
single **frontend viewmodel** (JavaScript) drives the settings dialog, webcam
tab and timelapse tab.

### Components

| Layer             | File                                                | Role                                                                |
| ----------------- | --------------------------------------------------- | ------------------------------------------------------------------- |
| Plugin            | `octoprint_bambucam/__init__.py`                    | Wires OctoPrint mixins, exposes the webcam + simple API.            |
| Daemon supervisor | `octoprint_bambucam/daemon.py`                      | Spawns/monitors/restarts the MJPEG child process.                   |
| Vendored daemon   | `octoprint_bambucam/vendor/webcamd_bambu/webcam.py` | MJPEG HTTP server talking to the printer camera (TCP 6000).         |
| Timelapse ops     | `octoprint_bambucam/timelapse_ops.py`               | Copy/move/delete batches + `.avi` → `.mp4` transcode (mixin).       |
| Auto-sync         | `octoprint_bambucam/autosync.py`                    | Pulls the new timelapse after a print, once the system is idle.     |
| FTPS client       | `octoprint_bambucam/ftp.py`                         | Implicit-TLS FTPS to the printer's SD card (TCP 990).               |
| Connector light   | `octoprint_bambucam/connector_led.py`               | Drives the light over BambuConnector's open connection (preferred). |
| MQTT client       | `octoprint_bambucam/mqtt.py`                        | Fallback light control over the printer's MQTT broker (TCP 8883).   |
| Transcoder        | `octoprint_bambucam/transcode.py`                   | Wraps OctoPrint's ffmpeg for the `.avi` → `.mp4` re-encode.         |
| Connector probe   | `octoprint_bambucam/bambu_connector.py`             | Best-effort auto-config from OctoPrint-BambuConnector.              |
| Frontend          | `octoprint_bambucam/static/js/BambuCam.js`          | Settings panel, connection test, stream `<img>`, timelapse tab.     |

### Mixins used

`BambucamPlugin` combines OctoPrint mixins with five of its own
(`TimelapseOpsMixin`, `AutoSyncMixin`, `IpcamSyncMixin`, `RawFilesOpsMixin` —
the latter two are the [Raw Files render pipeline](Render-Pipeline.md) — and
`AutoLedMixin` for the automatic chamber light):

- `StartupPlugin` / `ShutdownPlugin` — start and stop the daemon with OctoPrint.
- `SettingsPlugin` — defaults, restricted paths, restart-on-change.
- `TemplatePlugin` — settings, webcam and timelapse Jinja2 templates.
- `AssetPlugin` — bundles `BambuCam.js` and `BambuCam.css`.
- `SimpleApiPlugin` — all the GET/POST commands (see the
  [HTTP API](HTTP-API.md)).
- `EventHandlerPlugin` — drives auto-sync and the automatic chamber light
  off OctoPrint's print/render events.
- `WebcamProviderPlugin` — registers the webcam and serves snapshots.

### High-level flow

```mermaid
flowchart LR
    boot["OctoPrint boot"] -- "on_after_startup" --> mgr["WebcamdManager.start()"]
    mgr --> daemon["webcam.py<br/>MJPEG on :8181"]
    daemon -- "TLS, TCP 6000" --> cam["Printer camera"]
    browser["Browser webcam view"] -- "MJPEG img" --> daemon
    ui["Settings · webcam · tabs"] -- "simple API" --> plugin["BambucamPlugin"]
    plugin -- "FTPS, TCP 990" --> sd["Printer SD card<br/>timelapses · /ipcam"]
    plugin -- "ffmpeg" --> mp4["OctoPrint timelapse folder"]
    plugin -- "Bambu Connector or MQTT 8883" --> light["Chamber light"]
    events["Print and render events"] --> plugin
```

See [Daemon supervisor](#daemon-supervisor) for the process lifecycle and
[Data flow](#data-flow) for the request paths.

## Data flow

Several distinct paths move data between the browser, the plugin, the daemon
and the printer. The live stream goes through the daemon; everything else
(timelapses, light) the plugin handles directly.

### 1. Live stream (browser → daemon)

The webcam tab renders an MJPEG `<img>` whose `src` is computed client-side:

```text
browser <img>  ──►  http://<host>:<port>/?stream  ──►  webcam.py  ──►  printer cam
```

- `stream_url_override` wins if set (reverse-proxy setups).
- Otherwise the frontend rewrites the loopback host to the **browser's current
  host** (`location.hostname`) — so live view only works when the daemon binds
  `0.0.0.0`, or when the browser runs on the OctoPrint host.

### 2. Snapshot & timelapse (plugin → daemon, loopback only)

```text
OctoPrint timelapse ─► take_webcam_snapshot ─► http://127.0.0.1:<port>/?snapshot
```

Snapshots **always** use the `127.0.0.1` loopback URL regardless of the bind
address, so they work even with the safe `bind_address = 127.0.0.1` default.

### 3. Timelapse management (plugin → printer SD card, FTPS)

```text
timelapse tab ─► simpleApi (list/copy/move) ─► ftp.py ─► SD card (TCP 990, TLS)
                                                  └─► transcode.py (ffmpeg → .mp4)
```

Operations are serialized over the printer's **single** FTPS connection
(thumbnails too). Copy keeps the SD original; move deletes it only after a
byte-for-byte verify; both run on a background thread and stream progress to the
tab via `timelapse_op` push messages. After a print, `autosync.py` runs this
same pipeline automatically once the printer and OctoPrint are both idle.

### 4. Light control & state (plugin → printer)

```text
light button ─► set_led ─┬─(preferred)─► connector_led.py ─► BambuConnector's
                         │                  open connection (bpm.BambuPrinter.light_state)
                         └─(fallback)──► mqtt.py ─► broker (TCP 8883, TLS)
```

The printer's MQTT broker tolerates only ~1-2 connections and **BambuConnector
already holds one**, so a second connection of our own times out intermittently.
The light is therefore driven, **when possible, over BambuConnector's existing
connection** (`connector_led.py`): it reaches the active OctoPrint 2.0
connection's `bpm.BambuPrinter` and sets its `light_state` property — the setter
publishes the toggle and the getter reports the real state, all on the
already-open socket. No extra connection, no slot contention.

Only when BambuConnector is **not** the active connection does `set_led` fall
back to our own `mqtt.py` client (`BambuMqttClient` one-shot, or the
`BambuMqttMonitor` standing connection while the webcam tab is open, which also
pushes `led_state` updates). The serial comes from OctoPrint-BambuConnector;
without it the button is hidden.

### 5. Control & status (settings dialog → plugin)

The frontend uses OctoPrint's simple-API:

| Action           | Call                                        | Permission |
| ---------------- | ------------------------------------------- | ---------- |
| Poll status      | `simpleApiGet("bambucam")`                  | SETTINGS   |
| Restart daemon   | `simpleApiCommand(..., "restart")`          | ADMIN      |
| Test connection  | `simpleApiCommand(..., "test_connection")`  | ADMIN      |
| Fetch `/?info`   | `simpleApiCommand(..., "fetch_info")`       | SETTINGS   |
| Detect connector | `simpleApiCommand(..., "detect_connector")` | SETTINGS   |
| ffmpeg status    | `simpleApiCommand(..., "ffmpeg_status")`    | SETTINGS   |
| Toggle light     | `simpleApiCommand(..., "set_led")`          | CONTROL    |

Status is polled every 10 s while the settings dialog is open. The plugin also
pushes `daemon_state`, `timelapse_op`, `convert_op`, `auto_sync`, `led_state`,
`pipeline`, `render_job` and `ipcam_download` messages over the data updater.

See the [HTTP API reference](HTTP-API.md) for request/response
shapes.

## Daemon supervisor

`WebcamdManager` (`octoprint_bambucam/daemon.py`) runs the vendored
`webcam.py` as a supervised child process. See the
[Python API][code-reference] for the full method reference; this page
explains the design.

### Responsibilities

- **start / stop / restart** the child process.
- **Log pumping** — child `stdout`/`stderr` is forwarded into the plugin logger,
  with `--loghttp` request lines routed to a separate rotating HTTP log file.
- **Watchdog** — restarts the daemon after unexpected exits with exponential
  backoff, giving up after too many crashes in a window. A printer that is
  **offline** (powered off / unreachable) is treated as an expected state, not a
  crash — see [Printer-offline handling](#printer-offline-handling).

### Working directory

The child is launched with `cwd=VENDOR_DIR` so `webcam.py` can resolve its
bundled `SourceCodePro-Regular.ttf` watermark font via a relative path when
`--showfps` is enabled.

### Single-daemon guarantee

Two daemons must never run in parallel (they would fight over the same port). A
monotonic **generation** counter enforces this:

- `stop()` and `_spawn()` both bump `self._generation`.
- Each watchdog is tied to the generation of its spawn.
- A watchdog that notices `generation != self._generation` is _superseded_ and
  bows out immediately, leaving only the newest watchdog to act.

`start()` also calls `stop()` **outside the lock** first (since `stop()` blocks
on `process.wait()`), guaranteeing teardown of any previous instance before a
new one is spawned.

### Backoff & give-up policy

```mermaid
flowchart TB
    exit(["daemon process exits"]) --> code{"exit code 75?<br/>(printer offline)"}
    code -- "yes" --> offline["state offline<br/>reconnect after 30 s<br/>(not counted, never gives up)"]
    code -- "no" --> auto{"autorestart on?"}
    auto -- "no" --> stop["stop"]
    auto -- "yes" --> count{"crashes in restart_window<br/>≤ max_restarts?"}
    count -- "yes" --> backoff["sleep 2 s → 4 s → … max 60 s<br/>respawn"]
    count -- "no" --> gave["state gave_up<br/>notify, stop"]
```

A healthy run longer than 60 s resets the backoff to 2 s.

Defaults: `max_restarts = 5`, `restart_window = 300 s`.

### Printer-offline handling

A printer that is powered off or otherwise unreachable is a normal, expected
condition — not a crash — so it is handled separately from the backoff/give-up
policy above.

`webcam.py` distinguishes the two cases by **exit code**:

| Exit code          | Meaning                       | Watchdog reaction                    |
| ------------------ | ----------------------------- | ------------------------------------ |
| `75` (EX_TEMPFAIL) | Printer unreachable (offline) | Reconnect at a fixed 30 s interval   |
| `70` (EX_SOFTWARE) | Any other unexpected failure  | Normal crash path (backoff, give-up) |

When the printer is unreachable, `webcam.py` first retries a few times
internally (absorbing brief outages and reboots) while serving a **"Printer
Offline"** placeholder frame on the MJPEG stream — so the browser and any
`ffmpeg` consumer keep receiving a valid image instead of a frozen last frame or
a torn-down stream. If the printer stays unreachable it exits with `75`.

The watchdog then treats `75` specially: it emits an `offline` state and
respawns after a calm fixed interval (30 s) **without** counting the exit
against `max_restarts` and **without** ever giving up. The stream therefore
recovers automatically once the printer comes back online. Setting
`autorestart = False` disables this reconnect as well.

### State notifications

On `started`, `stopped`, `crashed`, `offline`, and `gave_up`, the manager
invokes the `on_state_change(state, detail)` callback. The plugin forwards these
to the browser via `send_plugin_message`, where the frontend reloads the stream
on `started`, shows an error `PNotify` on `gave_up`, and an informational
`PNotify` on `offline` (since an offline printer is expected and recovers on its
own).

### Connection probe

`WebcamdManager.test_connection(hostname, access_code)` performs the Bambu LAN
camera handshake directly (TLS to port `6000`, the §2.2 auth frame) and returns
one of `ok`, `unreachable`, `auth_failed`, `timeout`, `error` — without
starting the daemon. This backs the settings dialog's **Test connection**
button.

## OctoPrint integration

How the plugin plugs into OctoPrint's extension points.

### Webcam provider

`get_webcam_configurations()` returns a single `Webcam` object named
`bambucam`:

- `canSnapshot=True`, `snapshotDisplay` set to the loopback snapshot URL.
- `compat` (`WebcamCompatibility`) carries the stream URL, a `16:9` ratio, and
  the snapshot URL for legacy consumers.
- `extras` exposes the raw `stream` URL and `port`.

`take_webcam_snapshot(webcamName)` is a generator that streams the JPEG bytes
from `http://127.0.0.1:<port>/?snapshot`. It raises
`WebcamNotAbleToTakeSnapshotException` if the daemon is not running.

### Simple API

`get_api_commands()` declares the daemon, timelapse, connector and light
commands. `is_api_protected()` returns `True` and authorization is enforced per
command — **SETTINGS** for reads, **ADMIN** for SD-card writes and daemon
control, **CONTROL** for the light toggle. See the
[HTTP API reference](HTTP-API.md) for the full command list,
permissions and request/response shapes.

Network-bound commands run on a background thread with a request cap
(`test_connection` ~12 s, `list_timelapses` ~30 s, `set_led` ~20 s); batch
copy/move/convert return immediately and report progress via push messages.

### Event handler

`on_event()` (via `EventHandlerPlugin`) tracks OctoPrint's print and
movie-render state. When a print ends, it triggers an after-print **auto-sync**
once the printer has stopped _and_ OctoPrint has finished rendering its own
timelapse — so two ffmpeg encodes never overlap. See
[Daemon supervisor](#daemon-supervisor) and the auto-sync flow in
[Data flow](#data-flow).

`on_event()` also drives the **automatic chamber light** when `auto_led` is
on: `PrintStarted` switches the printer light on, the end of the print (done,
failed or cancelled) switches it off, each after its own configurable delay. A
pause is not an end. The switch runs on a daemon thread — the event handler
only arms it, so OctoPrint's event thread is never blocked — and shares the
manual toggle's busy flag, because the printer's MQTT broker tolerates very few
connections. A manual toggle during a print takes precedence until the next
`PrintStarted`; before switching off it also reads the printer's real state, so
a light switched at the printer's own display is left alone. See [Configuration](Configuration.md).

The Bambu connector reports a resumed print as `PrintStarted` again. `on_event()`
drops that start unless the printer was idle in between (`PrinterStateChanged`), so
the baselines, the print date and a manual light toggle survive a pause.

Nothing here opens an FTPS session right at `PrintStarted`: the connector reads
files at that moment itself, on the thread that keeps its MQTT connection alive,
other plugins fetch the print file, and the printer serves hardly more than one
session at a time. Both baselines (SD-card videos, then `/ipcam`) are listed one
after the other, `_BASELINE_DELAY_SECONDS` later. The connector may also report the
end of the print before while it asks for the print options; a `PrintDone` before
the printer was ever `PRINTING` starts no pipeline.

It also records **real print dates**. Shortly after `PrintStarted` it snapshots the SD
card's videos (name → size); on `PrintDone` it waits for the printer to finish
rendering, finds the video that is new or grew since the snapshot, and stores
its real print-end time in the `print_dates` setting. This is the only reliable
date source for uncopied videos, because the A1 mini's camera clock is wrong in
LAN-only mode — see the date note in
[Configuration](Configuration.md).

### Timelapse extensions

The `octoprint.timelapse.extensions` hook (`get_timelapse_extensions()`) adds
`avi` to OctoPrint's recognized timelapse extensions, so copied Bambu `.avi`
files show up in OctoPrint's native Timelapse tab alongside `.mp4`.

### Templates & assets

`get_template_configs()` registers a `settings` template
(`bambucam_settings.jinja2`), a `webcam` template (`bambucam_webcam.jinja2`,
with the live-stream light toggle) and a `tab` template
(`bambucam_tab.jinja2`, the SD-card timelapse manager). All use custom
bindings; `is_template_autoescaped()` returns `True`.

`get_assets()` bundles `js/BambuCam.js` and `css/BambuCam.css`.

### Backup excludes hook

`get_additional_backup_excludes()` (the
`octoprint.plugin.backup.additional_excludes` hook) keeps the bulky render
intermediates out of OctoPrint backups: `render/raw/chunks`, `render/work` and
`render/trash` are excluded (chunks are re-harvestable from the printer,
work/trash are transient), while the small `render/thumbs` and
`render/metadata` stay in so restored thumbnails still match the rendered
videos. When the user excludes "timelapse" in the backup dialog, the whole
`render/` tree is dropped for consistency. Details in the
[render pipeline](Render-Pipeline.md) storage section.

### Software update hook

`get_update_information()` wires the `bambucam` plugin into OctoPrint's
software-update plugin as a `github_release` check against
`Ajimaru/OctoPrint-BambuCam`, registered through the
`octoprint.plugin.softwareupdate.check_config` hook.

## Settings handling

Settings defaults live in `BambucamPlugin.get_settings_defaults`. The full
reference (types, effects) is on the
[Configuration reference](Configuration.md) page; this page covers
the **behaviour** around settings.

### Restart-on-change

A subset of keys requires the daemon to be restarted when changed. These are
listed in the module-level `DAEMON_SETTINGS` tuple:

```python
DAEMON_SETTINGS = (
    "enabled",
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
)
```

`on_settings_save` snapshots these keys before and after the save. If any
changed:

- and the plugin is **enabled** → `WebcamdManager.restart(config)`.
- and the plugin is **disabled** → `WebcamdManager.stop()`.

`stream_url_override` is deliberately **not** in `DAEMON_SETTINGS`: it only
affects the URL the browser uses, so no daemon restart is needed. The same goes
for the timelapse and connector keys (`config_source`, `download_suffix`,
`transcode_to_mp4`, `auto_sync*`) — they are read on demand by
the timelapse/auto-sync paths and never touch the running daemon.

### Restricted paths

```python
def get_settings_restricted_paths(self):
    return {"admin": [["access_code"]]}
```

The access code is **admin-restricted** — it is never sent to non-admin clients
in the settings tree.

### Config translation

`_daemon_config()` converts the stored settings into the typed dict consumed by
`WebcamdManager`, which `_build_argv()` then turns into `webcam.py` CLI flags.

## UI placements

The frontend viewmodel (`BambuCam.js`) binds three OctoPrint UI surfaces.

### Settings dialog

Template: `bambucam_settings.jinja2`, bound to `#settings_plugin_bambucam`.
Split into six tabs:

- **Connection** — a Configuration dropdown (`Manual` / `Auto` from Bambu
  Connector; `Auto` is disabled when the connector is unavailable), printer IP /
  hostname and access code (read-only in auto mode), and a **Test connection**
  button (`testConnection`).
- **Webcam Image** — resolution override, rotation, FPS watermark and
  activity-dot overlays for the live webcam stream, plus a **Printer light**
  group: **Switch the printer light automatically** (`auto_led`) with its
  **switch-on** and **switch-off delays**, which only appear while the toggle
  is on. See the
  [configuration reference](Configuration.md).
- **Printer Timelapse** — the `.avi` → `.mp4` conversion toggle with an
  **ffmpeg indicator** (`fetchFfmpegStatus`), a **"Use the print job's gcode
  preview as the thumbnail"** toggle (`sd_thumb_from_gcode`), plus the auto-sync
  controls for the timelapse the printer records itself.
- **Raw Files Render** — the render pipeline settings (auto-download,
  auto-render, a **gcode-preview thumbnail** toggle (`raw_thumb_from_gcode`),
  a **Show the "Raw Files" subtab** toggle (`render_tab_visible`, cosmetic
  only), presets, render-queue performance, retention). The queue-scoped performance
  options — **Render only when idle**, **Max queue size**, **Render timeout** —
  apply to the raw-chunk render only. See the
  [configuration reference](Configuration.md#raw-files-render-pipeline).
- **Advanced** — daemon (port / bind address / restart policy), the
  **ffmpeg/ffprobe path overrides** and **ffmpeg threads** (these govern _all_
  the plugin's ffmpeg work — both the raw render and the printer-timelapse
  `.avi`→`.mp4` conversion — so they live here, not in the render tab; empty
  paths fall back to OctoPrint's webcam ffmpeg), and diagnostics: the **Fetch
  info** button (`fetchInfo`) and **Restart**
  (`restartDaemon`), plus copyable snapshot/stream URLs.
- **Info** — links to the wiki and the credits for webcamd-bambu.

Each option's help text lives in a small **"?" tooltip** beside its label
(hover, tap or keyboard-focus to reveal it — the `help()` macro at the top of
the template). `static/js/settings_help.js` shows the text in a single bubble
appended to the page body: centered above the icon, clamped to the viewport so
it can't be clipped at the dialog edges, flipping below the icon when there is
no room above. The look is in `static/css/settings_help.css`. Warnings,
requirements, live status and links stay visible below the field instead.

The two options that copy data off the printer's SD
card — **Automatically pull new timelapses** (Printer Timelapse tab) and
**Auto-download /ipcam chunks** (Raw Files Render tab) — additionally keep a
persistent amber **info box** under the toggle warning that the transfer is slow
and can make the printer's touchscreen sluggish; the rest of their help is in
the tooltip.

The status panel (running state, PID, encode FPS, session count, last error) is
polled every 10 s while the dialog is open (`onSettingsShown` /
`onSettingsHidden`), which also runs `detectConnector` and `fetchFfmpegStatus`.

### Webcam tab

Template: `bambucam_webcam.jinja2`, bound to `#bambucam_webcam_container`.

Renders the MJPEG `<img id="bambucam_stream">` plus a **light toggle** button
overlaid on the stream (`toggleLed`, shown only when `ledAvailable`). The
button also reflects **automatic** switches: the auto-LED path pushes the same
`led_state` message the MQTT monitor uses, and the handler ignores a push that
would stomp a click still in flight. The viewmodel:

- computes the stream `src` (`streamUrl`), appending a cache-buster.
- shows a load/error state (`onStreamLoaded` / `onStreamErrored`).
- **retries** every 10 s on error (the daemon may still be starting).
- reloads the stream 2 s after settings are saved or the daemon reports
  `started`.

### Bambu Cam tab

Template: `bambucam_tab.jinja2`, bound to `#tab_plugin_bambucam`. Holds two
subtabs, **Timelapse** and **Raw Files**. This is the plugin's only tab —
`bambucam_raw.jinja2` is included by this template rather than registered as a
tab of its own, so it renders inside the bound element.

#### Timelapse subtab

The SD-card timelapse manager: a list (preview thumbnail, details, status) with
multi-select and a sort menu, **Copy / Move / Delete** batch actions with live
progress, and a **"Local .avi files"** section for converting leftovers. Lazily
loads the list the first time the tab is shown (`onTabChange`).

While a post-print copy/harvest pipeline is running, a blue **"Copy in
progress"** banner shows and the automatic list refresh is held (so it can't
disturb the printer's single FTPS session); the list refreshes automatically
once the pipeline finishes. A user-initiated **Refresh** still works during the
hold.

#### Raw Files subtab

Template: `bambucam_raw.jinja2` (included in `bambucam_tab.jinja2`). The raw
`/ipcam` footage manager — see the
[render pipeline](Render-Pipeline.md).

- Toolbar: **Reload Library** (rescan `raw/chunks/`, local only) and
  **Fetch from printer** (manual `/ipcam` harvest, admin-only). Both are
  disabled while a print runs or the pipeline is busy. Clicking **Fetch from
  printer** raises a persistent "Fetching raw footage…" toast that stays up
  for the whole (often multi-minute) harvest and is dismissed automatically
  when it finishes (or the user can close it early).
- A **Disk used** total, and while a harvest runs a determinate **chunk-count
  progress bar** (`done/total`) with the **live download speed** of the chunk
  currently transferring beside it, plus a **Stop** button (admin-only,
  `cancel_harvest`) that aborts the pull mid-transfer — chunks already
  downloaded are kept and the group is left `incomplete` for a re-harvest.
- A group table (preview, **Print Job**, duration, resolution, size, status)
  with a preset picker + **Concat + Render** / **Discard** per group, and an
  expandable per-chunk list. Each present chunk has a **delete** button that
  permanently removes it and its slot-pair siblings (admin-only, confirmed).
  **Discard** (group-level, available whether or not the group was rendered)
  permanently deletes the whole group from disk; the per-chunk **delete**
  permanently removes a single chunk plus its slot-pair siblings — different
  scope, both immediate.
- A **render queue** table when jobs are active, with columns **Print Job** /
  Preset / State / Progress. Preset/State/Progress are given fixed narrow
  widths (their longest values are known) so the Print Job column takes the
  remaining slack; the preset shows its human label (e.g. "Quality 1080p").

Lazily scans the library the first time the subtab is shown, and reconciles the
pipeline state via `pipeline_status` on tab open (reload-safe).

### ViewModel dependencies

```js
OCTOPRINT_VIEWMODELS.push({
  construct: BambucamViewModel,
  dependencies: ["settingsViewModel", "loginStateViewModel", "printerStateViewModel"],
  elements: [
    "#settings_plugin_bambucam",
    "#bambucam_webcam_container",
    "#tab_plugin_bambucam",
  ],
});
```

`printerStateViewModel` gates move/delete in the UI while a print is running.

See the [JavaScript API][code-reference] for the generated method
reference.

## Testing

Tests live under `tests/` and run with `pytest`.

```bash
pytest tests/ -v
```

### Coverage gate

`pyproject.toml` configures coverage and a hard minimum:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "--cov=octoprint_bambucam --cov-report=term-missing --cov-fail-under=90"
```

A run below **90 %** coverage fails.

### Layout

| File                            | Covers                                          |
| ------------------------------- | ----------------------------------------------- |
| `tests/conftest.py`             | Shared fixtures / mocks.                        |
| `tests/test_plugin.py`          | `BambucamPlugin` mixin behaviour and the API.   |
| `tests/test_daemon.py`          | `WebcamdManager` lifecycle, watchdog, probe.    |
| `tests/test_timelapse_api.py`   | Timelapse/LED API commands and batch transfers. |
| `tests/test_ftp.py`             | FTPS client (implicit TLS, list/download).      |
| `tests/test_mqtt.py`            | MQTT light client and error classification.     |
| `tests/test_transcode.py`       | ffmpeg `.avi` → `.mp4` transcoder.              |
| `tests/test_autosync.py`        | After-print auto-sync gating.                   |
| `tests/test_auto_led.py`        | Automatic chamber light around a print.         |
| `tests/test_bambu_connector.py` | Connector auto-config discovery.                |

### Mocking strategy

The daemon supervisor spawns a real subprocess in production, so tests use
[`pytest-mock`](https://pypi.org/project/pytest-mock/) to patch
`subprocess.Popen`, sockets, and `urllib.request` — exercising the
start/stop/restart and generation/backoff logic without launching `webcam.py`
or touching a printer.

### CI

The `ci` workflow (`.github/workflows/ci.yml`) runs the lint hooks, the suite
on every supported OctoPrint and Python version, a build-and-load check of the
wheel and the catalog check; the `codeql` workflow covers security.

## Translations

English and German are included; the interface follows OctoPrint's language setting.

- Templates mark text with `{{ _("…") }}`, the JavaScript with `gettext()`. Sentences with
  values use placeholders, `_.sprintf(gettext("… %(name)s …"), {name: …})`, never concatenated
  pieces. In templates a literal `%` is written `%%`.
- `gettext` only exists once OctoPrint has started: call it inside functions or getters, never
  while a script loads.
- Strings OctoPrint itself translates (Save, Cancel, …) take OctoPrint's German wording. All
  catalogs are merged at runtime, so a different translation would also change OctoPrint's own
  interface.
- The catalogs are `translations/messages.pot` and
  `translations/<locale>/LC_MESSAGES/messages.po` with its compiled `.mo`. Both files are copied
  to `octoprint_bambucam/translations/`: templates read the `.mo`, the JavaScript strings come
  from the `.po`. `translations/README.txt` has the pybabel commands.
- The Translations job of the CI workflow fails when `messages.pot` or a catalog no longer
  matches the sources.

## Releases

The version lives only in `pyproject.toml`; the plugin reads it from the installed package
metadata. Pushing a tag `vX.Y.Z` that matches it runs `release.yaml`, which builds wheel,
sdist and the plugin zip (`OctoPrint-BambuCam-<version>.zip` and
`OctoPrint-BambuCam-latest.zip`) and creates a draft release; publish it by hand. Tags with
`a`, `b`, `rc` or `dev` become pre-releases. A draft is invisible to users:
`releases/latest` skips it, so the install link keeps serving the previous version until the
draft is published.

## Documentation and wiki sync

`docs/` is the source of this wiki: every `docs/*.md` file is a wiki page and the filename is
the page name. The `wiki-sync` workflow copies them to the wiki on every push to the release
or the development branch that touches the docs, the screenshots or the code, and regenerates
the [Code Reference][code-reference] from the docstrings and JSDoc comments,
leaving out the `test/` and `tests/` folders. Edits made directly in the wiki are
overwritten by the next sync; change the file under `docs/` instead, and link another page as
`Page.md`: the sync turns that into a wiki link. `Home`, `_Sidebar` and `_Footer` live only
in the wiki. Preview the generated pages locally with:

```bash
python .github/scripts/build_wiki.py /tmp/wiki-preview
```

[code-reference]: https://github.com/Ajimaru/OctoPrint-BambuCam/wiki/Code-Reference
