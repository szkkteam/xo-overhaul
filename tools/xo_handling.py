"""xo_handling: prepared rows of slice 9 (items agent) from a cell table into balance/.

  python tools/xo_handling.py [--write] [--undo]                docs/design/slice-9-handoff/handling.csv: handling gains (amendment 11)
  python tools/xo_handling.py --last-tier [--write] [--undo]    last-tier.csv beside it: singularity gun and torpedo, last URSA plate (section C)

A table has file, id, column, old, new. Old value `(new row)` = the row must not exist yet and is added at the end, `(new column)` = so is the
column. Every old value is checked first; one that differs (somebody changed the row) stops everything and nothing is written.
handling.csv may touch handling columns only, never prices. Afterwards: `xo_gen.py scale --write`. Order and proof: docs/design/slice-9-handoff/items.md
"""
import csv
import sys

import xo_gen as x

BOARD = x.ROOT / "docs/design/slice-9-handoff"
KEY = {"branches.csv": "branch"}
HANDLING = {"weapons.csv": {"mag", "rel", "tu", "reload_tu", "weight", "overrides", "blurb"}, "branches.csv": {"mk_handling"}}
ROW, COLUMN = "(new row)", "(new column)"


def cells(name):
    with open(BOARD / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main(write, undo, last):
    todo = cells("last-tier.csv" if last else "handling.csv")
    names = list(dict.fromkeys(c["file"] for c in todo))
    tables, heads, bad, added = {n: x.read_csv(n) for n in names}, {n: list(x.header_of(n)) for n in names}, [], set()
    for c in todo:
        name, key = c["file"], KEY.get(c["file"], "id")
        rows, head = tables[name], heads[name]
        if not last and c["column"] not in HANDLING.get(name, ()):
            bad.append(f"{c['id']} {c['column']}: not a handling cell")
            continue
        if c["old"] == COLUMN:
            if (c["column"] in head) != undo:
                bad.append(f"{name}: column {c['column']} is {'missing' if undo else 'there already'}")
            elif undo:
                head.remove(c["column"])
            else:
                head.append(c["column"])
                for r in rows:
                    r[c["column"]] = ""
            continue
        hit = [r for r in rows if r[key] == c["id"]]
        if c["old"] == ROW:
            if undo:
                tables[name] = [r for r in rows if r[key] != c["id"]]
                continue
            if hit and (name, c["id"]) not in added:
                bad.append(f"{c['id']}: is in {name} already")
                continue
            if not hit:
                hit = [dict.fromkeys(head, "") | {key: c["id"]}]
                rows += hit
                added.add((name, c["id"]))
            if c["column"] not in head:
                bad.append(f"{name}: no column {c['column']}")
                continue
            hit[0][c["column"]] = c["new"]
            continue
        old, new = (c["new"], c["old"]) if undo else (c["old"], c["new"])
        if len(hit) != 1:
            bad.append(f"{c['id']}: {len(hit)} rows in {name}")
        elif hit[0][c["column"]] != old:
            bad.append(f"{c['id']} {c['column']}: is '{hit[0][c['column']]}', the table expects '{old}'")
        else:
            hit[0][c["column"]] = new
    for b in bad:
        print("ERROR", b)
    if write and not bad:
        for n in names:
            x.write_csv(n, tables[n], heads[n])
    print(f"{len(todo) - len(bad)} of {len(todo)} cells {'written; now: python tools/xo_gen.py scale --write' if write and not bad else 'fit, nothing written'}")
    return 1 if bad else 0


if __name__ == "__main__":
    if set(sys.argv[1:]) - {"--write", "--undo", "--last-tier"}:
        sys.exit(__doc__)
    sys.exit(main(*(f in sys.argv for f in ("--write", "--undo", "--last-tier"))))
