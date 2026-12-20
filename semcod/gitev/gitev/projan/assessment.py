"""Measure the generated file as an overlay without advancing live state."""
from __future__ import annotations

from ..fingerprints import digest_bytes
from ..slm.plan import read
from .refresh_state import _candidates, _delta, analyze


def _changes(before, after):
    return {k: after.get(k, 0) - before.get(k, 0) for k in sorted(before.keys() | after.keys())
            if before.get(k, 0) != after.get(k, 0)}


def _summarize(before, after, item, helper):
    old, new = before["metrics"], after["metrics"]
    for field in ("files", "modules"):
        if old[field] != new[field]:
            raise ValueError("preview changed analysis scope")
    for tool in ("prefact", "redup"):
        if old[tool]["files"] != new[tool]["files"]:
            raise ValueError("preview changed analysis coverage")
    delta = _delta(before["candidates"], after["candidates"])
    added = [row for row in after["candidates"] if row["id"] in delta["added"]]
    signals = _changes(old["suggestions"], new["suggestions"])
    rules = _changes(old["prefact"]["rules"], new["prefact"]["rules"])
    groups = len(new["redup"]["groups"]) - len(old["redup"]["groups"])
    concerns = []
    if item["id"] not in delta["retired"]:
        concerns.append("target_still_flagged")
    if added:
        concerns.append("new_flagged_function")
    if any(n > 0 for n in signals.values()):
        concerns.append("more_code2llm_findings")
    if any(n > 0 for n in rules.values()):
        concerns.append("more_prefact_findings")
    if groups > 0:
        concerns.append("more_duplicate_groups")
    focus = [f for f in after["details"] if f["symbol"] in (item["symbol"], helper)]
    if sorted(f["symbol"] for f in focus) != sorted((item["symbol"], helper)):
        raise ValueError("could not measure both functions")
    return {
        "verdict": "review_concerns" if concerns else "fewer_signals",
        "concerns": concerns, "target_before_cc": item["cc"], "functions_after": focus,
        "candidates_before": len(before["candidates"]), "candidates_after": len(after["candidates"]),
        "added": [{"file": a["file"], "symbol": a["symbol"]} for a in added],
        "delta": delta, "suggestions_delta": signals, "prefact_rules_delta": rules,
        "duplicate_groups_delta": groups, "behavior_verified": False,
        "preview_snapshot": after["snapshot"],
    }


def assess(root, state, python, ruff, current, item, helper, directory):
    name = item["file"]
    data = read(directory, name)
    observation = analyze(root, state=state, python=python, ruff=ruff, cached="",
                          preview=(name, current["snapshot"], data))
    if observation["providers"] != current["providers"]:
        raise ValueError("tool environment changed during preview")
    observation["candidates"] = _candidates(root, observation, (name, directory))
    return {**_summarize(current, observation, item, helper), "file_sha256": digest_bytes(data)}
