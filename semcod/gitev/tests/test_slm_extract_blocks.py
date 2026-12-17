import json
import textwrap

import pytest

from gitev.slm.extract import extract


def run(tmp_path, source, targets):
    (tmp_path / "mod.py").write_text(textwrap.dedent(source).lstrip())
    out = tmp_path / "out"
    receipt = extract(tmp_path, out, [(f"mod.py#L{a}-L{b}", name) for a, b, name in targets])
    candidate = (out / "candidate/mod.py").read_text()
    namespace = {}
    exec(compile(candidate, "mod.py", "exec"), namespace)
    return receipt, candidate, namespace


DISPATCH = '''
    def route(kind, value):
        scale = 2
        if kind == "a":
            return value + 1
        if kind == "b":
            total = value * scale
            return total
        return None
    '''


def test_early_returns_become_a_flagged_helper(tmp_path):
    receipt, candidate, ns = run(tmp_path, DISPATCH, [(3, 7, "_route_known")])
    (helper,) = receipt["helpers"]
    assert helper["inputs"] == ["kind", "value", "scale"] and helper["returns"] is True
    # `value` is a parameter, so the call-site name is made unique.
    assert "found, value_2 = _route_known(kind, value, scale)" in candidate
    assert candidate.index("def _route_known") < candidate.index("def route")
    assert [ns["route"](k, 3) for k in "abc"] == [4, 6, None]


def test_outputs_are_returned_and_unpacked(tmp_path):
    source = '''
    def total(items):
        count = 0
        acc = []
        for item in items:
            acc.append(item * 2)
            count += 1
        label = f"{count} items"
        return label, acc
    '''
    receipt, candidate, ns = run(tmp_path, source, [(2, 6, "_collect")])
    (helper,) = receipt["helpers"]
    assert helper["inputs"] == ["items"] and helper["outputs"] == ["acc", "count"]
    assert "    acc, count = _collect(items)" in candidate
    assert ns["total"]([1, 2]) == ("2 items", [2, 4])


def test_single_output_without_returns(tmp_path):
    source = '''
    def f(x):
        y = x + 1
        return y
    '''
    _, candidate, ns = run(tmp_path, source, [(2, 2, "_inc")])
    assert "    y = _inc(x)" in candidate and ns["f"](1) == 2


def test_tuple_return_and_outputs_with_returns(tmp_path):
    source = '''
    def f(x):
        y = x * 2
        if x < 0:
            return x, -1
        return y, 1
    '''
    _, candidate, ns = run(tmp_path, source, [(2, 4, "_part")])
    assert "return True, (x, -1)" in candidate and "y, = value" in candidate
    assert ns["f"](-3) == (-3, -1) and ns["f"](2) == (4, 1)


def test_method_block_takes_self_and_helpers_keep_order(tmp_path):
    source = '''
    class Tool:
        def work(self, x):
            a = self.base + x
            b = a * 2
            return a, b

        base = 1
    '''
    receipt, candidate, ns = run(tmp_path, source, [(3, 3, "_first"), (4, 4, "_second")])
    assert [h["inputs"] for h in receipt["helpers"]] == [["self", "x"], ["a"]]
    assert candidate.index("def _first") < candidate.index("def _second") < candidate.index("class Tool")
    assert ns["Tool"]().work(2) == (3, 6)


def test_block_local_names_stay_inside_the_helper(tmp_path):
    source = '''
    def f(kind):
        if kind:
            mode = "on"
            return mode
        return "off"
    '''
    receipt, _, ns = run(tmp_path, source, [(2, 4, "_on")])
    assert receipt["helpers"][0]["inputs"] == ["kind"] and ns["f"](1) == "on" and ns["f"](0) == "off"


