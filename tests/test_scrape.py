import hashlib
import json

from clipfarm.scrape import _build_entry

LICENSE = "Creative Commons Attribution license (reuse allowed)"


def test_build_entry_writes_manifest(tmp_path):
    media = tmp_path / "abc123.mp4"
    media.write_bytes(b"video-bytes")
    info = tmp_path / "abc123.info.json"
    info.write_text(json.dumps({
        "id": "abc123",
        "title": "Un gadget incroyable",
        "webpage_url": "https://www.youtube.com/watch?v=abc123",
        "license": LICENSE,
    }))

    entry = _build_entry(info)
    assert entry is not None

    assert entry["id"] == "abc123"
    assert entry["url"] == "https://www.youtube.com/watch?v=abc123"
    assert entry["license"] == LICENSE
    assert entry["file"] == "abc123.mp4"
    assert entry["sha256"] == hashlib.sha256(b"video-bytes").hexdigest()
    assert "downloaded_at" in entry

    manifest = tmp_path / "abc123.manifest.json"
    assert manifest.exists()


def test_build_entry_idempotent(tmp_path):
    media = tmp_path / "abc123.mp4"
    media.write_bytes(b"video-bytes")
    info = tmp_path / "abc123.info.json"
    info.write_text(json.dumps({
        "id": "abc123",
        "title": "Un gadget incroyable",
        "webpage_url": "https://www.youtube.com/watch?v=abc123",
        "license": LICENSE,
    }))

    first = _build_entry(info)
    assert first is not None
    second = _build_entry(info)

    assert first == second


def test_build_entry_no_media(tmp_path):
    info = tmp_path / "abc123.info.json"
    info.write_text(json.dumps({"id": "abc123", "title": "t",
                                "webpage_url": "u", "license": "x"}))
    assert _build_entry(info) is None
