"""Offline command line interface."""
import argparse
import json
from pathlib import Path
import sys
from .evaluate import benchmark, check
from .external_evaluation import EvaluationBatch, MAX_RESPONSE_BYTES, ProtocolError
from .mutations import MUTANTS, candidate
from .reporting import render_source_details
from .rules import validate
from .source_calibration import CalibrationError, source_benchmark
from . import xrechnung
from .kosit import ValidationError


def _xrechnung_command(args: argparse.Namespace) -> int:
    try:
        if args.command == "xrechnung-setup":
            xrechnung.install(args.toolchain, args.with_fixtures)
            print(f"Verified KoSIT releases in {args.toolchain}")
            return 0
        if args.command == "xrechnung-demo":
            status = xrechnung.demo(args.toolchain, args.out)
        else:
            status = xrechnung.compare(args.before, args.after, args.toolchain, args.out, args.timeout)
    except (OSError, ValidationError) as exc:
        print(f"XRechnung evaluation failed: {exc}", file=sys.stderr)
        return 2
    print(f"XRechnung reports in {args.out}")
    return status


def _holdout_command(args: argparse.Namespace) -> int:
    try:
        batch = EvaluationBatch.from_holdout(args.holdout.read_bytes(), args.sha256)
        if args.command == "holdout-request":
            print(batch.request().decode("utf-8"))
            return 0
        with args.response.open("rb") as response:
            report = batch.score(response.read(MAX_RESPONSE_BYTES + 1))
    except (OSError, ProtocolError) as exc:
        print(f"Holdout evaluation failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return int(bool(report["failures"]))


def main(argv=None):
    p = argparse.ArgumentParser(prog="localeguard")
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("benchmark", help="compare smoke and full fixture suites on seeded faults")
    b.add_argument("--out", type=Path)
    source = sub.add_parser("source-benchmark", help="compare fixture suites on bundled source mutations")
    source.add_argument("--out", type=Path)
    source.add_argument("--details", action="store_true", help="show locale impact and case outcomes")
    c = sub.add_parser("check", help="verify the reference or a curated candidate")
    c.add_argument("--candidate", choices=("correct", *MUTANTS), default="correct")
    request = sub.add_parser("holdout-request", help="export invoice inputs for an external worker")
    score = sub.add_parser("score-holdout", help="score a recorded worker response locally")
    score.add_argument("--response", type=Path, required=True)
    for parser in (request, score):
        parser.add_argument("--holdout", type=Path, required=True)
        parser.add_argument("--sha256", required=True, help="frozen SHA-256 of the holdout artifact")
    setup = sub.add_parser("xrechnung-setup", help="download and verify the pinned KoSIT releases")
    setup.add_argument("--with-fixtures", action="store_true", help="also install the public demo test suite")
    demo = sub.add_parser("xrechnung-demo", help="run the public KoSIT before/after example")
    xr = sub.add_parser("xrechnung-compare", help="compare two batches of XRechnung invoices")
    xr.add_argument("--before", type=Path, required=True, help="original XML directory")
    xr.add_argument("--after", type=Path, required=True, help="candidate XML directory")
    xr.add_argument("--timeout", type=int, default=120, help="timeout in seconds per batch")
    for parser in (setup, demo, xr):
        parser.add_argument("--toolchain", type=Path, required=True, help="directory with the pinned KoSIT files")
    for parser in (demo, xr):
        parser.add_argument("--out", type=Path, required=True, help="new directory for raw and normalized reports")
    args = p.parse_args(argv)
    if args.command in {"xrechnung-setup", "xrechnung-demo", "xrechnung-compare"}:
        return _xrechnung_command(args)
    if args.command in {"holdout-request", "score-holdout"}:
        return _holdout_command(args)
    if args.command in {"benchmark", "source-benchmark"}:
        source_mode = args.command == "source-benchmark"
        try:
            report = source_benchmark() if source_mode else benchmark()
        except (CalibrationError, OSError) as exc:
            print(f"Source calibration failed: {exc}", file=sys.stderr)
            return 1
        for mode, s in report["summary"].items():
            print(f"{mode:5} {s['detected']}/{s['total_faults']} seeded faults detected ({s['mutation_score']:.1%})")
        if source_mode:
            print("Curated source mutation calibration; no AI agents executed.")
            if args.details:
                print()
                print(render_source_details(report))
        else:
            print("Synthetic fault injection only; no AI agents executed.")
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
        if source_mode:
            full = report["summary"]["full"]
            return int(not full["correct_candidate_passes"] or full["detected"] != full["total_faults"])
        return 0
    report = check(validate if args.candidate == "correct" else lambda i: candidate(args.candidate, i))
    print(json.dumps(report, indent=2))
    return int(bool(report["failures"]))

if __name__ == "__main__":
    raise SystemExit(main())
