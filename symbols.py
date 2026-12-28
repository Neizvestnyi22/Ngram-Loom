"""Checks that every library of an APK finds all its functions: in the libraries it names itself, or in Android.

    python3 symbols.py app.apk <folder with Android's own libraries>
"""
import struct
import sys
import zipfile
from pathlib import Path


def read(data):
    """Names a library asks for, names it gives, and the libraries it needs."""
    sections_at, = struct.unpack_from("<Q", data, 0x28)
    size, count = struct.unpack_from("<HH", data, 0x3A)
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, sections_at + i * size) for i in range(count)]
    table = next(section for section in sections if section[1] == 11)
    start = sections[table[6]][4]

    def name(offset):
        return data[start + offset:data.index(b"\0", start + offset)].decode()

    asked, given = set(), set()
    for at in range(table[4], table[4] + table[5], 24):
        word, info, _, section, _, _ = struct.unpack_from("<IBBHQQ", data, at)
        if not word:
            continue
        if section:
            given.add(name(word))
        elif info >> 4 == 1:
            asked.add(name(word))
    dynamic = next(section for section in sections if section[1] == 6)
    entries = [struct.unpack_from("<QQ", data, at) for at in range(dynamic[4], dynamic[4] + dynamic[5], 16)]
    return asked, given, [name(value) for tag, value in entries if tag == 1]


def main():
    with zipfile.ZipFile(sys.argv[1]) as package:
        ours = {Path(name).name: read(package.read(name)) for name in package.namelist() if name.endswith(".so")}
    android = {path.name: read(path.read_bytes()) for path in Path(sys.argv[2]).glob("*.so") if path.read_bytes()[:4] == b"\x7fELF"}
    broken = False
    for library in sorted(ours):
        seen, waiting, given = set(), [library], set()
        while waiting:
            one = waiting.pop()
            if one in seen:
                continue
            seen.add(one)
            found = ours.get(one) or android.get(one)
            if found is None:
                print(f"error: {library} needs {one}, which is nowhere")
                broken = True
                continue
            given |= found[1]
            waiting += found[2]
        missing = sorted(ours[library][0] - given)
        if missing:
            broken = True
            print(f"error: {library} does not find {len(missing)} functions: {', '.join(missing[:20])}")
    print("Some libraries would not open" if broken else f"All {len(ours)} libraries find their functions")
    sys.exit(broken)


if __name__ == "__main__":
    main()
