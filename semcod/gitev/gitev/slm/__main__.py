"""Plan small refactoring requests, ask a local model, or assemble an isolated test preview."""
import argparse
import json
from pathlib import Path

from ..container_effects import compare
from . import plan, preview, run, stage
from .extract import extract
from .planfile import observed_run
from .run import DEFAULT_MODEL, DEFAULT_URL
from .stage import stage_extraction


def _run_exit_code(result):
    """Return 0 only when all scheduled SLM run jobs were written cleanly."""
    jobs = result.get("jobs") if isinstance(result, dict) else None
    if not isinstance(jobs, list) or not jobs:
        return 1
    return 0 if all(isinstance(job, dict) and job.get("status") == "written" for job in jobs) else 1


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    create = sub.add_parser("plan")
    assemble = sub.add_parser("preview")
    ask = sub.add_parser("run", help="ask a local Ollama model for every job without a reply")
    ask.add_argument("--root", type=Path, default=Path.cwd())
    ask.add_argument("--bundle", type=Path, required=True)
    ask.add_argument("--pin", required=True, help="pin returned by the trusted plan command")
    ask.add_argument("--replies", type=Path, required=True, help="directory for <job-id>.txt; existing replies are kept")
    ask.add_argument("--model", default=DEFAULT_MODEL)
    ask.add_argument("--escalate", action="append", default=[], metavar="MODEL",
                     help="stronger model for jobs whose reply fails the preview checks; repeatable")
    ask.add_argument("--url", default=DEFAULT_URL, help="Ollama base URL")
    ask.add_argument("--num-predict", type=int, default=1024)
    ask.add_argument("--timeout", type=int, default=300)
    ask.add_argument("--only", help="ask for a single slice URN")
    ask.add_argument("--planfile-binding", type=Path, help="worker-provided binding for one Planfile slice")
    ask.add_argument("--planfile-events", type=Path, help="new private JSONL file for Planfile evidence")
    overlay = sub.add_parser("stage", help="copy tracked files and overlay a verified preview")
    overlay.add_argument("--root", type=Path, default=Path.cwd())
    overlay.add_argument("--bundle", type=Path)
    overlay.add_argument("--pin")
    overlay.add_argument("--preview", type=Path, help="output directory of preview")
    overlay.add_argument("--extraction", type=Path, help="output directory of extract, instead of a preview")
    overlay.add_argument("--out", type=Path, required=True, help="new private directory")
    split = sub.add_parser("extract", help="move complete statement ranges into new private helpers, no model")
    split.add_argument("--root", type=Path, default=Path.cwd())
    split.add_argument("--target", nargs=2, metavar=("FILE#Lx-Ly", "_HELPER"), action="append", required=True)
    split.add_argument("--out", type=Path, required=True, help="new private directory")
    split.add_argument("--width", type=int, default=99, help="wrap longer signatures and calls")
    check = sub.add_parser("compare", help="compare one function before and after refactoring")
    check.add_argument("--baseline", type=Path, required=True, help="baseline Python import root")
    check.add_argument("--candidate", type=Path, required=True, help="candidate Python import root")
    check.add_argument("--function", required=True, help="module:function present in both roots")
    check.add_argument("--cases", type=Path, required=True, help="independent JSON cases with id, args and optional kwargs")
    check.add_argument("--image", required=True, help="locally available Python image pinned by digest")
    check.add_argument("--timeout", type=float, default=30, help="seconds per case and variant")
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
    create.add_argument("--extract", action="store_true",
                        help="whole-function slices may add new private helpers before the function")
    create.add_argument("--optional", action="append", default=[], metavar="PACKAGE",
                        help="optional dependency; checks get an extra run with it blocked")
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
                          examples=args.examples, retry=args.retry, references=args.reference,
                          extract=args.extract,
                          optional=args.optional)
        elif args.action == "stage":
            if args.extraction and not (args.bundle or args.pin or args.preview):
                result = stage_extraction(args.root, args.extraction, args.out)
            elif args.bundle and args.pin and args.preview and not args.extraction:
                result = stage(args.root, args.bundle, args.pin, args.preview, args.out)
            else:
                raise ValueError("give --bundle, --pin and --preview, or only --extraction")
        elif args.action == "extract":
            result = extract(args.root, args.out, args.target, width=args.width)
        elif args.action == "compare":
            module, _, name = args.function.partition(":")
            if not name.isidentifier() or not all(part.isidentifier() for part in module.split(".")):
                raise ValueError("function must be a module:function reference")
            try:
                result = compare(args.function, args.function, json.loads(args.cases.read_bytes()),
                                 left_root=args.baseline, right_root=args.candidate, image=args.image,
                                 timeout=args.timeout, require_local_source=True)
            except RuntimeError as exc:
                cli.error(str(exc))
            result["function"] = args.function
        elif args.action == "run":
            options = dict(model=args.model, url=args.url, num_predict=args.num_predict,
                           timeout=args.timeout, only=args.only, escalate=args.escalate)
            if args.planfile_binding and args.planfile_events:
                result = observed_run(args.root, args.bundle, args.pin, args.replies,
                                      binding_path=args.planfile_binding, events_path=args.planfile_events, **options)
            elif args.planfile_binding or args.planfile_events:
                raise ValueError("give both --planfile-binding and --planfile-events")
            else:
                result = run(args.root, args.bundle, args.pin, args.replies, **options)
        else:
            result = preview(args.root, args.bundle, args.pin, args.replies, args.out, only=args.only)
    except (OSError, ValueError, SyntaxError) as exc:
        cli.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))
    if args.action == "compare":
        return 0 if result["observed_match"] else 1
    if args.action == "run":
        return _run_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
