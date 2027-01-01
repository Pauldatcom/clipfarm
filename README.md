# ClipFarm

Chaîne scrape → transform → post : des clips gadgets/tech & cuisine en français, transformés (recut 9:16, sous-titres, voix TTS) pour TikTok + mirror YouTube Shorts.

Contexte et décisions : [`projects/clipfarm/context.md`](../../projects/clipfarm/context.md) dans le GodProject. Epic : Pauldatcom/GodProject#32.

## Install

```bash
uv sync
cp config.example.toml config.toml   # puis adapter
```

Le premier `uv run clipfarm process` télécharge le modèle Whisper dans `models/` (~150 Mo pour `base`, gitignored).

## Usage (MVP)

```bash
uv run clipfarm scrape    # télécharge des sources YouTube Creative Commons de la niche
uv run clipfarm process --human-seconds 120   # recut 9:16 + sous-titres + TTS FR → outbox/
```

Chaque clip sort avec son manifest `outbox/<clip>.json` : URL source, licence, timestamps du segment, hash, params de transformation — la traçabilité licence est une exigence du projet.

Les clips finis sortent dans `outbox/` — le posting réel est manuel en MVP (voir context.md). Le temps humain passé par lot de clips se journalise via `--human-seconds`, écrit dans chaque manifest (`human_seconds`).

## Source de scrape — licence et ToS

Le scrape ne télécharge que des vidéos YouTube publiées sous **licence Creative Commons** (`Creative Commons Attribution license (reuse allowed)`), via la recherche publique `ytsearch` de yt-dlp (`--match-filters` sur le champ licence, disponible à l'extraction complète — les métadonnées plates de recherche renvoient NA). Le taux de CC dans la niche est faible (relevé : 0/15 sur les requêtes gadgets mainstream, 2/15 sur `open source hardware`) : la recherche creuse 20× `sources` et le filtre écarte le reste. La licence CC-BY autorise la réutilisation et la transformation avec attribution : l'URL source, la licence et l'id sont conservés dans les manifests (source et clip). Conditions d'utilisation YouTube respectées (accès public standard, sans contournement de protection technique) : https://www.youtube.com/t/terms

## Services externes

- **edge-tts** (hook vocal FR) appelle le service TTS public de Microsoft — gratuit, sans clé ; assumé et documenté ici.
- **faster-whisper** tourne 100 % local (modèle dans `models/`).
- **yt-dlp** interroge YouTube comme un navigateur classique.

## Sous-titres et ffmpeg 9

ffmpeg 9 a retiré les filtres libass (`subtitles`/`ass`) : le burn-in est fait en rendant chaque sous-titre en PNG (Pillow) puis en le superposant avec le filtre `overlay` (`enable='between(t,…)'`). Nul besoin d'une build ffmpeg spécifique.

## Gates

```bash
uv run ruff check .
uv run pyright
uv run pytest
```
