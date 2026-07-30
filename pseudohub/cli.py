"""Command-line interface: `pseudohub get / table / hints ...`"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from . import get_hints, get_pseudo, get_pseudo_table
from .exceptions import InvalidParameterError, PseudoHubError


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pseudohub")
    p.add_argument("--provider", default="pseudo-dojo")
    p.add_argument("--cache-dir", default=None, help="override the default cache directory")
    p.add_argument("--no-cache", action="store_true", help="don't cache, download to a temp dir")
    p.add_argument("--force", action="store_true", help="re-download even if cached")
    sub = p.add_subparsers(dest="command", required=True)

    g = sub.add_parser("get", help="fetch a single pseudopotential file")
    g.add_argument("element", help="element symbol or atomic number, e.g. Si or 14")
    g.add_argument("--kind", choices=["nc", "paw"], default="nc")
    g.add_argument("--relativity", choices=["sr", "fr"], default="sr")
    g.add_argument("--generator", choices=["pbe", "pbesol", "lda", "pw"], default="pbe")
    g.add_argument("--accuracy", choices=["standard", "stringent"], default="standard")
    g.add_argument("--version", default=None, help="e.g. 04, 05, 11, or 04-3plus (lanthanides only)")
    g.add_argument("--format", default="upf", choices=["upf", "psp8", "xml", "psml", "djrepo"])
    g.add_argument("--no-extract", action="store_true", help="keep the raw .gz instead of decompressing")
    g.add_argument("-o", "--output", default=None, help="copy the result to this path")

    t = sub.add_parser("table", help="fetch a full table archive covering every element")
    t.add_argument("--kind", choices=["nc", "paw"], default="nc")
    t.add_argument("--relativity", choices=["sr", "fr"], default="sr")
    t.add_argument("--generator", choices=["pbe", "pbesol", "lda", "pw"], default="pbe")
    t.add_argument("--accuracy", choices=["standard", "stringent"], default="standard")
    t.add_argument("--version", default=None)
    t.add_argument("--table-format", default="upf", choices=["upf", "psp8", "xml", "psml", "djrepo"])
    t.add_argument("--no-extract", action="store_true", help="keep the raw .tgz instead of extracting")

    h = sub.add_parser("hints", help="print recommended energy cutoffs for an element")
    h.add_argument("element")
    h.add_argument("--kind", choices=["nc", "paw"], default="nc")
    h.add_argument("--relativity", choices=["sr", "fr"], default="sr")
    h.add_argument("--generator", choices=["pbe", "pbesol", "lda", "pw"], default="pbe")
    h.add_argument("--accuracy", choices=["standard", "stringent"], default="standard")
    h.add_argument("--version", default=None)
    h.add_argument("--level", choices=["low", "normal", "high"], default="normal")

    return p


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    common = dict(
        provider=args.provider,
        cache=not args.no_cache,
        cache_dir=args.cache_dir,
        force=args.force,
    )

    try:
        if args.command == "get":
            path = get_pseudo(
                args.element,
                kind=args.kind,
                relativity=args.relativity,
                generator=args.generator,
                accuracy=args.accuracy,
                version=args.version,
                format=args.format,
                extract=not args.no_extract,
                **common,
            )
            if args.output:
                shutil.copy(path, args.output)
                path = Path(args.output)
            print(path)

        elif args.command == "table":
            path = get_pseudo_table(
                kind=args.kind,
                relativity=args.relativity,
                generator=args.generator,
                accuracy=args.accuracy,
                version=args.version,
                table_format=args.table_format,
                extract=not args.no_extract,
                **common,
            )
            print(path)

        elif args.command == "hints":
            info = get_hints(
                args.element,
                kind=args.kind,
                relativity=args.relativity,
                generator=args.generator,
                accuracy=args.accuracy,
                version=args.version,
                level=args.level,
                **common,
            )
            print(
                f"{info['element']}: ecut={info['ecut']} Ha "
                f"(n_valence={info['n_valence']}, level={args.level})"
            )

    except InvalidParameterError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    except PseudoHubError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
