"""Single-shot and visible-test feedback loops with durable generation boundaries."""
import ast
import difflib
import json
from collections.abc import Callable

from .execution import evaluate
from .provider import ContextLimit, Messages, Provider

SYSTEM = ("Repair the Python module to satisfy the task. Return only the complete replacement "
          "module as Python source. Preserve the public function signature.")


def prompt(context: dict[str, str], source: str, feedback: dict | None,
           findings: list[dict] | None = None) -> Messages:
    task = {"task": context["task.txt"], "source": source}
    if findings is not None:
        task["static_findings"] = findings
    if feedback is not None:
        task["visible_test_feedback"] = feedback
        task["instruction"] = ("Revise the module. You may instead reply DONE to submit "
                               "your last valid patch.")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": json.dumps(task)}]


def parse_patch(answer: str, entrypoint: str) -> str:
    lines = answer.strip().splitlines()
    if lines and lines[0] in ("```python", "```") and lines[-1] == "```":
        lines = lines[1:-1]
    source = "\n".join(lines).strip() + "\n"
    if len(source.encode()) > 32768:
        raise ValueError("Patch exceeds 32 KiB")
    module = ast.parse(source)
    if not any(isinstance(stmt, ast.FunctionDef) and stmt.name == entrypoint
               for stmt in module.body):
        raise ValueError(f"Missing function {entrypoint}")
    return source


def repair(run: dict, context: dict[str, str], entrypoint: str, model: Provider,
           limits: dict, save: Callable[[], None], analyze: Callable[[str], dict] | None = None) -> None:
    turns = run["turns"]
    max_turns = 1 if run["strategy"] == "A" else 3
    visible = json.loads(context["visible.json"])
    original = context["solution.py"]
    source = original
    feedback = None
    has_candidate = False
    snapshot = None
    if run["strategy"] == "C":
        if analyze is None:
            raise RuntimeError("Strategy C requires live static analysis")
        if "baseline_scan" not in run:
            run["baseline_scan"] = analyze(original)
            save()
        snapshot = run["baseline_scan"]
    for index in range(max_turns):
        if index == len(turns):
            messages = prompt(context, source, feedback, snapshot["findings"] if snapshot else None)
            turn = {"state": "requesting", "messages": messages}
            turns.append(turn)
            save()  # If interrupted here, the request might have reached the provider.
            try:
                reply = model.complete(messages, run["seed"])
            except ContextLimit as error:
                run.update(status="context_limit", error=str(error))
                turn["state"] = "budget_rejected"
                save()
                return
            except (OSError, KeyError, ValueError, RuntimeError) as error:
                run.update(status="provider_error", error=f"{type(error).__name__}: {error}")
                turn["state"] = "usage_unknown"
                save()
                return
            turn["completion"] = {k: v for k, v in reply.items() if k != "request"}
            turn["state"] = "received"
            save()
        else:
            turn = turns[index]
            if turn["state"] == "requesting":
                run.update(status="interrupted_request", error="Provider usage unknown")
                save()
                return

        if turn["state"] == "received":
            answer = turn["completion"]["answer"]
            if index and has_candidate and answer.strip() == "DONE":
                turn["action"] = "finish"
            else:
                try:
                    candidate = parse_patch(answer, entrypoint)
                except (SyntaxError, ValueError, RecursionError) as error:
                    turn.update(action="invalid_patch", feedback={"invalid_patch": str(error)[:200]})
                else:
                    turn.update(action="patch", source=candidate,
                                feedback=evaluate(candidate, entrypoint, visible, limits))
            if run["strategy"] == "C" and turn["action"] == "patch":
                turn["scan"] = analyze(turn["source"])
            turn["state"] = "evaluated"
            save()
        if turn["action"] == "finish":
            break
        if turn["action"] == "patch":
            source = turn["source"]
            snapshot = turn.get("scan")
            has_candidate = True
        feedback = turn["feedback"]
    if has_candidate:
        edits = list(difflib.ndiff(original.splitlines(), source.splitlines()))
        run.update(candidate=source, status="awaiting_evaluation",
                   lines_added=sum(x.startswith("+ ") for x in edits),
                   lines_removed=sum(x.startswith("- ") for x in edits))
    else:
        run["status"] = "invalid_patch"
    save()


def account(run: dict) -> None:
    usage = [turn["completion"]["usage"] for turn in run["turns"] if "completion" in turn]
    run["tokens"] = {k: sum(item[k] for item in usage) for k in
                     ("prompt_tokens", "completion_tokens", "total_tokens")}
    run["unknown_usage_calls"] = sum(t["state"] in ("requesting", "usage_unknown")
                                     for t in run["turns"])
    run["api_cost_usd"] = 0
