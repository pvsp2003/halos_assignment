"""Decrypt the emailed, AES-256 encrypted settings file into .env.

Usage (from the project folder):
    python scripts/decrypt_env.py path/to/halos_env.gpg --key <password>

The password is sent to you separately. Leave out --key to be asked for it instead (it then
stays out of your shell history). Writes .env in the project folder.
Needs GPG: it ships with Git for Windows and is standard on macOS (brew install gnupg) and Linux.
"""
from __future__ import annotations

import argparse
import getpass
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GIT_FOR_WINDOWS_GPG = [
    Path(r"C:\Program Files\Git\usr\bin\gpg.exe"),
    Path(r"C:\Program Files (x86)\Git\usr\bin\gpg.exe"),
]


def find_gpg() -> str | None:
    found = shutil.which("gpg")
    if found:
        return found
    return next((str(p) for p in GIT_FOR_WINDOWS_GPG if p.exists()), None)


def main() -> int:
    ap = argparse.ArgumentParser(description="Decrypt halos_env.gpg into .env")
    ap.add_argument("file", nargs="?", default=str(ROOT / "halos_env.gpg"),
                    help="the encrypted file from the email (default: halos_env.gpg in the project folder)")
    ap.add_argument("--out", default=str(ROOT / ".env"), help="where to write it (default: .env in the project folder)")
    ap.add_argument("-k", "--key", help="the password sent to you separately (if omitted, you are asked for it)")
    ap.add_argument("--force", action="store_true", help="overwrite an existing .env")
    args = ap.parse_args()

    src, out = Path(args.file), Path(args.out)
    if not src.exists():
        print(f"Encrypted file not found: {src}")
        return 1
    if out.exists() and not args.force:
        print(f"{out} already exists. Re-run with --force to replace it.")
        return 1
    gpg = find_gpg()
    if not gpg:
        print("GPG not found. Install Git for Windows, or 'brew install gnupg' (macOS) / 'apt install gnupg' (Linux).")
        return 1

    # Interactive: ask without echoing. Piped (e.g. from a password manager): read one line.
    if args.key:
        password = args.key
    else:
        password = getpass.getpass("Password: ") if sys.stdin.isatty() else sys.stdin.readline()
    password = password.strip()
    if not password:
        print("No password given.")
        return 1

    tmp = out.with_name(out.name + ".tmp")
    result = subprocess.run(
        [gpg, "--batch", "--yes", "--quiet", "--pinentry-mode", "loopback", "--passphrase-fd", "0",
         "--decrypt", "--output", str(tmp), str(src)],
        # Bytes, not text: on Windows text mode would send "\r\n" and the "\r" would become part of the password.
        input=(password + "\n").encode("utf-8"), capture_output=True,
    )
    if result.returncode != 0:
        tmp.unlink(missing_ok=True)
        detail = result.stderr.decode("utf-8", "replace").strip().splitlines()
        print("Could not decrypt: wrong password or damaged file." + (f"\n  gpg: {detail[-1]}" if detail else ""))
        return 1
    tmp.replace(out)
    print(f"Wrote {out}. Start the app with: streamlit run app.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