@pytest.mark.parametrize("source, target, message", [
    ("def f(x):\n    if x:\n        y = 1\n    z = y\n    return z\n", (4, 4), "may be unbound"),
    ("def f(x):\n    if x:\n        y = 1\n    return y\n", (2, 3), "only on some paths"),
    ("def f(x):\n    yield x\n    x = 1\n", (3, 3), "generator"),
    ("def f(x):\n    v = locals()\n    return v\n", (2, 2), "enclosing frame"),
    ("def f(x):\n    global G\n    G = x\n", (3, 3), "global"),
    ("def f(x):\n    del x\n    return 1\n", (2, 2), "Delete"),
    ("def f(x):\n    y = (1,\n         2); z = 3\n    return y, z\n", (3, 3), "shares a line"),
    ("class C:\n    def m(self):\n        self.__x = 1\n        return 1\n", (3, 3), "class-private"),
    ("def f(x):\n    \"\"\"Doc.\"\"\"\n    return x\n", (2, 2), "docstring"),
    ("def _used():\n    return 1\n\ndef f(x):\n    y = x\n    return y\n", (5, 5), "already used"),
])
def test_unprovable_blocks_are_refused(tmp_path, source, target, message):
    (tmp_path / "mod.py").write_text(source)
    name = "_used" if "already" in message else "_h"
    with pytest.raises(ValueError, match=message):
        extract(tmp_path, tmp_path / "out", [(f"mod.py#L{target[0]}-L{target[1]}", name)])
    assert not (tmp_path / "out").exists()


def test_multiline_string_in_a_method_is_refused_by_the_self_check(tmp_path):
    source = 'class C:\n    def m(self):\n        s = """a\n        b"""\n        return s\n'
    (tmp_path / "mod.py").write_text(source)
    with pytest.raises(ValueError):
        extract(tmp_path, tmp_path / "out", [("mod.py#L3-L4", "_s")])


def test_receipt_records_inputs_and_digest(tmp_path):
    receipt, _, _ = run(tmp_path, DISPATCH, [(3, 7, "_route_known")])
    saved = json.loads((tmp_path / "out/extract.json").read_text())
    assert saved == receipt and saved["model"] is None and len(saved["inputs"]["mod.py"]) == 64


def test_stage_extraction_overlays_and_refuses_drift(tmp_path):
    from gitev.slm.stage import stage_extraction
    project = tmp_path / "project"
    project.mkdir()
    (project / "mod.py").write_text(textwrap.dedent(DISPATCH).lstrip())
    (project / "other.py").write_text("X = 1\n")
    extract(project, tmp_path / "ext", [("mod.py#L3-L7", "_route_known")])
    result = stage_extraction(project, tmp_path / "ext", tmp_path / "staged")
    assert result["changed"] == ["mod.py"] and result["extraction"] == ["_route_known"]
    assert "def _route_known" in (tmp_path / "staged/mod.py").read_text()
    assert (tmp_path / "staged/other.py").read_text() == "X = 1\n"
    (project / "mod.py").write_text((project / "mod.py").read_text() + "# drift\n")
    with pytest.raises(ValueError, match="source changed"):
        stage_extraction(project, tmp_path / "ext", tmp_path / "staged-2")


def test_if_with_returning_branch_binds_definitely(tmp_path):
    source = '''
    def pick(key, left, right):
        if key in left:
            item = left[key]
        elif key in right:
            item = right[key]
        else:
            return None
        return item * 2
    '''
    receipt, _, ns = run(tmp_path, source, [(2, 7, "_locate")])
    (helper,) = receipt["helpers"]
    assert helper["outputs"] == ["item"] and helper["returns"] is True
    assert ns["pick"]("a", {"a": 1}, {}) == 2 and ns["pick"]("b", {}, {"b": 3}) == 6
    assert ns["pick"]("c", {}, {}) is None


def test_cli_extract_and_stage(tmp_path, capsys):
    from gitev.slm.__main__ import main
    project = tmp_path / "project"
    project.mkdir()
    (project / "mod.py").write_text(textwrap.dedent(DISPATCH).lstrip())
    main(["extract", "--root", str(project), "--target", "mod.py#L3-L7", "_route_known",
          "--out", str(tmp_path / "ext")])
    assert json.loads(capsys.readouterr().out)["helpers"][0]["name"] == "_route_known"
    main(["stage", "--root", str(project), "--extraction", str(tmp_path / "ext"), "--out", str(tmp_path / "st")])
    assert json.loads(capsys.readouterr().out)["changed"] == ["mod.py"]
    with pytest.raises(SystemExit):
        main(["stage", "--root", str(project), "--extraction", str(tmp_path / "ext"), "--pin", "x",
              "--out", str(tmp_path / "st2")])


