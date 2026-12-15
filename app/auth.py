import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

AUTH_FILE = Path(__file__).resolve().parent.parent / "data" / "auth.json"
SESSION_SECONDS = 30 * 24 * 3600
# New for every program start, so closing and reopening Anna logs everyone out.
_RUN = secrets.token_hex(16)


def _hash(password, salt):
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)


def _load():
    try:
        return json.loads(AUTH_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return None


def password_is_set():
    return _load() is not None


def set_password(password):
    salt = os.urandom(16)
    data = {
        "salt": salt.hex(),
        "hash": _hash(password, salt).hex(),
        "secret": secrets.token_hex(32),
    }
    AUTH_FILE.parent.mkdir(exist_ok=True)
    temporary = AUTH_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps(data), encoding="utf-8")
    os.chmod(temporary, 0o600)
    temporary.replace(AUTH_FILE)


def check_password(password):
    data = _load()
    if data is None:
        return False
    expected = bytes.fromhex(data["hash"])
    actual = _hash(password, bytes.fromhex(data["salt"]))
    return hmac.compare_digest(expected, actual)


def _sign(secret, payload):
    return hmac.new(bytes.fromhex(secret), (payload + "." + _RUN).encode("utf-8"), hashlib.sha256).hexdigest()


def make_token():
    data = _load()
    if data is None:
        raise RuntimeError("No password is set")
    payload = str(int(time.time()) + SESSION_SECONDS)
    return payload + "." + _sign(data["secret"], payload)


def valid_token(token):
    data = _load()
    if data is None or not token or "." not in token:
        return False
    payload, _, signature = token.partition(".")
    expected = _sign(data["secret"], payload)
    if not hmac.compare_digest(signature.encode("utf-8"), expected.encode("utf-8")):
        return False
    return payload.isdecimal() and int(payload) >= time.time()
