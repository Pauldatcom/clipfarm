import json

from clipfarm.manifest import write_json
from clipfarm.process import pick_start, process


def test_pick_start_avoids_intro():
    assert pick_start(100, 30) == 10.0


def test_pick_start_short_video():
    assert pick_start(20, 30) == 0.0


def test_pick_start_fit_end():
    # 10 % de la durée reste dans les bornes
    assert pick_start(40, 30) == 4.0


def test_process_skips_existing_clip(tmp_path, monkeypatch):
    """Un clip déjà produit (mp4 + manifest) n'est pas refait."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "downloads").mkdir()
    (tmp_path / "outbox").mkdir()
    write_json(tmp_path / "downloads" / "abc123.manifest.json",
               {"id": "abc123", "file": "abc123.mp4"})
    clip_manifest = tmp_path / "outbox" / "abc123.json"
    original = {"clip": "abc123.mp4", "human_seconds": 42.0}
    clip_manifest.write_text(json.dumps(original))
    (tmp_path / "outbox" / "abc123.mp4").write_bytes(b"clip")

    count = process(config=object(), human_seconds=1.0)  # type: ignore[arg-type]

    assert count == 0
    assert json.loads(clip_manifest.read_text()) == original
