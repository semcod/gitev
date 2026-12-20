"""Bounded PL/EN interface for session reads and local Planfile requests."""

import argparse
import json
import re
import subprocess
import unicodedata
from pathlib import Path

from .runtime_launcher import main as runtime_main


_OPERATIONS = {
    "status": (("pokaż sesje", "pokaż aktualne refaktoryzacje"),
               ("show sessions", "show current refactorings")),
    "tasks": (("pokaż zadania", "pokaż zadania gitev"),
              ("show tasks", "show gitev tasks")),
    "active-tasks": (("pokaż aktualnie wykonywane zadania", "pokaż zadania w toku"),
                     ("show tasks in progress", "show active tasks")),
    "request": (("zleć refaktoryzację {repository}", "zaplanuj refaktoryzację {repository}"),
                ("request refactoring {repository}", "plan refactoring {repository}")),
}
_REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*", re.ASCII)


def _repository(value):
    if not isinstance(value, str) or len(value) > 160 or not _REPOSITORY.fullmatch(value):
        raise ValueError("expected one owner/repository identifier")
    return value


def _fold(text):
    plain = unicodedata.normalize("NFD", text.casefold().replace("ł", "l"))
    return "".join(ch for ch in plain if not unicodedata.combining(ch))


def _argv(action):
    return ["gitev", "tasks", "--status", "in_progress"] if action == "active-tasks" else ["gitev", action]


def registry():
    """Publish the same read/prepare commands used by the native matcher."""
    endpoints = []
    for action, (pl, en) in _OPERATIONS.items():
        parameters = []
        command = " ".join(_argv(action))
        if action == "request":
            command += " {repository}"
            parameters = [{"name": "repository", "location": "arg", "type": "string", "required": True}]
        endpoints.append({"id": f"gitev.{action}", "service": "gitev", "title": action,
                          "protocol": "cli", "readOnly": True, "effects": ["read"],
                          "requiresConfirmation": False, "parameters": parameters,
                          "cli": {"binary": "gitev", "commandTemplate": command},
                          "nlIntents": [{"lang": "pl", "phrases": list(pl)},
                                        {"lang": "en", "phrases": list(en)}]})
    return {"schema": "wellmanifest.api-registry/v1", "version": "1.0.0",
            "services": [{"id": "gitev", "name": "GitEv", "protocol": "cli"}], "endpoints": endpoints}


def _native(prompt):
    if (not isinstance(prompt, str) or not 0 < len(prompt) <= 512 or not prompt.isprintable()
            or any(c in prompt for c in ";&|$`<>\\\"")):
        raise ValueError("expected one bounded natural-language command")
    words = prompt.strip().removesuffix("?").split()
    if words and _fold(words[0]) in ("prosze", "please"):
        words = words[1:]
    phrase = _fold(" ".join(words))
    for action, (pl, en) in _OPERATIONS.items():
        for alias in (*pl, *en):
            if action == "request":
                if words and _fold(" ".join(words[:-1])) == _fold(alias.removesuffix(" {repository}")):
                    return action, [*_argv(action), _repository(words[-1])]
            elif phrase == _fold(alias):
                return action, _argv(action)
    raise ValueError("unknown GitEv intent")


def _apifit():
    try:
        from apifit.ask import ask
    except ModuleNotFoundError as exc:
        if exc.name not in ("apifit", "apifit.ask"):
            raise
        return None
    return ask


def preview(prompt, *, config=None, project=None):
    action, argv = _native(prompt)
    ask = _apifit()
    if ask is not None:
        result = ask(prompt, registry())
        if (not isinstance(result, dict) or result.get("schema") != "apifit/ask/v1"
                or result.get("executed") is not False or result.get("operation") != f"gitev.{action}"
                or result.get("argv") != argv):
            raise ValueError("conflicting ApiFit command")
    if action == "status" and config is not None:
        argv.extend(["--config", str(config)])
    if action in ("tasks", "active-tasks", "request") and project is not None:
        argv.extend(["--project", str(project)])
    return {"schema": "gitev.ask/v1", "source": "apifit" if ask is not None else "native",
            "operation": f"gitev.{action}", "argv": argv, "executed": False}


