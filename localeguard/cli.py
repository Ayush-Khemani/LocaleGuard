"""Offline command line interface."""
import argparse
import json
from pathlib import Path
from .evaluate import benchmark, check
from .mutations import MUTANTS, candidate
from .rules import validate


def main(argv=None):
    p = argparse.ArgumentParser(prog="localeguard")
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("benchmark", help="compare smoke and full fixture suites on seeded faults")
    b.add_argument("--out", type=Path)
    c = sub.add_parser("check", help="verify the reference or a curated candidate")
    c.add_argument("--candidate", choices=("correct", *MUTANTS), default="correct")
    args = p.parse_args(argv)
    if args.command == "benchmark":
        report = benchmark()
        for mode, s in report["summary"].items():
            print(f"{mode:5} {s['detected']}/{s['total_faults']} seeded faults detected ({s['mutation_score']:.1%})")
        print("Synthetic fault injection only; no AI agents executed.")
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
        return 0
    report = check(validate if args.candidate == "correct" else lambda i: candidate(args.candidate, i))
    print(json.dumps(report, indent=2))
    return int(bool(report["failures"]))

if __name__ == "__main__":
    raise SystemExit(main())
