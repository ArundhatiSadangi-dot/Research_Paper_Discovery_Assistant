"""Command-line chat interface."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .agent import Assistant
from .ingest import IngestError

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Research Paper Discovery Assistant")
    ap.add_argument("--manifest", type=Path, default=ROOT / "data" / "permitted.json")
    ap.add_argument("--papers", type=Path, default=ROOT / "data" / "papers")
    ap.add_argument("--state", type=Path, default=None, help="optional JSON file to persist memory")
    ap.add_argument("--trace", action="store_true", help="print routing/retrieval trace")
    args = ap.parse_args(argv)
    try:
        bot = Assistant(args.manifest, args.papers, args.state)
    except IngestError as exc:
        print(f"Startup error: {exc}", file=sys.stderr)
        return 1
    for w in bot.warnings:
        print(f"[warn] {w}")
    print(f"Indexed {len(bot.papers)} papers / {len(bot.chunks)} chunks. Type 'help' or 'quit'.")
    while True:
        try:
            line = input("\nYou> ")
        except (EOFError, KeyboardInterrupt):
            break
        if line.strip().lower() in {"quit", "exit"}:
            break
        reply = bot.handle(line)
        print(f"\nAssistant> {reply.text}")
        if args.trace:
            print(f"[trace] intent={reply.intent} {reply.trace}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
