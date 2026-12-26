<!-- markdownlint-disable MD033 -->

# User Guide

Bambu Cam brings the camera of Bambu Lab printers into OctoPrint and manages the timelapses the
printer records. Settings are described on the [Configuration](Configuration.md) page.

The interface follows OctoPrint's language setting; English and German are included.

## Supported printers

| Series    | Camera stream | Timelapse manager (FTPS) | Light toggle (MQTT) | Tested |
| --------- | :-----------: | :----------------------: | :-----------------: | :----: |
| A1 mini   |      ✅       |            ✅            |         ✅          |   ✅   |
| A1        |      ✅       |            ✅            |         ⚠️          |   —    |
| P1P / P1S |      ✅       |            ✅            |         ⚠️          |   —    |
| X1 / X1C  |      ❌       |            ⚠️            |         ⚠️          |   —    |

Legend: ✅ works · ⚠️ should work but **untested** on that model · ❌ not
supported. All printers need **LAN mode** with
the access code from the printer's _Network_ settings.

> **Note:** The printer camera delivers roughly **0.5–2 FPS** by design — that
> is a limitation of the printer firmware, not the plugin. If Bambu Studio or
> the Bambu Handy app is watching the camera simultaneously, the connection may
> fail.

## Compatibility

Bambu Cam requires **OctoPrint ≥ 1.10.0**.

