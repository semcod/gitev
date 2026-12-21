"""Read live Projan metrics or prepare a local GitEv proposal. No model calls."""
import argparse
import json
import sys
from pathlib import Path

from . import prepare, refresh


def _run(args):
    opts = {"python": args.projan_python, "ruff": args.ruff}
    if not args.target:
        return refresh(args.project, args.state, **opts, force=args.force, tests=args.test)
    extraction = None
    if args.extract:
        start, end, helper = args.extract
        extraction = (int(start), int(end), helper)
    return prepare(args.project, args.state, **opts, target=args.target, snapshot=args.snapshot,
                   tests=args.test, extraction=extraction)


def _events(stream):
    while chunk := stream.readline(32):
        if len(chunk) == 32 and not chunk.endswith("\n"):
            while chunk and not chunk.endswith("\n"):
                chunk = stream.readline(32)
            yield None
        else:
            yield chunk.rstrip("\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path, help="canonical absolute project root")
    parser.add_argument("--state", required=True, type=Path, help="separate private directory for this project")
    parser.add_argument("--projan-python", type=Path, default=Path(sys.executable),
                        help="absolute interpreter path from the trusted Projan installation")
    parser.add_argument("--ruff", type=Path, help="optional absolute executable for Prefact's Ruff rules")
    parser.add_argument("--force", action="store_true", help="recompute even if the snapshot is unchanged")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--stream", action="store_true", help="read one literal 'refresh' per line, stop at EOF")
    mode.add_argument("--target", help="candidate ID for one fresh, verified local plan")
    parser.add_argument("--snapshot", help="observed input digest required with --target")
    parser.add_argument("--test", action="append", help="match tests or bind a plan to relative Python test paths, repeatable")
    parser.add_argument("--extract", nargs=3, metavar=("FIRST", "LAST", "_HELPER"),
                        help="also extract this statement range into a private preview")
    args = parser.parse_args(argv)
    if args.target is not None:
        if not (args.target and args.snapshot and args.test) or args.force:
            parser.error("--target requires --snapshot and --test and always recomputes")
    elif args.snapshot is not None or args.extract:
        parser.error("proposal parameters require --target")
    status = 0
    events = _events(sys.stdin) if args.stream else ["refresh"]
    for event in events:
        try:
            if event != "refresh":
                raise ValueError("expected a refresh event")
            result = _run(args)
        except (ValueError, SyntaxError, OSError, RuntimeError) as exc:
            status = 2
            result = {"status": "blocked", "stage": "needs_input", "tool": "gitev", "error": str(exc),
                      "dispatched_count": 0, "execution_authorized": False, "publication_authorized": False}
        print(json.dumps(result, sort_keys=True, allow_nan=False), flush=True)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
