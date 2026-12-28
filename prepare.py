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

    # Foundation does not carry these calls on Android, and an update of the branch took back
    # the authors' own way round it: the calls are named here, outside of the types.
    packages = root / "packages"
    change(packages / "BoundedInflate/Sources/ZipArchive/ZipFile.swift",
           ("import Foundation\n", "import Foundation\n\n"
            "private let systemRead: (Int32, UnsafeMutableRawPointer?, Int) -> Int = read\n"
            "private let systemClose: (Int32) -> Int32 = close\n"),
           ("Foundation.read(descriptor", "systemRead(descriptor"),
           ("Foundation.close(descriptor", "systemClose(descriptor"))
    change(packages / "ChatExportUI/Sources/ExportArchive/ExportFiles.swift",
           ("package enum ExportFiles {}\n",
            "private let systemWrite: (Int32, UnsafeRawPointer?, Int) -> Int = write\n\npackage enum ExportFiles {}\n"),
           ("Foundation.write(handle", "systemWrite(handle"))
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
    # The name in notifications and questions is this app's, not Telegram's.
    change(packages / "FeatureScreensUI/Sources/NotificationRules/NotificationComposer.swift",
           ('let appName = "Telegram"', 'let appName = "Ngram Loom"'))
    alerts = packages / "InputDataUI/Sources/InputDataUI/LoomAlerts.swift"
    text = alerts.read_text(encoding="utf-8")
    alerts.write_text(text.replace('title: String? = "Telegram"', 'title: String? = "Ngram Loom"')
                          .replace('appName: "Telegram"', 'appName: "Ngram Loom"'), encoding="utf-8")
    change(host / "Android/build.sh",
           ('icon="$root/Telegram-Mac/Assets.xcassets/AppIcon.appiconset/Logo_512.png"', 'icon="${ICON:?}"'))
    shutil.copytree(HERE / "brand/res", host / "Android/res", dirs_exist_ok=True)


main()
