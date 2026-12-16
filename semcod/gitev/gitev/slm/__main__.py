"""Plan small refactoring requests or assemble an isolated test preview."""
import argparse
import json
from pathlib import Path

from . import plan, preview


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    create = sub.add_parser("plan")
    assemble = sub.add_parser("preview")
    for command in (create, assemble):
        command.add_argument("--root", type=Path, default=Path.cwd())
        command.add_argument("--out", type=Path, required=True, help="new private directory")
    create.add_argument("--target", nargs=2, metavar=("FILE[#Lx-Ly]", "GOAL"),
                        action="append", required=True)
    create.add_argument("--test", action="append", default=[], help="relative test file")
    create.add_argument("--reference", action="append", default=[],
                        help="additional Python file for bounded AST hints, never staged")
    create.add_argument("--support", action="append", default=[], help="extra Python fixture or import")
    create.add_argument("--coverage", type=Path, help="coverage.py contexts or testless JSON")
    create.add_argument("--examples", action="store_true", help="include literal cases from trusted tests")
    create.add_argument("--retry", nargs=2, metavar=("URN", "scope|syntax|test"))
    create.add_argument("--bytes", type=int, default=4096)
    create.add_argument("--lines", type=int, default=60)
    assemble.add_argument("--bundle", type=Path, required=True)
    assemble.add_argument("--pin", required=True, help="pin returned by the trusted plan command")
    assemble.add_argument("--replies", type=Path, required=True, help="directory with <job-id>.txt")
    assemble.add_argument("--only", help="preview a single slice URN")
    args = cli.parse_args(argv)
    try:
        if args.action == "plan":
            coverage = json.loads(args.coverage.read_bytes()) if args.coverage else None
            result = plan(args.root, args.out, args.target, tests=args.test, support=args.support,
                          coverage=coverage, byte_limit=args.bytes, line_limit=args.lines,
                          examples=args.examples, retry=args.retry, references=args.reference)
        else:
            result = preview(args.root, args.bundle, args.pin, args.replies, args.out, only=args.only)
    except (OSError, ValueError, SyntaxError) as exc:
        cli.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
