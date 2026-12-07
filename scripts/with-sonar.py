"""Run a VeriCode command with a temporary token on the private loopback instance."""
import argparse
import json
import os
import subprocess
import sys
import uuid

from pilot_token import LOCAL, admin_password, post


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", choices=["campaign", "benchmark", "pilot", "selfcheck"])
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    password = admin_password()
    name = "vericode-" + uuid.uuid4().hex
    token = json.loads(post("/api/user_tokens/generate", password, name=name))["token"]
    env = dict(os.environ, PYTHONPATH=str(LOCAL.parent / "src"), SONAR_TOKEN=token,
               SONAR_USER_HOME=str(LOCAL / "scanner-cache"),
               SONAR_SCANNER=str(LOCAL / "sonar-scanner-8.0.1.6346/bin/sonar-scanner"))
    try:
        subprocess.run([sys.executable, "-m", "vericode." + args.module, *args.arguments],
                       env=env, check=True)
    finally:
        post("/api/user_tokens/revoke", password, name=name)


if __name__ == "__main__":
    main()
