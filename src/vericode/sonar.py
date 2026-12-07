"""Fresh Community Build findings for a single writer on a dedicated pilot project."""
import hashlib
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SERVER = "http://127.0.0.1:19876"


def get(path: str, **params: str) -> dict:
    url = SERVER + path + "?" + urlencode(params)
    request = Request(url, headers={"Authorization": "Bearer " + os.environ["SONAR_TOKEN"]})
    with urlopen(request, timeout=10) as response:
        return json.load(response)


def scan(source: str, project: str) -> dict:
    digest = hashlib.sha256(source.encode()).hexdigest()
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        (work / "solution.py").write_text(source)
        command = [
            os.environ.get("SONAR_SCANNER", "sonar-scanner"),
            "-Dsonar.host.url=" + SERVER, "-Dsonar.projectKey=" + project,
            "-Dsonar.projectVersion=" + digest, "-Dsonar.sources=.",
            "-Dsonar.inclusions=solution.py", "-Dsonar.scm.disabled=true",
            "-Dsonar.python.version=3.12", "-Dsonar.sourceEncoding=UTF-8",
            "-Dsonar.scanner.skipJreProvisioning=true",
        ]
        log = subprocess.run(command, cwd=work, timeout=180, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if log.returncode:
            # Keep diagnostics useful without persisting credentials or local paths.
            errors = [line for line in log.stdout.splitlines() if "ERROR" in line]
            detail = "\n".join(errors[-5:]).replace(os.environ["SONAR_TOKEN"], "[redacted]")
            raise RuntimeError(f"Scanner exited {log.returncode}: {detail}")
        report = (work / ".scannerwork/report-task.txt").read_text().splitlines()
        task_id = dict(line.split("=", 1) for line in report)["ceTaskId"]

    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        task = get("/api/ce/task", id=task_id)["task"]
        if task["status"] == "SUCCESS":
            break
        if task["status"] not in ("PENDING", "IN_PROGRESS"):
            raise RuntimeError(f"Analysis task {task_id} ended {task['status']}")
        time.sleep(0.5)
    else:
        raise TimeoutError(f"Analysis task {task_id} timed out")

    def check_latest() -> None:
        latest = get("/api/project_analyses/search", project=project, ps="1")["analyses"][0]
        if latest["key"] != task["analysisId"] or latest["projectVersion"] != digest:
            raise RuntimeError("Latest analysis does not match submitted source")

    check_latest()
    response = get("/api/issues/search", components=project, resolved="false", ps="500")
    issues = response["issues"]
    if len(issues) != response["paging"]["total"]:
        raise RuntimeError("Pilot exceeded single-page findings limit")
    if any(issue["project"] != project for issue in issues):
        raise RuntimeError("Issue query returned another project")
    check_latest()
    return {
        "source_sha256": digest, "task_id": task_id, "analysis_id": task["analysisId"],
        "seconds": round(time.monotonic() - start, 3),
        "findings": sorted(({key: issue.get(key) for key in ("rule", "line", "message")}
                            for issue in issues), key=lambda i: (i["line"] or 0, i["rule"], i["message"])),
    }


class ScanError(RuntimeError):
    pass


def environment() -> dict:
    profiles = get("/api/qualityprofiles/search", language="py")["profiles"]
    profile, = (p for p in profiles if p["isDefault"])
    active = get("/api/rules/search", qprofile=profile["key"], activation="true",
                 languages="py", ps="500", f="actives")
    if len(active["rules"]) != profile["activeRuleCount"] or not profile["isBuiltIn"]:
        raise RuntimeError("Expected complete built-in Python profile")
    # Profile keys are installation-specific. Hash rule identities and active settings.
    rules = {}
    for rule in active["rules"]:
        binding, = (a for a in active["actives"][rule["key"]] if a["qProfile"] == profile["key"])
        rules[rule["key"]] = {k: binding.get(k) for k in ("severity", "params", "impacts")}
    plugins = get("/api/plugins/installed")["plugins"]
    return {"server": get("/api/system/status")["version"],
            "python_analyzer": next(p["version"] for p in plugins if p["key"] == "python"),
            "profile": profile["name"], "active_rules": len(rules),
            "rules_sha256": hashlib.sha256(json.dumps(rules, sort_keys=True).encode()).hexdigest(),
            "scanner_cli": scanner_version()}


def scanner_version() -> str:
    process = subprocess.run([os.environ.get("SONAR_SCANNER", "sonar-scanner"), "--version"],
                             capture_output=True, text=True, timeout=30, check=True)
    line = next(line for line in process.stdout.splitlines() if "SonarScanner CLI " in line)
    return line.split("SonarScanner CLI ", 1)[1].strip()
