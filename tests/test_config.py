import textwrap

from clipfarm.config import load_config


def test_load_config(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text(textwrap.dedent("""\
        [niche]
        keywords = "gadgets tech"
        sources = 2

        [segment]
        duration_seconds = 25

        [tts]
        voice = "fr-FR-TestVoice"
        text = "Coucou"

        [whisper]
        model = "base"
        """))
    config = load_config(path)
    assert config.keywords == "gadgets tech"
    assert config.sources == 2
    assert config.segment_duration == 25
    assert config.tts_voice == "fr-FR-TestVoice"
    assert config.tts_text == "Coucou"
    assert config.whisper_model == "base"