def test_stage_outside_git_keeps_project_dotfiles(tmp_path):
    from gitev.slm.stage import stage_extraction
    project = tmp_path / "project"
    project.mkdir()
    (project / "mod.py").write_text(textwrap.dedent(DISPATCH).lstrip())
    (project / ".github/workflows").mkdir(parents=True)
    (project / ".github/workflows/ci.yml").write_text("on: push\n")
    (project / ".dockerignore").write_text("*\n")
    for junk in (".git/HEAD", "__pycache__/x.pyc", ".pytest_cache/v", ".venv/bin/python"):
        (project / junk).parent.mkdir(parents=True, exist_ok=True)
        (project / junk).write_text("x")
    extract(project, project / ".ext", [("mod.py#L3-L7", "_route_known")])
    result = stage_extraction(project, project / ".ext", tmp_path / "staged")
    staged = tmp_path / "staged"
    assert result["source"] == "walk"
    assert (staged / ".github/workflows/ci.yml").exists() and (staged / ".dockerignore").exists()
    assert not any((staged / junk).exists() for junk in (".git", "__pycache__", ".pytest_cache", ".venv", ".ext"))


def test_long_signatures_and_calls_are_wrapped(tmp_path):
    source = '''
    def f(alpha_value, beta_value, gamma_value, delta_value, epsilon_value):
        if alpha_value:
            return alpha_value + beta_value + gamma_value + delta_value + epsilon_value
        return 0
    '''
    (tmp_path / "mod.py").write_text(textwrap.dedent(source).lstrip())
    extract(tmp_path, tmp_path / "out", [("mod.py#L2-L3", "_sum_all")], width=60)
    candidate = (tmp_path / "out/candidate/mod.py").read_text()
    assert "def _sum_all(\n    alpha_value,\n" in candidate and "\n):\n" in candidate
    assert "    found, value = _sum_all(\n        alpha_value,\n" in candidate and "\n    )\n    if found:" in candidate
    assert max(len(line) for line in candidate.splitlines() if "_sum_all" in line) <= 60
    namespace = {}
    exec(candidate, namespace)
    assert namespace["f"](1, 2, 3, 4, 5) == 15 and namespace["f"](0, 1, 1, 1, 1) == 0


def test_nested_nonlocal_bound_in_block_is_extracted(tmp_path):
    source = """
    def f(x):
        if x:
            total = x
            def bump():
                nonlocal total
                total += 1
            bump()
            return total
        return 0
    """
    receipt, candidate, ns = run(tmp_path, source, [(2, 8, "_branch")])
    (helper,) = receipt["helpers"]
    assert helper["inputs"] == ["x"]
    assert ns["f"](2) == 3 and ns["f"](0) == 0


def test_nonlocal_with_target_outside_block_is_still_refused(tmp_path):
    source = """
    def f(x):
        total = 0
        if x:
            def bump():
                nonlocal total
                total += 1
            bump()
            return total
        return 0
    """
    (tmp_path / "mod.py").write_text(textwrap.dedent(source).lstrip())
    with pytest.raises(ValueError, match="nonlocal"):
        extract(tmp_path, tmp_path / "out", [("mod.py#L3-L8", "_branch")])


def test_exception_handler_variable_does_not_conflict_with_earlier_try(tmp_path):
    source = """
    def f(x):
        try:
            value = int(x)
        except ValueError as error:
            return str(error)
        try:
            other = value + 1
        except ValueError as error:
            return str(error)
        return other
    """
    receipt, _, ns = run(tmp_path, source, [(6, 10, "_second")])
    assert ns["f"]("4") == 5 and "invalid literal" in ns["f"]("x")


def test_lambda_parameter_reused_in_after_sort_is_not_an_output(tmp_path):
    source = """
    def f(values):
        for item in values:
            pass
        return sorted(values, key=lambda item: item)
    """
    receipt, _, ns = run(tmp_path, source, [(2, 3, "_scan")])
    (helper,) = receipt["helpers"]
    assert "item" not in helper["outputs"]
    assert ns["f"]([2, 1]) == [1, 2]


