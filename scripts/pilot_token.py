"""Initialize credentials on this project's private loopback Community Build only."""
import base64
import os
import secrets
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:19876"
LOCAL = Path(__file__).resolve().parents[1] / ".local"


def post(endpoint: str, auth_password: str, **fields: str) -> bytes:
    auth = base64.b64encode(("admin:" + auth_password).encode()).decode()
    request = Request(BASE + endpoint, data=urlencode(fields).encode(),
                      headers={"Authorization": "Basic " + auth})
    with urlopen(request, timeout=10) as response:
        return response.read()


def admin_password() -> str:
    os.umask(0o077)
    password_file = LOCAL / "pilot-admin"
    initialized = LOCAL / "pilot-admin-initialized"
    if not password_file.exists():
        password = secrets.token_urlsafe(32) + "Aa1!"
        with password_file.open("x") as handle:
            handle.write(password)
    password = password_file.read_text()
    if initialized.exists():
        return password
    # Recover if initialization previously stopped after saving the new password.
    try:
        post("/api/users/change_password", "admin", login="admin",
             previousPassword="admin", password=password)
    except HTTPError as error:
        if error.code != 401:
            raise
    initialized.touch()
    return password
