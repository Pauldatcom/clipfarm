# ClipFarm

Chaîne scrape → transform → post : des clips gadgets/tech & cuisine en français, transformés (recut 9:16, sous-titres, voix TTS) pour TikTok + mirror YouTube Shorts.

Contexte et décisions : [`projects/clipfarm/context.md`](../../projects/clipfarm/context.md) dans le GodProject. Epic : Pauldatcom/GodProject#32.

## Install

```bash
uv sync
```

## Usage (MVP)

```bash
uv run clipfarm scrape   # récupère des sources YouTube Creative Commons de la niche
uv run clipfarm process  # recut 9:16 + sous-titres + TTS FR → outbox/
```

Les clips finis sortent dans `outbox/` — le posting réel est manuel en MVP (voir context.md).

## Gates

```bash
uv run ruff check .
uv run pyright
uv run pytest
```
