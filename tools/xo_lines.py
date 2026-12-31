"""Lines a workshop project text takes on the screen: python tools/xo_lines.py <mod> [file stem ...]
The panel cuts a text after 7 lines. Letter widths come from the game's font "X2 Strategy SDF" (112 points, bundle generated_font_common);
the width of the panel was fitted to four shots (it lies between 472.4 and 474.7 units at letter size 15, 18 units per line)."""
import glob, json, os, sys

MOST, WIDTH, SIZE = 7, 472.5, 15
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADVANCE = {
    ' ': 35.4, '!': 34.8, '"': 47.1, '#': 89.9, '$': 63.5, '%': 74.1, '&': 83.2, "'": 26.6, '(': 35.5, ')': 35.5, '*': 58.6, '+': 59.6, ',': 29.0, '-': 47.1,
    '.': 28.7, '/': 41.0, '0': 66.2, '1': 44.4, '2': 60.5, '3': 61.1, '4': 64.4, '5': 60.9, '6': 64.5, '7': 51.4, '8': 64.4, '9': 64.5, ':': 28.7, ';': 29.0,
    '<': 59.7, '=': 61.1, '>': 59.7, '?': 63.9, '@': 109.3, 'A': 71.0, 'B': 67.4, 'C': 64.8, 'D': 70.3, 'E': 59.2, 'F': 54.2, 'G': 67.0, 'H': 72.6, 'I': 31.5,
    'J': 33.5, 'K': 65.6, 'L': 50.1, 'M': 93.8, 'N': 75.9, 'O': 68.3, 'P': 63.4, 'Q': 68.3, 'R': 66.9, 'S': 62.4, 'T': 49.6, 'U': 69.8, 'V': 65.9, 'W': 97.8,
    'X': 66.4, 'Y': 59.0, 'Z': 55.7, '[': 35.2, '\\': 41.0, ']': 35.2, '^': 70.2, '_': 53.6, '`': 31.8, 'a': 61.1, 'b': 63.8, 'c': 59.4, 'd': 63.9, 'e': 60.5,
    'f': 42.2, 'g': 62.4, 'h': 64.3, 'i': 29.4, 'j': 29.4, 'k': 56.3, 'l': 29.6, 'm': 101.2, 'n': 65.3, 'o': 61.1, 'p': 63.9, 'q': 63.9, 'r': 40.3, 's': 56.1,
    't': 50.4, 'u': 64.9, 'v': 55.0, 'w': 94.1, 'x': 54.6, 'y': 55.2, 'z': 52.3, '{': 43.7, '|': 29.9, '}': 43.6, '~': 63.4,
}


def width(s):       # the font asset also takes 2/100 of the letter size off after every letter
    return sum(ADVANCE.get(c, 66.0) * SIZE / 112 - 0.02 * SIZE for c in s)


def lines(text):
    out = []
    for part in text.split("\n"):
        line = ""
        for word in part.split(" "):
            longer = line + " " + word if line else word
            if line and width(longer) > WIDTH:
                out.append(line)
                longer = word
            line = longer
        out.append(line)
    return out


def main(mod, *stems):
    bad = n = 0
    for path in sorted(glob.glob(os.path.join(ROOT, "mods", mod, "template/strategy/projects/engineering/**/*.json"), recursive=True)):
        stem = os.path.basename(path)[:-5]
        parts = json.load(open(path, encoding="utf-8-sig"))["asset"].get("_components", [])
        text = next((c.get("$content") for c in parts if c.get("$t") == "Description"), None)
        if not isinstance(text, str) or stems and stem not in stems:
            continue
        got, n = lines(text), n + 1
        bad += len(got) > MOST
        if stems or len(got) > MOST:
            print(f"{stem}: {len(got)} lines" + (" - CUT" if len(got) > MOST else "") + "".join("\n    " + x for x in got))
    print(f"{n} workshop texts, {bad} longer than {MOST} lines")
    return bad > 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
