"""Pytest adapters for upstream executable examples. Runs under Python 3.8."""
import ast
import contextlib
import doctest
import importlib.util
import io
import os
from pathlib import Path

import pytest

CASE = os.environ["STUDY_CASE"]
REFERENCE = Path(os.environ["STUDY_REFERENCE"])
CANDIDATE = Path(os.environ["STUDY_CANDIDATE"])


def tree_namespace():
    spec = importlib.util.spec_from_file_location("study_tree", CANDIDATE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return vars(module).copy()


def examples(function):
    # Always read test text from the pinned reference, even when testing a patch.
    node, = [f for f in ast.walk(ast.parse(REFERENCE.read_text()))
             if isinstance(f, ast.FunctionDef) and f.name == function]
    return doctest.DocTestParser().get_examples(ast.get_docstring(node))


def run_examples(name, cases, namespace):
    test = doctest.DocTest(cases, namespace, name, str(REFERENCE), 0, None)
    output = io.StringIO()
    result = doctest.DocTestRunner().run(test, out=output.write)
    assert result.attempted == len(cases) and result.failed == 0, output.getvalue()


if CASE == "tree":
    def test_upstream_demo():
        # The entire unchanged main block builds the tree, updates two ranges and prints it.
        main = ast.parse(REFERENCE.read_text()).body[-1]
        assert isinstance(main, ast.If) and isinstance(main.test, ast.Compare)
        assert main.test.left.id == "__name__" and main.test.comparators[0].value == "__main__"
        code = compile(ast.Module(body=main.body, type_ignores=[]), "<upstream demo>", "exec")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exec(code, tree_namespace())
        assert output.getvalue().splitlines() == [
            "7", "14", "15", "111", "[111, 111, 111, 7, 3, -5, 235, 235, -20, 9, 14, 15, 5, 2, -8]"]

    @pytest.mark.parametrize("method", ["left", "right", "query"])
    def test_upstream_doctests(method):
        run_examples(method, examples(method), tree_namespace())

elif CASE == "exports":
    @pytest.mark.parametrize("name", ["complement_int_list", "int_ranges_from_int_list"])
    def test_public_examples(name):
        namespace = {}
        exec("from boltons.strutils import *", namespace)
        run_examples(name, examples(name), namespace)
