import tempfile
from pathlib import Path

from app import auth

auth.AUTH_FILE = Path(tempfile.mkdtemp()) / "auth.json"

assert not auth.password_is_set()
assert not auth.check_password("anything")
assert not auth.valid_token("1.abc")

auth.set_password("correct horse battery")
assert auth.password_is_set()
assert auth.check_password("correct horse battery")
assert not auth.check_password("wrong password")

token = auth.make_token()
assert auth.valid_token(token)
assert not auth.valid_token(token + "x")
assert not auth.valid_token("")
assert not auth.valid_token("123.abc")

auth.SESSION_SECONDS = -10
assert not auth.valid_token(auth.make_token())
auth.SESSION_SECONDS = 100

old = auth.make_token()
auth.set_password("another long password")
assert not auth.valid_token(old)

fresh = auth.make_token()
assert auth.valid_token(fresh)
auth._RUN = "a different program start"
assert not auth.valid_token(fresh)
print("Auth test passed")