def _project(project):
    if project is None:
        raise ValueError("--project must identify an existing Planfile project")
    root = Path(project).resolve(strict=True)
    top = subprocess.check_output(["git", "-C", str(root), "rev-parse", "--show-toplevel"],
                                  text=True, stderr=subprocess.DEVNULL).strip()
    if Path(top).resolve() != root:
        raise ValueError("project must be the repository root")
    try:
        from planfile.cli.groups.dsl.ask_read import queue_path
        from planfile.project_paths import resolve_primary_project_root
    except ModuleNotFoundError as exc:
        if not (exc.name == "planfile" or str(exc.name).startswith("planfile.")):
            raise
        raise ValueError("Planfile is required for queue operations") from exc
    if resolve_primary_project_root(root) != root:
        raise ValueError("project must be the primary checkout")
    queue_path(str(root))
    return root


def _store(project, repository):
    root = _project(project)
    from planfile import Planfile
    from planfile.project_paths import project_repository
    subprocess.check_output(["git", "-C", str(root), "remote", "get-url", "origin"],
                            text=True, stderr=subprocess.DEVNULL)
    actual = project_repository(root)
    if not actual or actual.casefold() != repository.casefold():
        raise ValueError("repository does not match the project origin")
    # Submitting a request may write the existing queue, never a new store.
    return Planfile(str(root))


def tasks(project, status="all"):
    root = _project(project)
    from planfile.cli.groups.dsl.ask_read import read
    if status not in ("all", "in_progress"):
        raise ValueError("unsupported ticket status")
    result = read({"operation": f"planfile.ticket.{status}", "argv": ["planfile", "ticket", "list", "--status", status],
                   "cwd": str(root), "executed": False})
    return {"schema": "gitev.tasks/v1", "tickets": result["tickets"]}


def request(repository, *, project=None, submit=False):
    repository = _repository(repository)
    name = f"Analyze Git hotspots and propose component extraction for {repository}"
    result = {"schema": "gitev.task-request/v1", "repository": repository, "name": name,
              "objective": "hotspot-refactor-plan", "executed": False}
    if submit:
        store = _store(project, repository)
        from planfile.models import TicketSource
        ticket, created = store.create_ticket_deduplicated(
            name, description="Analyze Git change frequency and co-change evidence; identify bounded extraction candidates and required behavior tests. Submit changes only through the owning controller.",
            source=TicketSource(tool="gitev", context={"repository": repository}),
            dedupe_key=f"gitev:hotspot-refactor-plan:{repository.casefold()}",
            labels=["gitev", "hotspot-refactor"], integration=[])
        result.update(ticket_id=ticket.id, created=created, queued=True, executed=True)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    ask = sub.add_parser("ask", help="preview a PL/EN command, or explicitly run it")
    ask.add_argument("prompt")
    ask.add_argument("--config")
    ask.add_argument("--project")
    mode = ask.add_mutually_exclusive_group()
    mode.add_argument("--run", action="store_true", help="run a read or inert task proposal")
    mode.add_argument("--submit", action="store_true", help="submit a task to the bound local Planfile store")
    query = sub.add_parser("tasks")
    query.add_argument("--project", required=True)
    query.add_argument("--status", choices=["all", "in_progress"], default="all")
    propose = sub.add_parser("request")
    propose.add_argument("repository")
    propose.add_argument("--project")
    propose.add_argument("--submit", action="store_true")
    sub.add_parser("api-registry")
    args = parser.parse_args(argv)
    try:
        if args.command == "api-registry":
            result = registry()
        elif args.command == "tasks":
            result = tasks(args.project, args.status)
        elif args.command == "request":
            result = request(args.repository, project=args.project, submit=args.submit)
        else:
            result = preview(args.prompt, config=args.config, project=args.project)
            action = result["operation"].removeprefix("gitev.")
            if args.submit and action != "request":
                raise ValueError("only task requests can be submitted")
            if args.run or args.submit:
                if action == "status":
                    if args.config is None:
                        raise ValueError("--config is required for session status")
                    return runtime_main(["status", "--config", args.config])
                if action in ("tasks", "active-tasks"):
                    result = tasks(args.project, "in_progress" if action == "active-tasks" else "all")
                else:
                    result = request(result["argv"][2], project=args.project, submit=args.submit)
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "blocked", "error": str(exc)}))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0
