"""Turns a checkout of telegram-macos (branch loom) into Ngram Loom: own name, own icon, a build on Linux."""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ID = "org.ngram.loom"


def change(path, *pairs):
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        if text.count(old) != 1:
            sys.exit(f"{path}: expected once, found {text.count(old)} times: {old}")
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")


def main():
    root, build_number = Path(sys.argv[1]).resolve(), sys.argv[2]
    host = root / "packages/TelegramHost"

    # The package lists what an Android build needs under os(macOS) only, because it is made on a Mac.
    # This recipe makes nothing but the Android app, so on Linux it takes the same lists.
    manifest = host / "Package.swift"
    text = manifest.read_text(encoding="utf-8")
    text = text.replace("os(macOS)", "os(NEXT)").replace("os(Linux)", "os(macOS)").replace("os(NEXT)", "os(Linux)")
    manifest.write_text(text, encoding="utf-8")

    # An update of the branch took back what had made these files compile for Android.
    packages = root / "packages"
    change(packages / "BoundedInflate/Sources/ZipArchive/ZipFile.swift",
           ("Foundation.read(descriptor", "Android.read(descriptor"),
           ("Foundation.close(descriptor", "Android.close(descriptor"))
    change(packages / "ChatExportUI/Sources/ExportArchive/ExportFiles.swift",
           ("Foundation.write(handle", "Android.write(handle"))
    change(packages / "PlatformServices/Package.swift",
           ('.linkedLibrary("_FoundationICU", .when(platforms: [.linux, .windows]))', '.linkedLibrary("_FoundationICU", .when(platforms: [.linux, .windows, .android]))'))

    change(host / "Android/AndroidManifest.xml",
           ('package="org.telegram.loom.preview"', f'package="{ID}"'),
           ('android:versionCode="1"', f'android:versionCode="{build_number}"'),
           ('android:label="Telegram Loom"', 'android:label="Ngram Loom"'),
           # Otherwise anybody with a cable could read the account's files.
           ('android:debuggable="true"', 'android:debuggable="false"'))
    change(host / "Android/pack.py",
           ('IDENTIFIER = "org.telegram.loom.preview"', f'IDENTIFIER = "{ID}"'),
           ('"CFBundleName": "Telegram"', '"CFBundleName": "Ngram Loom"'))
    change(host / "Sources/TelegramAndroid/TelegramAndroid.swift", ('title: "Telegram"', 'title: "Ngram Loom"'))
    change(host / "Android/build.sh",
           ('icon="$root/Telegram-Mac/Assets.xcassets/AppIcon.appiconset/Logo_512.png"', 'icon="${ICON:?}"'))
    shutil.copytree(HERE / "brand/res", host / "Android/res", dirs_exist_ok=True)


main()
