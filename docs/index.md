# OctoPrint-BambuCam

Live MJPEG camera stream from Bambu Lab printers — inside OctoPrint.

[![License](https://img.shields.io/github/license/Ajimaru/OctoPrint-BambuCam)](https://github.com/Ajimaru/OctoPrint-BambuCam/blob/main/LICENSE)
[![OctoPrint](https://img.shields.io/badge/OctoPrint-1.10.0%2B-blue.svg)](https://octoprint.org)
[![Python](https://img.shields.io/badge/python-3.9--3.15-blue.svg?style=flat-square)](https://python.org)

!!! note "What this site is"

    This is the **developer and API documentation** for the plugin. For
    installation and end-user instructions, see the
    [project README](https://github.com/Ajimaru/OctoPrint-BambuCam#readme).

## What it does

For the **live stream**, BambuCam bundles and supervises a small MJPEG HTTP
server ([webcamd-bambu](https://github.com/disconn3ct/webcamd-bambu), `bambu`
branch) that connects to a Bambu Lab printer's camera port (TCP `6000`, TLS).
Its other features talk to the printer directly: **SD-card timelapse**
management over FTPS (TCP `990`), and **light control** through
OctoPrint-BambuConnector's connection (falling back to its own MQTT on TCP
`8883`). Everything is exposed to OctoPrint through the standard webcam,
settings, template, asset, event-handler and simple-API mixins.

## Highlights

- **Live MJPEG stream** of P1P / P1S / A1 / A1 mini cameras in OctoPrint.
- **Auto-managed daemon** — starts after boot, restarts on crash with backoff,
  reconfigures on settings change, and rides out a powered-off printer.
- **SD-card timelapse manager** — list, copy, move, delete over FTPS, with
  thumbnails and automatic `.avi` → `.mp4` conversion.
- **Auto-sync** — pull a print's new timelapse automatically once idle.
- **Raw Files render pipeline** — harvest the printer's raw high-res `/ipcam`
  chunks per print (stoppable mid-pull) and concat + render them to `.mp4`
  with quality presets, queued and idle-gated.
- **Light toggle** & **auto-config** via OctoPrint-BambuConnector.
- **Security hardened** — access code never logged or exposed; printer TLS
  floored at 1.2; privileged actions permission-gated; loopback-only snapshots.

## Supported printers

| Series       | Supported | Notes                                     |
| ------------ | :-------: | ----------------------------------------- |
| P1P / P1S    |    ✅     | LAN mode, access code required            |
| A1 / A1 mini |    ✅     | LAN mode, access code required            |
| X1 / X1C     |    ❌     | Uses RTSPS (port 322), different protocol |

## Documentation map

- **[Getting started](getting-started.md)** — clone, install, run the dev stack.
- **[Architecture](architecture/overview.md)** — how the plugin and daemon fit
  together.
- **[API](api/python.md)** — auto-generated Python and JavaScript references.
- **[Frontend](frontend/ui-placements.md)** — UI placements and i18n.
- **[Security](security.md)** — threat model and hardening.
- **[Development](development/contributing.md)** — contributing, testing,
  building these docs, releases.
- **[Reference](reference/configuration.md)** — settings keys and the HTTP API.
