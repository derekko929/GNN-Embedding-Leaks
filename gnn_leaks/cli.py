"""Command line entry for the ported attack pipeline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from gnn_leaks.pipeline import run_config


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Inference attacks against GNN graph embeddings")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="Train targets and run attacks, defenses, and plots")
    run.add_argument("--config", required=True, type=Path)
    run.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.command == "run":
        config = json.loads(args.config.read_text(encoding="utf-8"))
        run_config(config, args.output)


if __name__ == "__main__":
    main()
