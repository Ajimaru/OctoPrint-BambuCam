"""Tests for octoprint_bambucam.render_presets."""

from octoprint_bambucam import render_presets


class TestPresets:
    """Preset lookup and filter-string building."""

    def test_get_preset_known(self):
        """A known preset name returns its dict."""
        preset = render_presets.get_preset("medium_1080p")
        assert preset["height"] == 1080
        assert preset["crf"] == 23

    def test_get_preset_default_fallback(self):
        """An unknown name falls back to the default preset."""
        preset = render_presets.get_preset("nope")
        assert preset == render_presets.PRESETS[render_presets.DEFAULT_PRESET]

    def test_preset_names(self):
        """All four presets are listed in order."""
        names = render_presets.preset_names()
        assert names == [
            "fast_720p",
            "medium_1080p",
            "quality_1080p",
            "original",
        ]

    def test_build_vf_drops_pictures_before_scaling(self):
        """Only every Nth picture is kept, and only those are scaled."""
        vf = render_presets.build_vf(render_presets.get_preset("fast_720p"))
        assert vf == "select='not(mod(n,5))',setpts=PTS/5,scale=-2:'min(720,ih)'"

    def test_build_vf_recorded_speed_keeps_every_picture(self):
        """A 1× preset only limits the height, and never enlarges."""
        vf = render_presets.build_vf(render_presets.get_preset("quality_1080p"))
        assert vf == "scale=-2:'min(1080,ih)'"

    def test_build_vf_original_changes_nothing(self):
        """The archive preset keeps the recorded size and speed."""
        assert render_presets.build_vf(render_presets.get_preset("original")) == "null"

    def test_speeds_are_whole(self):
        """Dropping all but every Nth picture needs a whole N."""
        for preset in render_presets.PRESETS.values():
            assert isinstance(preset["speed"], int)
            assert preset["speed"] >= 1
