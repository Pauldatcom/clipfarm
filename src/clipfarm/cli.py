"""CLI argparse — sous-commandes scrape et process."""

import argparse
from pathlib import Path

from clipfarm.config import Config, load_config
from clipfarm.process import process
from clipfarm.scrape import scrape


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="clipfarm",
        description="Chaîne scrape → transform → post de clips gadgets FR.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    scrape_p = sub.add_parser("scrape", help="télécharge des sources YouTube CC")
    _add_config_arg(scrape_p)

    process_p = sub.add_parser("process", help="recut 9:16 + sous-titres + TTS → outbox/")
    _add_config_arg(process_p)
    process_p.add_argument(
        "--human-seconds", type=float, default=0.0,
        help="temps humain passé sur ce lot de clips (journal, écrit dans les manifests)",
    )

    args = parser.parse_args(argv)
    config = _load_or_fail(Path(args.config), parser)
    if args.command == "scrape":
        sources = scrape(config)
        print(f"scrape: {len(sources)} sources prêtes dans downloads/")
    else:
        count = process(config, args.human_seconds)
        print(f"process: {count} clips dans outbox/")


def _add_config_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", default="config.toml", metavar="FICHIER")


def _load_or_fail(path: Path, parser: argparse.ArgumentParser) -> Config:
    if not path.exists():
        parser.error(f"config introuvable : {path} (copier config.example.toml)")
    return load_config(path)
