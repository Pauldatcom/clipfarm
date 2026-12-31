# ClipFarm — règles projet

Chaîne scrape → transform → post de clips gadgets FR (TikTok + YT Shorts mirror). Le contexte, les décisions et les limites (repost pur écarté, post manuel en MVP) vivent dans `projects/clipfarm/context.md` du GodProject — le lire avant de travailler ici.

## Stack et commandes

Python + uv. Tout passe par `uv run` — jamais de pip global ni de venv activé à la main.

```bash
uv sync                  # installer
uv run clipfarm --help   # CLI
```

Gates (obligatoires avant tout commit) :

```bash
uv run ruff check .
uv run pyright
uv run pytest
```

## Conventions

- Imports en tête de module, jamais dans une fonction (ruff PLC0415).
- Chaque média traité (source, intermédiaire, clip fini) sort de la pipeline avec un manifest JSON (source URL, licence, hash) — la traçabilité licence est une exigence du projet, pas un bonus.
- Aucune clé API en dur ; la config passe par un fichier TOML ignoré de git + un exemple `config.example.toml` versionné.
- Les binaires téléchargés (modèles whisper, cache yt-dlp, venv) ne sont jamais committés.
- Conventional commits ; `main` protégé, PR-only.
