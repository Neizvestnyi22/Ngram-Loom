"""Puts your own Telegram API keys into an APK made by the workflow and signs it.

The APK from the workflow has no keys, so nobody can sign in with it. Get your own at https://my.telegram.org.
Needs TELEGRAM_API_ID, TELEGRAM_API_HASH, KEYSTORE, KEYSTORE_PASSWORD, KEY_ALIAS and KEY_PASSWORD in the environment,
and the Android build tools in the folder BUILD_TOOLS.

    python finish.py NgramLoom-nokeys.apk NgramLoom.apk
"""
import hashlib
import io
import os
import plistlib
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path


def with_keys(archive):
    out, found = io.BytesIO(), False
    with tarfile.open(fileobj=io.BytesIO(archive)) as old, tarfile.open(fileobj=out, mode="w", format=tarfile.GNU_FORMAT) as new:
        for entry in old:
            data = old.extractfile(entry).read() if entry.isfile() else None
            if entry.name == "Info.plist":
                info = plistlib.loads(data)
                info.update({name: os.environ[name] for name in ("TELEGRAM_API_ID", "TELEGRAM_API_HASH")})
                data, found = plistlib.dumps(info), True
                entry.size = len(data)
            new.addfile(entry, io.BytesIO(data) if data is not None else None)
    if not found:
        sys.exit("The archive has no Info.plist")
    return out.getvalue()


def main():
    source, target = map(Path, sys.argv[1:3])
    tools = Path(os.environ["BUILD_TOOLS"])
    java = Path(os.environ["JAVA_HOME"]) / "bin/java"
    with tempfile.TemporaryDirectory() as folder:
        loose, aligned = Path(folder) / "loose.apk", Path(folder) / "aligned.apk"
        with zipfile.ZipFile(source) as old, zipfile.ZipFile(loose, "w") as new:
            packed = with_keys(old.read("assets/app.tar"))
            for entry in old.infolist():
                if entry.filename.startswith("META-INF/") and entry.filename.endswith((".SF", ".RSA", ".MF", ".DSA", ".EC")):
                    continue
                data = old.read(entry)
                if entry.filename == "assets/app.tar":
                    data = packed
                elif entry.filename == "assets/app.sha256":
                    data = hashlib.sha256(packed).hexdigest().encode()
                new.writestr(entry.filename, data, entry.compress_type)
        subprocess.run([tools / "zipalign", "-f", "-p", "4", loose, aligned], check=True)
        subprocess.run([java, "-jar", tools / "lib/apksigner.jar", "sign", "--ks", os.environ["KEYSTORE"], "--ks-key-alias", os.environ["KEY_ALIAS"],
                        "--ks-pass", "env:KEYSTORE_PASSWORD", "--key-pass", "env:KEY_PASSWORD", "--v4-signing-enabled", "false", "--out", target, aligned], check=True)
    print(target, target.stat().st_size)


main()
