"""Render presets (height/speed/crf) for the encode step.

Three viewing profiles plus an ``original`` archive profile. ``height`` is the
largest picture height, ``None`` keeps the recorded size; a smaller recording is
never enlarged. ``speed`` is a whole playback multiplier (``N×``): only every Nth
recorded picture is used, which keeps the recording's frame rate.
"""

from __future__ import annotations

# The slower x264 presets take several times as long and hardly improve this
# footage, where the whole picture changes from frame to frame.
X264_PRESET = "veryfast"

PRESETS = {
    "fast_720p": {"height": 720, "speed": 5, "crf": 26},
    "medium_1080p": {"height": 1080, "speed": 2, "crf": 23},
    "quality_1080p": {"height": 1080, "speed": 1, "crf": 20},
    "original": {"height": None, "speed": 1, "crf": 18},
}

DEFAULT_PRESET = "fast_720p"


def get_preset(name: str | None) -> dict:
    """Return the preset dict for ``name``, falling back to the default."""
    return PRESETS.get(name or "", PRESETS[DEFAULT_PRESET])


def preset_names() -> list:
    """Return the preset keys in display order."""
    return list(PRESETS.keys())


def build_vf(preset: dict) -> str:
    """Build the ffmpeg ``-vf`` filter string for a preset.

    Surplus pictures are dropped first, so only those in the clip are scaled.
    """
    filters = []
    speed = preset["speed"]
    if speed > 1:
        filters += [f"select='not(mod(n,{speed}))'", f"setpts=PTS/{speed}"]
    if preset["height"]:
        filters.append(f"scale=-2:'min({preset['height']},ih)'")
    return ",".join(filters) or "null"
