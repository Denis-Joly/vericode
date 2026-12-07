"""Run the live pilot against the dedicated services and revoke its temporary token."""
import datetime as dt
import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path
from urllib.request import urlopen

from pilot_token import BASE, LOCAL, admin_password, post

ROOT = LOCAL.parent


def main() -> None:
    if len(sys.argv) > 2:
        raise SystemExit("Usage: python scripts/run-pilot.py [new-result.json]")
    target = (Path(sys.argv[1]) if len(sys.argv) == 2 else
              ROOT / "results/pilot" / (dt.datetime.now(dt.UTC).strftime("%Y%m%dT%H%M%S%fZ") + ".json"))
    for _ in range(90):
        try:
            with urlopen(BASE + "/api/system/status", timeout=2) as response:
                if json.load(response)["status"] == "UP":
                    break
        except OSError:
            pass
        time.sleep(1)
    else:
        raise SystemExit("Dedicated local SonarQube server did not become ready")
    password = admin_password()
    name = "vericode-" + uuid.uuid4().hex
    token = json.loads(post("/api/user_tokens/generate", password, name=name))["token"]
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), SONAR_TOKEN=token,
               SONAR_USER_HOME=str(LOCAL / "scanner-cache"),
               SONAR_SCANNER=str(LOCAL / "sonar-scanner-8.0.1.6346/bin/sonar-scanner"))
    try:
        subprocess.run([sys.executable, "-m", "vericode.pilot", "--output", str(target)],
                       env=env, check=True)
    finally:
        post("/api/user_tokens/revoke", password, name=name)


if __name__ == "__main__":
    main()