def test_comprehension_target_reused_in_after_expression_is_not_an_output(tmp_path):
    source = """
    def f(values):
        for item in values:
            pass
        return [item for item in values]
    """
    receipt, _, ns = run(tmp_path, source, [(2, 3, "_scan")])
    (helper,) = receipt["helpers"]
    assert "item" not in helper["outputs"]
    assert ns["f"]([2, 1]) == [2, 1]


def test_try_bound_variable_is_definite_for_a_later_block(tmp_path):
    source = """
    def f(x):
        try:
            value = int(x)
        except ValueError:
            return 0
        return value + 1
    """
    receipt, _, ns = run(tmp_path, source, [(6, 6, "_result")])
    (helper,) = receipt["helpers"]
    assert helper["inputs"] == ["value"]
    assert ns["f"]("4") == 5 and ns["f"]("x") == 0


def test_name_rebound_in_a_later_sibling_branch_is_not_an_output(tmp_path):
    source = """
    def f(flag):
        if flag:
            try:
                value = 1
            except ValueError:
                return 0
            return value
        if not flag:
            try:
                value = 2
            except ValueError:
                return 0
            return value
    """
    receipt, _, ns = run(tmp_path, source, [(2, 7, "_first")])
    (helper,) = receipt["helpers"]
    assert "value" not in helper["outputs"]
    assert ns["f"](True) == 1 and ns["f"](False) == 2


def test_shadowed_name_rebound_later_is_not_an_output(tmp_path):
    source = """
    def f():
        value = "one"
        print(value)
        value = "two"
        size = len(value)
        value = "three"
        return size, value
    """
    receipt, candidate, ns = run(tmp_path, source, [(4, 5, "_middle")])
    (helper,) = receipt["helpers"]
    assert helper["outputs"] == ["size"]
    assert "    size = _middle()" in candidate and "value = _middle()" not in candidate
    assert ns["f"]() == (3, "three")


def test_parameter_annotations_are_carried_and_untyped_names_reported(tmp_path):
    source = '''
    def f(count: int, *names: str, flag=False, **extra: float) -> int:
        total = count
        print(names, extra, flag)
        return total
    '''
    receipt, candidate, ns = run(tmp_path, source, [(2, 2, "_start"), (3, 3, "_show")])
    first, second = receipt["helpers"]
    assert "def _start(count: int):" in candidate and first["untyped"] == ["return"]
    assert "def _show(extra: dict[str, float], flag, names: tuple[str, ...]) -> None:" in candidate
    assert second["untyped"] == ["flag"]
    assert ns["f"](3, "a", x=1.0) == 3


def test_block_inside_with_receives_optional_var_and_returns_outputs(tmp_path):
    source = '''
    def count_line(path):
        total = 0
        with open(path, encoding="utf-8") as handle:
            line = handle.readline().strip()
            total += len(line)
        return total, line
    '''
    data = tmp_path / "data.txt"
    data.write_text("  hi\n", encoding="utf-8")
    receipt, candidate, ns = run(tmp_path, source, [(4, 5, "_count_line")])
    (helper,) = receipt["helpers"]
    assert helper["inputs"] == ["handle", "total"]
    assert helper["outputs"] == ["line", "total"]
    assert "        line, total = _count_line(handle, total)" in candidate
    assert candidate.index("def _count_line") < candidate.index("def count_line")
    assert ns["count_line"](str(data)) == (2, "hi")


def test_return_inside_with_block_still_exits_the_context(tmp_path):
    source = '''
    from contextlib import contextmanager

    @contextmanager
    def guard(log):
        try:
            yield
        finally:
            log.append("exit")

    def choose(log, flag):
        with guard(log):
            if flag:
                return 7
            value = 3
        return value
    '''
    receipt, candidate, ns = run(tmp_path, source, [(12, 14, "_choose")])
    (helper,) = receipt["helpers"]
    assert helper["inputs"] == ["flag"] and helper["outputs"] == ["value"]
    assert "        found, value_2 = _choose(flag)" in candidate
    assert "            return value_2" in candidate
    log = []
    assert ns["choose"](log, True) == 7 and log == ["exit"]
    log = []
    assert ns["choose"](log, False) == 3 and log == ["exit"]
