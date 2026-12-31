"""One table out of the logs of the scripts s10_11_*: the game alone (off) against all plans (on).
python table.py tools/harness/player_xo_*.log
Every fight writes a line "[xo] test: FIGHT map.crew.player.off|on.seed key=value ..." after each alien turn; the last one counts."""
import glob, re, sys
from collections import defaultdict

LINE = re.compile(r"\[xo\] test: FIGHT (\S+)\.(\S+)\.(\S+)\.(off|on)\.(\d+) (.*)")
COLUMNS = [("fights", 7), ("rounds", 7), ("men lost %", 11), ("aliens lost %", 14), ("lost/man lost", 14), ("s/turn", 7), ("shots/round", 12), ("side %", 7), ("idle %", 7), ("covered %", 10)]


def read(paths):
    fights = {}
    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = LINE.search(line)
                if m:
                    fights[(path,) + m.groups()[:5]] = {k: float(v) for k, v in (p.split("=") for p in m.group(6).split())}
    return fights


def row(fights):
    s = defaultdict(float)
    for f in fights:
        for k, v in f.items():
            s[k] += v
    n, share = len(fights), lambda a, b: 100 * a / b if b else 0
    men, aliens = s["men"] - s["menleft"], s["aliens"] - s["aliensleft"]
    return [n, s["rounds"] / n, share(men, s["men"]), share(aliens, s["aliens"]), aliens / men if men else float("inf"), s["seconds"] / max(1, s["rounds"]),
            s["shots"] / max(1, s["rounds"]), share(s["side"], s["shots"]), share(s["idle"], s["ends"]), share(s["covered"], s["ends"])]


def main():
    paths = [p for a in sys.argv[1:] for p in sorted(glob.glob(a))]
    fights = read(paths)
    if not fights:
        sys.exit("no FIGHT line in " + (", ".join(paths) or "nothing"))
    # Only pairs: a seed that has both, so that a script cut short does not tilt the result.
    pairs = {k for k in fights if k[:4] + ("on" if k[4] == "off" else "off",) + k[5:] in fights}
    print(f"{len(fights)} fights in {len({k[0] for k in fights})} logs, {len(fights) - len(pairs)} without a partner left out")
    print(f"{'':26}" + "".join(f"{name:>{w}}" for name, w in COLUMNS))
    groups = [(".".join(g), lambda k, g=g: k[1:4] == g) for g in sorted({k[1:4] for k in pairs})]
    groups += [("all " + p, lambda k, p=p: k[3] == p) for p in sorted({k[3] for k in pairs})] + [("all " + c, lambda k, c=c: k[2] == c) for c in sorted({k[2] for k in pairs})] + [("ALL", lambda k: True)]
    for name, fits in groups:
        for on in ("off", "on"):
            mine = [fights[k] for k in pairs if fits(k) and k[4] == on]
            if mine:
                print(f"{name + ' ' + on:26}" + "".join(f"{v:>{w}.{0 if c == 'fights' else 1}f}" for v, (c, w) in zip(row(mine), COLUMNS)))
    late = max((f.get("vanilla", 0) for f in fights.values()), default=0)
    print(f"most alien turns without plans because of time or an error in one start: {late:.0f} (has to be 0)")


if __name__ == "__main__":
    main()
