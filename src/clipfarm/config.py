"""Configuration TOML (config.toml, ignoré de git ; exemple : config.example.toml)."""

import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    keywords: str
    sources: int
    segment_duration: int
    tts_voice: str
    tts_text: str
    whisper_model: str


def load_config(path: Path) -> Config:
    with path.open("rb") as f:
        data = tomllib.load(f)
    return Config(
        keywords=data["niche"]["keywords"],
        sources=data["niche"]["sources"],
        segment_duration=data["segment"]["duration_seconds"],
        tts_voice=data["tts"]["voice"],
        tts_text=data["tts"]["text"],
        whisper_model=data["whisper"]["model"],
    )
