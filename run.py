"""Run from the repository root with Python 3.11+."""

import argparse
from pathlib import Path

from report.build_report import render
from src.analysis import previous
from src.extract import ROOT, download, fixture, verify
from src.load_local import connect, export, load


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", choices=["demo", "texas", "all"], default="demo", nargs="?")
    parser.add_argument("--home", type=Path, default=ROOT / "data")
    parser.add_argument("--cached", metavar="YYYY-MM", help="Verified local raw files only")
    args = parser.parse_args()
    home = args.home.resolve() / args.scope
    if args.scope == "demo":
        if args.cached:
            parser.error("The demo uses both fixture months automatically")
        batches = [fixture(m) for m in ("2026-10", "2026-11")]
    else:
        if args.cached:
            previous(args.cached)
            folder = home / "raw" / "eo_bmf" / ("dt=" + args.cached)
        else:
            folder = download(home, args.scope)
        meta = verify(folder, args.scope)
        if args.cached and meta["posted"][:7] != args.cached:
            parser.error("Archive month mismatch")
        batches = [(folder, meta)]
    with connect(home) as db:
        for folder, meta in batches:
            month = meta["posted"][:7]
            status = "Loaded" if load(db, folder, meta) else "Already loaded"
            print(status, args.scope, month)
            print(
                "Raw, retained, rejected",
                db.execute(
                    "select rows_raw,rows_curated,rows_rejected from quality_summary where extract_month=?",
                    [month],
                ).fetchone(),
            )
            export(db, home, month)
        print("Open", render(db, home, month, args.scope))


if __name__ == "__main__":
    main()
