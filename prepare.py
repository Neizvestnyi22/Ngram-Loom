"""Turns a checkout of telegram-macos (branch loom) into Ngram Loom: own name, own icon, a build on Linux."""
import re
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


def repair(path, *pairs):
    """Like change(), but the authors may have put the thing right themselves: then nothing is left to do."""
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        if old in text:
            text = text.replace(old, new)
        else:
            print(f"{path.name}: nothing to repair any more: {old[:60]}")
    path.write_text(text, encoding="utf-8")


# Foundation does not carry these calls on Android: they have to be named outside of the types.
CALLS = {
    "read": "private let systemRead: (Int32, UnsafeMutableRawPointer?, Int) -> Int = read\n",
    "write": "private let systemWrite: (Int32, UnsafeRawPointer?, Int) -> Int = write\n",
    "close": "private let systemClose: (Int32) -> Int32 = close\n",
}


def name_system_calls(packages):
    for path in sorted(packages.glob("*/Sources/**/*.swift")):
        if path.relative_to(packages).parts[0] == "PlatformMac" or "PlatformLinux" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        used = [name for name in CALLS if re.search(rf"\bFoundation\.{name}\(", text)]
        if not used:
            continue
        for name in used:
            text = re.sub(rf"\bFoundation\.{name}\(", f"system{name.capitalize()}(", text)
        text, count = re.subn(r"(?m)^import Foundation\n", lambda found: found.group() + "\n" + "".join(CALLS[name] for name in used) + "\n", text, count=1)
        if count != 1:
            sys.exit(f"{path}: no place for the system calls")
        path.write_text(text, encoding="utf-8")
        print(f"{path.name}: {', '.join(used)} named outside of the types")


def leave_out_rust_pages(renderer):
    """Android still draws its pages the earlier way: Loom has no hostedPage there. The authors put what uses it under
    a condition, and where they forgot to, the app is not built at all."""
    absent = re.compile(r"!os\(Android\)|os\(Linux\)|os\(Windows\)|LOOM_NO_SWIFT_ENGINE")
    for path in sorted(renderer.glob("*.swift")):
        lines, inside, opening, forgotten = [], [], [], 0
        for line in path.read_text(encoding="utf-8").split("\n"):
            word = line.strip()
            if re.match(r"#if\b", word):
                inside.append(bool(absent.search(word)) and "!LOOM_NO_SWIFT_ENGINE" not in word)
                opening.append(word)
            elif word.startswith("#else") and inside:
                inside[-1] = opening[-1] == "#if os(Android)"
            elif word.startswith("#endif") and inside:
                inside.pop()
                opening.pop()
            elif not any(inside) and re.search(r"\bhostedPage\b", word.split("//")[0]):
                # Only a whole statement can be left out; anything else has to be looked at.
                if word.count("{") != word.count("}") or word.count("(") != word.count(")") or word.startswith(("var ", "let ", "guard ", ".")):
                    sys.exit(f"{path}: Android has no hostedPage: {word}")
                gap = line[:len(line) - len(line.lstrip())]
                line, forgotten = f"{gap}#if !os(Android)\n{line}\n{gap}#endif", forgotten + 1
            lines.append(line)
        if forgotten:
            path.write_text("\n".join(lines), encoding="utf-8")
            print(f"{path.name}: {forgotten} uses of hostedPage left out on Android")


ENGINE_ADDITIONS = {
    # The app used to have this helper itself; now it is only in the authors' own copy of the engine.
    "audioTranscription": """    var audioTranscription: AudioTranscriptionMessageAttribute? {
        return self.attributes.lazy.compactMap { $0 as? AudioTranscriptionMessageAttribute }.first
    }
""",
    # A voice message or a round video with a text of its own is not turned into text: the place under it is taken.
    "voiceOrRoundVideoCaption": """    var voiceOrRoundVideoCaption: String? {
        guard !self.text.isEmpty, let file = self.media.first as? TelegramMediaFile, file.isVoice || file.isInstantVideo else {
            return nil
        }
        return self.text
    }
""",
}


