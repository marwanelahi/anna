import getpass

from app.auth import set_password

first = getpass.getpass("Choose a password for Anna (it stays hidden): ")
if len(first) < 10:
    raise SystemExit("Too short. Use at least 10 characters. Nothing saved.")
if getpass.getpass("Type it again: ") != first:
    raise SystemExit("The two passwords are different. Nothing saved.")
set_password(first)
print("Password saved. Anna's web chat will now ask for it.")