Almost everything works on the
OctoPrint 1.x series in **manual mode** (you type the printer IP and access
code yourself). Two convenience features build on
[OctoPrint-BambuConnector](https://github.com/OctoPrint/OctoPrint-BambuConnector),
which is part of OctoPrint's 2.0 connector architecture, so they are only
available on **OctoPrint 2.0+ with Bambu Connector set up**.

| Feature                                              | OctoPrint 1.x | OctoPrint 2.0 + Bambu Connector |
| ---------------------------------------------------- | :-----------: | :-----------------------------: |
| Live MJPEG stream & snapshot                         |      ✅       |               ✅                |
| Auto-managed daemon (restart / offline-resilient)    |      ✅       |               ✅                |
| WebcamProvider (multicam) integration                |      ✅       |               ✅                |
| Manual configuration (IP + access code)              |      ✅       |               ✅                |
| Connection test                                      |      ✅       |               ✅                |
| SD-card timelapse list / thumbnails                  |      ✅       |               ✅                |
| Copy / move / delete timelapses (FTPS)               |      ✅       |               ✅                |
| `.avi` → `.mp4` transcode + ffmpeg indicator         |      ✅       |               ✅                |
| Convert local `.avi` files                           |      ✅       |               ✅                |
| Auto-sync after a print (`MovieDone`)                |      ✅       |               ✅                |
| Rotation, FPS watermark, activity dot                |      ✅       |               ✅                |
| **Auto-config** (reuse Connector IP / access code)   |      ❌       |               ✅                |
| **Light toggle** (needs the printer serial via MQTT) |      ❌       |               ✅                |

On OctoPrint 1.x the two unavailable features degrade gracefully: the
**Configuration** dropdown stays on `Manual` (the `Auto` option is disabled),
and the light button is hidden. Nothing errors — you just configure the printer
manually and lose the LED control.

## How it works

For the **live stream**, the plugin bundles and supervises
[webcamd-bambu](https://github.com/disconn3ct/webcamd-bambu) (`bambu` branch),
a small MJPEG HTTP server that connects to the printer's camera port (TCP 6000,
TLS) using the LAN access code. Bambu Cam starts the daemon automatically after
OctoPrint boots, monitors it, restarts it after crashes, and reconfigures it
when you change settings.

The other features talk to the printer directly from the plugin, no daemon
involved: **timelapse management** over FTPS (TCP 990) and the **light toggle**
over the printer's local MQTT broker (TCP 8883) — both using the same LAN access
code.

## Live stream and light

<img src="../assets/img/live-stream.png" width="588" alt="Live camera stream with the light button">

The live stream appears in OctoPrint's webcam view. When the printer is off, the stream shows a
"Printer Offline" frame and reconnects on its own once the printer is back. The **Light**
button over the stream switches the chamber light (needs the Bambu Connector, see
[Compatibility](#compatibility)).

### Automatic printer light

Found under **Webcam Image → Printer light**. With it on, the chamber light
goes **on** when a print starts and **off** when it ends — finished, failed or
cancelled. A **pause does not** switch it off, since you often pause
specifically to look inside. Both delays are free in seconds (`0` =
immediately): raise the on-delay to skip bed levelling and purging, raise the
off-delay to keep the finished part lit for a while.

A **manual toggle wins**: switching the light by hand on the live stream while
a print is running keeps the automation off it until the next print starts.
Switching it off **at the printer's own display** also counts — before the
automation switches off, it checks the real state and leaves an already-off
light alone. The light is switched off rather than restored to whatever it was
before the print, because that state is often unknown. A pending switch is lost
if OctoPrint restarts.

## Manage SD-card timelapses

<img src="../assets/img/timelapses.png" width="588" alt="Timelapse tab with the SD-card videos, previews and copy status">

P1/A1 printers record timelapses onto their (micro-)SD card. The **Bambu Cam
Timelapse** tab browses and manages them over FTPS — no need to pull the card
or open Bambu Studio. Each row shows size, date, a clickable preview thumbnail
and a **✓ Copied** badge; checkboxes allow multi-select with per-file progress.

- **Copy** downloads into OctoPrint's `timelapse` folder (SD original kept).
- **Move** copies, then deletes the original **only after** a byte-for-byte
  verify. **Delete** removes from the card after a confirmation.
- Copied/converted videos appear in OctoPrint's native **Timelapse** tab.

Notes and safety:

- **Automatic `.avi` → `.mp4` conversion (on by default).** Bambu records
  Motion-JPEG `.avi`, which many players can't open, so copies are re-encoded to
  H.264 `.mp4` via **OctoPrint's own ffmpeg**. If ffmpeg isn't configured, the
  `.avi` is kept. Leftover `.avi` (off/skipped/failed) can be converted later
  from the **"Local .avi files"** section at the bottom of the tab.
- **Auto-sync (opt-in).** Pull a print's new timelapse automatically once the
  system is idle — **printer stopped AND OctoPrint done rendering** — so two
  ffmpeg encodes never overlap. A tunable delay covers the SD-card write.
- **Move, delete and conversion are blocked while a print is running**; copy is
  always allowed (read-only). All SD writes are **admin-only**, the access code
  never appears in any log, and re-copying asks first then saves a numbered copy
  (`…-1.mp4`).

## Render raw /ipcam footage

<img src="../assets/img/raw-files.png" width="588" alt="Raw Files tab with harvested print groups">

Besides the finished SD-card timelapse, the A1 mini continuously records **raw
high-resolution MJPEG chunks** (1680×1080) into its `/ipcam` ring buffer —
even when the on-screen timelapse is off. The **Raw Files** tab turns that
footage into finished clips:

- **Harvest per print.** With _Auto-download /ipcam chunks_ enabled, the
  plugin snapshots `/ipcam` at print start and pulls this print's new chunks
  after the print ends (after the SD-card auto-sync, one FTPS session at a
  time). A manual **Fetch from printer** button covers prints the plugin
  didn't see. The live stream is paused during the pull — the printer serves
  FTPS at roughly 180 KB/s and the stream would compete for the same link.
  A running harvest shows a progress bar with live download speed and can be
  **stopped** at any time; chunks already downloaded are kept for a
  re-harvest.
- **Concat + render.** Pick a quality preset (fast 720p up to full-resolution
  archive) and render a group; ffmpeg concatenates the chunks losslessly and
  re-encodes them to H.264 `.mp4`. The clip lands in OctoPrint's native
  **Timelapse** tab, thumbnail included. Rendering waits for printer idle by
  default, and an optional auto-render queues the job right after a complete
  download.
- **Manage the library.** Groups show duration, resolution, size and a
  preview; expand a group to include/exclude or delete individual chunks.
  Rendered groups stay listed for re-rendering with another preset and can be
  aged out automatically (`chunks_retention_days`).

Everything is admin-gated like the SD-card operations; fetching and rendering
are blocked while a print runs. The [Render Pipeline](Render-Pipeline.md) page has the full architecture.

## Security

The access code is never logged or exposed to the browser, printer connections
run over TLS, and privileged SD-card/light actions are permission-gated. See the
**[Security model](https://github.com/Ajimaru/OctoPrint-BambuCam/blob/main/SECURITY.md#security-model)** in [SECURITY.md](https://github.com/Ajimaru/OctoPrint-BambuCam/blob/main/SECURITY.md)
for the full posture and how to report a vulnerability.