def without_unpublished(packages, engine):
    """The app is at times ahead of the engine the authors have published. What can be written is written here, into the
    engine; only a kind of text the published engine can never receive is left out of the app."""
    sources = engine / "submodules/TelegramCore/Sources"
    core = "\n".join(path.read_text(encoding="utf-8", errors="replace") for folder in (sources, engine / "submodules/Postbox/Sources")
                     for path in folder.glob("**/*.swift"))
    if not core:
        sys.exit(f"{engine}: the engine is not there")
    helpers = [text for name, text in ENGINE_ADDITIONS.items() if not re.search(rf"\bpublic\b[^\n]*\bvar {name}\b|^    var {name}: \w+MessageAttribute\?", core, re.M)]
    if helpers:
        (sources / "Utils/PublishedMessage.swift").write_text("import Foundation\nimport Postbox\n\npublic extension Message {\n" + "\n".join(helpers) + "}\n", encoding="utf-8")
        print(f"{len(helpers)} helpers added to the engine")

    # The app names this refusal at sign-in on its own; the server's word for it is not published, so it comes as "generic".
    sign_in = sources / "Authorization.swift"
    text = sign_in.read_text(encoding="utf-8")
    if not re.search(r"\bsimRefused\b", core):
        errors = re.search(r"public enum AuthorizationCodeRequestError \{\n(?:    case [^\n]*\n)+", text)
        if not errors:
            sys.exit(f"{sign_in}: the errors of sign-in look different")
        sign_in.write_text(text[:errors.end()] + "    case simRefused\n" + text[errors.end():], encoding="utf-8")
        print("simRefused added to the engine's sign-in errors")

    # The scheme the authors have published has no such kind of text, so the server never sends it to this app.
    left_out = {
        "textCustom": [(r"(?m)^[ \t]*case let \.textCustom\(\w+, _\):.*\n", ""), (r",\s*let \.textCustom\(\w+, _\)", "")],
    }
    for name, rules in left_out.items():
        if re.search(rf"\b{name}\b", core):
            continue
        for path in sorted(packages.glob("*/Sources/**/*.swift")):
            text = old = path.read_text(encoding="utf-8")
            if name not in text:
                continue
            for pattern, new in rules:
                text = re.sub(pattern, new, text)
            if re.search(rf"\b{name}\b", text):
                sys.exit(f"{path}: {name} is not in the published engine and is used in a way this recipe does not know")
            if text != old:
                path.write_text(text, encoding="utf-8")
                print(f"{path.name}: the published engine has no {name}, left out")


def main():
    root, build_number = Path(sys.argv[1]).resolve(), sys.argv[2]
    host = root / "packages/TelegramHost"

    # The package lists what an Android build needs under os(macOS) only, because it is made on a Mac.
    # This recipe makes nothing but the Android app, so on Linux it takes the same lists.
    manifest = host / "Package.swift"
    text = manifest.read_text(encoding="utf-8")
    text = text.replace("os(macOS)", "os(NEXT)").replace("os(Linux)", "os(macOS)").replace("os(NEXT)", "os(Linux)")
    manifest.write_text(text, encoding="utf-8")

    packages = root / "packages"
    name_system_calls(packages)
    repair(packages / "PlatformServices/Package.swift",
           ('.linkedLibrary("_FoundationICU", .when(platforms: [.linux, .windows]))', '.linkedLibrary("_FoundationICU", .when(platforms: [.linux, .windows, .android]))'))
    # Swift names the folders of resources .bundle or .resources, depending on its build system.
    repair(root / "buildbox/loom-strip-sources.py", ('.endswith(".bundle")', '.endswith((".bundle", ".resources"))'))

    without_unpublished(packages, root / "submodules/telegram-ios")
    leave_out_rust_pages(packages / "Loom/Sources/LoomUI/Renderer")

    # The app calls two sets of Rust functions. On a computer one library holds both (rust/window), on Android the
    # second one was left out, and the app closed at once. Both have to be in one library: they share their objects.
    loomhost = packages / "Loom/Devkit/android/host"
    if "telegram-rust" not in (loomhost / "Cargo.toml").read_text(encoding="utf-8"):
        change(loomhost / "Cargo.toml", ('loom-bridge = { path = "../../../rust/bridge" }\n',
                                         'loom-bridge = { path = "../../../rust/bridge" }\ntelegram-rust = { path = "../../../../../rust/app" }\n'))
        change(loomhost / "src/lib.rs", ("extern crate loom_bridge as _;\n", "extern crate loom_bridge as _;\nextern crate telegram_rust as _;\n"))
        # The list of exact versions beside it does not know the second set yet: Cargo adds it.
        change(host / "Android/build.sh", ("build --release --locked -p loomhost", "build --release -p loomhost"))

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
    # The sign on the sign-in screen and in the middle of QR codes.
    for plane in ("Resources/tgs/login_airplane.tgs", "Telegram-Mac/Assets.xcassets/PlaneLogoPlain.dataset/PlaneLogoPlain.tgs"):
        if not (root / plane).is_file():
            sys.exit(f"{plane} is not there any more: find where Telegram's sign is now")
        shutil.copyfile(HERE / "brand/mark.tgs", root / plane)
    shutil.copytree(HERE / "brand/res", host / "Android/res", dirs_exist_ok=True)


if __name__ == "__main__":
    main()
