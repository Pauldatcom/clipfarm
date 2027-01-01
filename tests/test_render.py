"""Test d'intégration du rendu ffmpeg réel (skip si ffmpeg absent).

Ne télécharge jamais de modèle ni de réseau : TTS et whisper sont remplacés
par un hook audio et un sous-titre de synthèse (PNG).
"""

import shutil
import subprocess
from pathlib import Path

import pytest

from clipfarm.process import _render_subtitles, cut_segment, mux, probe_duration

ffmpeg_missing = shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(ffmpeg_missing, reason="ffmpeg/ffprobe absent"),
]


def _synth_source(tmp_path: Path) -> Path:
    src = tmp_path / "src.mp4"
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "color=c=red:s=320x180:d=2",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
        "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac",
        "-shortest", str(src),
    ], check=True)
    return src


def _probe_size(path: Path) -> tuple[int, int]:
    out = subprocess.run([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path),
    ], check=True, capture_output=True, text=True)
    width, height = out.stdout.strip().split(",")
    return int(width), int(height)


def test_cut_and_mux(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    src = _synth_source(tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    video, audio, hook = work / "seg.mp4", work / "seg.wav", work / "hook.wav"

    cut_segment(src, video, audio, start=0.0, duration=1)
    assert video.exists() and audio.exists()
    assert probe_duration(video) == pytest.approx(1.0, abs=0.3)
    assert _probe_size(video) == (1080, 1920)

    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "sine=frequency=880:duration=0.5", str(hook),
    ], check=True)

    subtitles = _render_subtitles([(0.0, 0.5, "Sous-titre test")], offset=0.0, tmpdir=work)
    dest = tmp_path / "outbox" / "clip.mp4"
    dest.parent.mkdir()
    mux(video, hook, audio, subtitles, dest, pad=0.5)

    assert dest.exists()
    # hook (0,5 s) + segment (1 s), vidéo étendue du hook (pad)
    assert probe_duration(dest) == pytest.approx(1.5, abs=0.3)
