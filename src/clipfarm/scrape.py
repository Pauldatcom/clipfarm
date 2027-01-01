"""Scrape de sources YouTube Creative Commons via yt-dlp.

Source de contenu : recherche publique YouTube (``ytsearch``), filtrée sur le
champ licence pour ne garder que les vidéos publiées sous Creative Commons
(``Creative Commons Attribution license (reuse allowed)``). La licence CC-BY
autorise la réutilisation avec attribution : le manifest écrit pour chaque
téléchargement conserve l'URL source, la licence et l'id pour l'attribution.

Conditions d'utilisation YouTube : https://www.youtube.com/t/terms — on passe
par le site public et l'accès utilisateur standard, sans contournement de
protection technique. Requête publique ``ytsearch`` ; une extraction complète
par vidéo expose le champ licence (relevé : les métadonnées plates de la
recherche renvoient NA). Avertissement yt-dlp : sans runtime JS (deno),
certains formats peuvent manquer — ``brew install deno`` si besoin.
"""

import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from clipfarm.config import Config
from clipfarm.manifest import read_json, sha256, write_json
from clipfarm.paths import DOWNLOADS_DIR

# yt-dlp : "Creative Commons Attribution license (reuse allowed)"
LICENSE_FILTER = "license*=Creative Commons"
ARCHIVE_FILE = DOWNLOADS_DIR / "archive.txt"


def scrape(config: Config) -> list[dict]:
    """Télécharge les sources de la niche et écrit un manifest par source."""
    DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-m", "yt_dlp",
        # Le taux de CC dans la niche est faible (relevé 01/2027 : 0/15 sur les
        # requêtes gadgets mainstream, 2/15 sur "open source hardware") : on
        # demande 20x plus de résultats que voulu, le filtre licence écarte le reste.
        f"ytsearch{config.sources * 20}:{config.keywords}",
        "--match-filters", LICENSE_FILTER,
        "--write-info-json",
        "--no-write-playlist-metafiles",
        "--download-archive", str(ARCHIVE_FILE),
        "-P", str(DOWNLOADS_DIR),
        "--max-filesize", "500M",  # observé 01/2027 : des sources CC font 1-2 GiB ; on n'en garde que < 500M
        "--no-playlist",
    ]
    process = subprocess.run(cmd, check=False)
    if process.returncode != 0:
        # Erreurs par-item (réseau flaky, vidéo indisponible) : yt-dlp a déjà
        # téléchargé et écrit ce qu'il a pu, on construit les manifests.
        print(f"scrape: yt-dlp a terminé avec erreurs (exit {process.returncode})")
    entries = []
    for info_path in sorted(DOWNLOADS_DIR.glob("*.info.json")):
        entry = _build_entry(info_path)
        if entry is not None:
            entries.append(entry)
    return entries


def _manifest_path(info_path: Path) -> Path:
    return info_path.with_name(info_path.name.replace(".info.json", ".manifest.json"))


def _build_entry(info_path: Path) -> dict | None:
    """Manifest d'un téléchargement (dict), ou None si média absent."""
    manifest = _manifest_path(info_path)
    if manifest.exists():
        return read_json(manifest)
    info = read_json(info_path)
    media = _media_file(info_path)
    if media is None:
        return None
    entry = {
        "id": info["id"],
        "title": info["title"],
        "url": info["webpage_url"],
        "license": info["license"],
        "file": media.name,
        "sha256": sha256(media),
        "downloaded_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    write_json(manifest, entry)
    print(f"scrape: manifest {manifest.name}")
    return entry


def _media_file(info_path: Path) -> Path | None:
    stem = info_path.name[: -len(".info.json")]
    for media in info_path.parent.iterdir():
        if media.name.startswith(stem + ".") and media.suffix != ".json":
            return media
    return None
