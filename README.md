<!-- markdownlint-disable MD033 MD041 -->
<p align="center">
  <img src="assets/img/bambucam.svg" alt="OctoPrint‑BambuCam icon" width="96" />
</p>
<h1 align="center">OctoPrint‑BambuCam</h1>
<!-- markdownlint-enable MD033 MD041 -->

[![License](https://img.shields.io/github/license/Ajimaru/OctoPrint-BambuCam?style=flat-square&logo=gnu&logoColor=white)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9--3.15-blue?style=flat-square&logo=python&logoColor=white)](https://www.python.org)
[![OctoPrint](https://img.shields.io/badge/OctoPrint-1.10.0%2B-blue?style=flat-square&logo=octoprint&logoColor=white)](https://octoprint.org)
[![Release](https://img.shields.io/github/v/release/Ajimaru/OctoPrint-BambuCam?sort=semver&style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/releases/latest)
[![Pre-release](https://img.shields.io/github/v/release/Ajimaru/OctoPrint-BambuCam?include_prereleases&sort=semver&label=pre-release&style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/releases)
[![Downloads](https://img.shields.io/github/downloads/Ajimaru/OctoPrint-BambuCam/total?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/releases)
[![Made with Love](https://img.shields.io/badge/made_with-%E2%9D%A4%EF%B8%8F-ff69b4?style=flat-square)](https://github.com/Ajimaru/OctoPrint-BambuCam)

**Brings the camera of Bambu Lab printers into OctoPrint as a live stream and timelapse source.**\
**Manages the printer's SD-card timelapses and renders its raw footage into finished clips.**

<!-- markdownlint-disable MD033 -->
<p align="center">
  <img src="assets/img/live-stream.png" width="480" alt="Live camera stream with the light button">
  <br>
  <em>Live stream – the printer camera in OctoPrint, with a light switch on top</em>
</p>

<br>

<p align="center">
  <img src="assets/img/timelapses.png" width="480" alt="Timelapse tab with the SD-card videos, previews and copy status">
  <br>
  <em>Timelapse manager – copy, move or delete the printer's SD-card videos</em>
</p>

<!-- markdownlint-enable MD033 -->

## Highlights

- 📷 **Live MJPEG stream** – P1P, P1S, A1 and A1 mini in OctoPrint's webcam view and timelapses
- 🎞️ **SD-card timelapse manager** – copy, move and delete over FTPS, with previews and `.avi` → `.mp4` conversion
- 🤖 **Auto-sync** – pull the new timelapse after a print, once printer and OctoPrint are idle
- 🎬 **Raw footage renderer** – harvest the printer's high-res `/ipcam` chunks and render clips
- 💡 **Light control** – toggle the chamber light, or switch it with the print automatically
- 🔄 **Self-healing daemon** – restarts on crashes, shows an offline frame while the printer is off

## About this project

> [!NOTE]
> I built this plugin for my own printer setup with the help
> of AI, and if it helps others, even better. I have tested it to the best of my
> knowledge and ability; every change runs through an automated test suite, CI and security
> scanning (CodeQL, secret scanning). Disclosed here per the OctoPrint plugin
> guidelines. Issues and discussions are welcome.

## Installation

In OctoPrint, open **Settings → Plugin Manager → Get More…**, paste this URL
under **… from URL**, click **Install** and restart OctoPrint:

```text
https://github.com/Ajimaru/OctoPrint-BambuCam/releases/latest/download/OctoPrint-BambuCam-latest.zip
```

The link always installs the newest stable release; updates then arrive through
OctoPrint's Software Update. Pre-releases and older versions are on the
[releases page](https://github.com/Ajimaru/OctoPrint-BambuCam/releases).

## Documentation

Configuration, usage and development notes live in the **[wiki](https://github.com/Ajimaru/OctoPrint-BambuCam/wiki)**:

- [Configuration](https://github.com/Ajimaru/OctoPrint-BambuCam/wiki/Configuration) – every setting by tab
- [User Guide](https://github.com/Ajimaru/OctoPrint-BambuCam/wiki/User-Guide) – supported printers, stream, light, timelapses and raw footage
- [Render Pipeline](https://github.com/Ajimaru/OctoPrint-BambuCam/wiki/Render-Pipeline) – how raw footage becomes a clip
- [HTTP API](https://github.com/Ajimaru/OctoPrint-BambuCam/wiki/HTTP-API) – commands, permissions and push messages
- [Development Guide](https://github.com/Ajimaru/OctoPrint-BambuCam/wiki/Development-Guide) – architecture, daemon, data flow and code reference

## Code of Conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md).

## License

AGPL-3.0-or-later – see [LICENSE](LICENSE).

## Support

- 🐛 [Issues](https://github.com/Ajimaru/OctoPrint-BambuCam/issues) – bug reports and feature requests
- 💬 [Discussions](https://github.com/Ajimaru/OctoPrint-BambuCam/discussions) – questions, ideas and show-and-tell

## 100% Badge Coverage

Every status and quality badge of this project, grouped by topic.

<!-- markdownlint-disable MD033 -->
<details>
<summary>Show all badges</summary>

### 🏗️ Build & Test

[![CI](https://img.shields.io/github/actions/workflow/status/Ajimaru/OctoPrint-BambuCam/ci.yml?branch=main&style=flat-square&label=CI&logo=githubactions&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/actions/workflows/ci.yml?query=branch%3Amain)
[![CodeQL](https://img.shields.io/github/actions/workflow/status/Ajimaru/OctoPrint-BambuCam/codeql.yml?branch=main&style=flat-square&label=CodeQL&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/actions/workflows/codeql.yml?query=branch%3Amain)
[![Release](https://img.shields.io/github/actions/workflow/status/Ajimaru/OctoPrint-BambuCam/release.yaml?style=flat-square&label=release&logo=githubactions&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/actions/workflows/release.yaml)
[![Wiki sync](https://img.shields.io/github/actions/workflow/status/Ajimaru/OctoPrint-BambuCam/wiki-sync.yml?branch=main&style=flat-square&label=wiki&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/actions/workflows/wiki-sync.yml?query=branch%3Amain)

### 🧪 Code Quality

[![Code style: Ruff](https://img.shields.io/badge/code%20style-ruff-261230?style=flat-square&logo=ruff&logoColor=D7FF64)](https://github.com/astral-sh/ruff)
[![Imports: isort](https://img.shields.io/badge/%20imports-isort-%231674b1?style=flat-square&labelColor=ef8336&logo=python&logoColor=white)](https://pycqa.github.io/isort/)
[![Code style: prettier](https://img.shields.io/badge/code_style-prettier-ff69b4?style=flat-square&logo=prettier&logoColor=white)](https://github.com/prettier/prettier)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?style=flat-square&logo=pre-commit&logoColor=white)](https://pre-commit.com/)
[![Codacy](https://img.shields.io/codacy/grade/75d9ec1b49a64a3aae3615e21e6ff2ce/main?style=flat-square&logo=codacy&logoColor=white)](https://app.codacy.com/gh/Ajimaru/OctoPrint-BambuCam/dashboard?branch=main)
[![Coverage](https://img.shields.io/codecov/c/github/Ajimaru/OctoPrint-BambuCam/main?style=flat-square&logo=codecov&logoColor=white)](https://app.codecov.io/gh/Ajimaru/OctoPrint-BambuCam/tree/main)

### 🔄 Release

[![Versioning: PEP 440](https://img.shields.io/badge/versioning-PEP%20440-blue?style=flat-square&logo=python&logoColor=white)](https://peps.python.org/pep-0440/)
[![Release date](https://img.shields.io/github/release-date/Ajimaru/OctoPrint-BambuCam?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/releases)
[![Maintenance](https://img.shields.io/maintenance/yes/2026?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/graphs/commit-activity)

### 📊 Activity

[![Open issues](https://img.shields.io/github/issues/Ajimaru/OctoPrint-BambuCam?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/issues?q=is%3Aissue%20state%3Aopen)
[![Closed issues](https://img.shields.io/github/issues-closed-raw/Ajimaru/OctoPrint-BambuCam?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/issues?q=is%3Aissue%20state%3Aclosed)
[![Open PRs](https://img.shields.io/github/issues-pr/Ajimaru/OctoPrint-BambuCam?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/pulls?q=is%3Apr%20is%3Aopen)
[![Closed PRs](https://img.shields.io/github/issues-pr-closed/Ajimaru/OctoPrint-BambuCam?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/pulls?q=is%3Apr%20is%3Aclosed)
[![Last commit](https://img.shields.io/github/last-commit/Ajimaru/OctoPrint-BambuCam/main?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/commits/main)
[![Commit activity](https://img.shields.io/github/commit-activity/y/Ajimaru/OctoPrint-BambuCam?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/graphs/commit-activity)
[![Contributors](https://img.shields.io/github/contributors/Ajimaru/OctoPrint-BambuCam?style=flat-square&logo=github&logoColor=white)](https://github.com/Ajimaru/OctoPrint-BambuCam/graphs/contributors)

### 🧾 Metadata

![Code size](https://img.shields.io/github/languages/code-size/Ajimaru/OctoPrint-BambuCam?style=flat-square&logo=github&logoColor=white)
[![Security policy](https://img.shields.io/badge/security-policy-blue?style=flat-square&logo=github&logoColor=white)](SECURITY.md)
![Languages](https://img.shields.io/github/languages/count/Ajimaru/OctoPrint-BambuCam?style=flat-square&logo=github&logoColor=white)
![Top language](https://img.shields.io/github/languages/top/Ajimaru/OctoPrint-BambuCam?style=flat-square&logo=github&logoColor=white)

</details>
<!-- markdownlint-enable MD033 -->

---

![Stars](https://img.shields.io/github/stars/Ajimaru/OctoPrint-BambuCam?style=social&logo=github)
![Forks](https://img.shields.io/github/forks/Ajimaru/OctoPrint-BambuCam?style=social&logo=github)
![Watchers](https://img.shields.io/github/watchers/Ajimaru/OctoPrint-BambuCam?style=social&logo=github)

**Like this plugin?** ⭐ Star the repo and share it with the OctoPrint community!
