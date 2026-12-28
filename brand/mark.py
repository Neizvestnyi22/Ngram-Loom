"""Draws brand/icon.svg as an animated sticker (mark.tgs): it takes the place of Telegram's plane inside the app."""
import gzip
import json
from pathlib import Path

SCALE = 512 / 72


def at(x, y):
    return [round((x - 54) * SCALE, 2), round((y - 54) * SCALE, 2)]


def still(value):
    return {"a": 0, "k": value}


def colour(text):
    return still([round(int(text[i:i + 2], 16) / 255, 4) for i in (0, 2, 4)] + [1])


def group(name, *items):
    place = {"ty": "tr", "p": still([0, 0]), "a": still([0, 0]), "s": still([100, 100]), "r": still(0), "o": still(100), "sk": still(0), "sa": still(0)}
    return {"ty": "gr", "nm": name, "it": [*items, place]}


def line(name, start, end, ink, width):
    path = {"i": [[0, 0], [0, 0]], "o": [[0, 0], [0, 0]], "v": [at(*start), at(*end)], "c": False}
    return group(name, {"ty": "sh", "ks": still(path)}, {"ty": "st", "c": colour(ink), "o": still(100), "w": still(round(width * SCALE, 2)), "lc": 2, "lj": 2})


plate = group("plate", {"ty": "rc", "d": 1, "s": still([512, 512]), "p": still([0, 0]), "r": still(round(17 * SCALE, 2))},
              {"ty": "fl", "c": colour("23305E"), "o": still(100), "r": 1})
# What stands first is drawn on top.
shapes = [
    line("right", (66, 38), (66, 70), "FFFFFF", 8), line("right edge", (66, 38), (66, 70), "23305E", 12),
    line("slope", (42, 38), (66, 70), "8FB4FF", 8), line("slope edge", (42, 38), (66, 70), "23305E", 12),
    line("left", (42, 38), (42, 70), "FFFFFF", 8), plate,
]
ease = {"i": {"x": [0.2] * 3, "y": [1] * 3}, "o": {"x": [0.3] * 3, "y": [0] * 3}}
size = {"a": 1, "k": [{"t": 0, "s": [82, 82, 100], **ease}, {"t": 24, "s": [88, 88, 100]}]}
layer = {"ddd": 0, "ind": 1, "ty": 4, "nm": "N", "sr": 1, "ip": 0, "op": 60, "st": 0, "bm": 0, "ao": 0, "shapes": shapes,
         "ks": {"o": still(100), "r": still(0), "p": still([256, 256, 0]), "a": still([0, 0, 0]), "s": size}}
sticker = {"tgs": 1, "v": "5.5.2", "fr": 60, "ip": 0, "op": 60, "w": 512, "h": 512, "nm": "Ngram Loom", "ddd": 0, "assets": [], "layers": [layer]}
Path(__file__).with_name("mark.tgs").write_bytes(gzip.compress(json.dumps(sticker, separators=(",", ":")).encode(), 9, mtime=0))
