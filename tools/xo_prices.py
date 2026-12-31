"""xo_prices: a price curve for guns and suits, tried out in the income model (slice-9-spec.md, amendments 9 and 14).

  python tools/xo_prices.py propose      writes docs/design/slice-9-handoff/prices.csv and prints what it does to both players
  python tools/xo_prices.py sells        everything an engineering project makes that sells for more than half of its build cost, today and
                                         with the table; build cost = cash + material at the full shop price
  python tools/xo_prices.py check        rules of the table and its fixtures (exit 1)
  python tools/xo_prices.py funding [$]  what the three players have left with so much extra funding a month (default: FUNDING), and its patch
  python tools/xo_prices.py apply MOD [--write]    puts the table and FUNDING into a mod: costs and sale prices in our files, .patch files for
                                         vanilla's, balance/prices.csv, and .xo_prices.json, by which xo_gen.py and xo_machines.py know that
                                         this mod has the curve. Without --write only a list. A second run changes nothing
  python tools/xo_prices.py verify MOD   exit 1 when a file of the mod does not have the table's price or the funding (run it before a freeze)

More money after the playthrough: change FUNDING below, `apply MOD --write`, validate, deploy; it reaches new campaigns only.

Until `apply` has run nothing in balance/ or in a mod is changed. CASH and MATERIAL are the proposal: the share that stays, by line or suit. What opened up to day 130 keeps its price; its sale price may fall.
"""
import csv
import datetime
import functools
import json
import math
import re
import shutil
import sys
from pathlib import Path

import xo_crews as c
import xo_gen as x
import xo_ladder
import xo_money as money

sys.stdout.reconfigure(encoding="utf-8")
TABLE = Path(__file__).resolve().parent.parent / "docs/design/slice-9-handoff/prices.csv"
PROJECTS = "template/strategy/projects/engineering"
FUNDING = 0             # $ of extra funding a month, all six regions together, from phase 3 (day 180, first paid on 1 July) on
PHASE = "template/strategy/projects/phases/phase3"
FROM = 145              # nothing older gets cheaper; MAG and Pulse MK3 open on 145 but are in hand at the checkpoint of day 194
CASH = {"mag": .60, "pulse": .85, "gauss": .55, "rail": .50, "sonic": .45, "plasma": .40, "antimatter": .45,
        "stealthsuit": .80, "xo_ripper": .65, "colossus": .60, "colossus_v2": .60, "xo_alphawolf": .65, "exosuit": .45, "xo_sentinel": .45, "xo_warder": .45,
        "xo_devastator": .45, "xo_paragon": .45}
MATERIAL = {"mag": .70, "pulse": .80, "gauss": .70, "rail": .55, "sonic": .50, "plasma": .50, "antimatter": .50,
            "stealthsuit": .80, "xo_ripper": .70, "colossus": .60, "colossus_v2": .60, "xo_alphawolf": .70, "exosuit": .50, "xo_sentinel": .50, "xo_warder": .50,
            "xo_devastator": .50, "xo_paragon": .50}
RARE = {"item/alien_singularity_core"}      # one a gun: never less
LIMIT = 0.5
FIELDS = ("id", "name", "line", "mk", "class", "day", "old_cash", "new_cash", "old_items", "new_items", "old_build", "new_build", "old_sell", "new_sell", "old_sells_at", "new_sells_at")


def value(items):
    """full shop price of the material"""
    return sum(int(n) * money.sell(i) for i, n in (p.rsplit(":", 1) for p in items.split(";") if p))


def worth(item):
    """shop price of a material; a core stays worth the captured guns it is made of, also when its own sale price has been halved"""
    old = next((r["old_sell"] for r in stored() if r["line"] == "core" and item.endswith("/" + r["id"])), None) if applied() else None
    return float(old) if old else money.sell(item)


def cut(items, share):
    """rounded up, so that no material disappears"""
    pairs = [p.rsplit(":", 1) for p in items.split(";") if p]
    return ";".join(f"{i}:{n if i in RARE else math.ceil(int(n) * share - 1e-9)}" for i, n in pairs)


def row(i, name, line, mk, cls, day, cash, items, sell, change=True):
    share, stuff = (CASH[line], MATERIAL[line]) if change and day >= FROM and line in CASH else (1, 1)
    new, bits = x.rnd(cash * share / 500) * 500, cut(items, stuff)
    build, after = cash + value(items), new + value(bits)
    out = min(sell, math.floor(after * LIMIT / 1000) * 1000)
    return dict(zip(FIELDS, (i, name, line, mk, cls, day, round(cash), new, items, bits, round(build), round(after), round(sell), round(out),
                             f"{sell / build:.0%}" if build else "", f"{out / after:.0%}" if after else "")))


@functools.lru_cache(None)
def table():
    """every buildable gun of the ladder (with its pistols) and every suit"""
    out, rows = [], xo_ladder.read_rows()
    seen = set()
    for b, mk, day in xo_ladder.STEPS:
        for cls in ("pistol", *c.SQUAD_CLASSES):
            w = xo_ladder.gun_row(rows, b, mk, cls)
            if not w or w["id"] in seen or b == "ballistic":
                continue
            seen.add(w["id"])
            cash, items = xo_ladder.cost(w), money.gun_items(w, b)
            if cash:
                out.append(row(w["id"], xo_ladder.name(b, mk), b, mk, cls, day, cash, items, money.sell(f"item/weapon/{w['id']}")))
    # no MK cheaper than the one before it, in cash and in each material
    for a in out:
        older = [r for r in out if r["line"] == a["line"] and r["class"] == a["class"] and step(r["mk"]) < step(a["mk"])]
        for r in older:
            a["new_cash"] = max(a["new_cash"], r["new_cash"])
            old = dict(p.rsplit(":", 1) for p in r["new_items"].split(";") if p)
            a["new_items"] = ";".join(f"{i}:{max(int(n), int(old.get(i, 0)))}" for i, n in (p.rsplit(":", 1) for p in a["new_items"].split(";") if p))
        a["new_build"] = round(a["new_cash"] + value(a["new_items"]))
        a["new_sell"] = min(a["old_sell"], math.floor(a["new_build"] * LIMIT / 1000) * 1000)
        a["new_sells_at"] = f"{a['new_sell'] / a['new_build']:.0%}"
    for i, s in money.suits().items():
        if s["cost"] and float(s["cost"]):
            day = int(s["first_day"] or {"guardian_v2": 73, "colossus_v2": 194}[i])
            out.append(row(i, s["name"], i, "", "suit", day, float(s["cost"]), s["eng_items"], money.sell(f"item/armour/human/xenonaut/{i}")))
    return out


LEAVE = {"resource_alloys": "vanilla's shop for material at its own price: no gain, and the price falls with every sale",
         "resource_alenium": "as resource_alloys"}


@functools.lru_cache(None)
def sell_only():
    """everything else that sells for more than half of the cheapest way to get it: only its sale price changes. A core keeps its worth as
    material: that is what the stripped guns would have brought"""
    mine, out = {r["id"] for r in table()}, {}
    for i, cash, need, goods in projects():
        got = [g for g in goods if g[3] and g[1] > 0]
        build = cash + sum(n * money.sell(k) for k, n in need)
        for rel, n, sale, _ in got:
            key = rel.split("/")[-1]
            if key in mine or i in LEAVE or not build or n * sale <= LIMIT * build:
                continue
            new = math.floor(build / n * LIMIT / 1000) * 1000
            if key not in out or new < out[key]["new_sell"]:
                items = ";".join(f"{k}:{n:g}" for k, n in need)
                kind = "plane" if rel.startswith("aircraft/") else "hull" if rel.startswith("actor/") else "core" if "core" in key else "gun"
                out[key] = dict(zip(FIELDS, (key, f"{key} (by {i})", kind, "", "sale price only", 0, round(cash), round(cash), items, items, round(build / n), round(build / n), round(sale), new,
                                             f"{sale * n / build:.0%}", f"{new * n / build:.0%}")))
    return list(out.values())


def step(mk):
    return {"v1": 0.1, "v2": 0.2}.get(mk) or float(mk)


# ---------------------------------------------------------------- rules
@functools.lru_cache(None)
def guns():
    rows = xo_ladder.read_rows()
    return {(b, mk, cls): (day, g) for cls in c.SQUAD_CLASSES for b, mk, day, _, g in xo_ladder.ladder(rows, cls)}


def senseless(rows, cash, build):
    """vanilla guns and suits for which one of ours that is open by then is at least as good on every armour and not dearer in cash and in all"""
    out, by = [], {(r["line"], str(r["mk"]), r["class"]): r for r in rows if r["class"] not in ("suit", "sale price only")}
    for (b, mk, cls), r in by.items():
        if mk[0] != "v" or (b, mk, cls) not in guns() or mk == "v1":      # v1 is only a step to v2, at the same price
            continue
        day, g = guns()[b, mk, cls]
        for (b2, mk2, cls2), r2 in by.items():
            if cls2 == cls and mk2[0] != "v" and (b2, mk2, cls) in guns():
                d2, g2 = guns()[b2, mk2, cls]
                if d2 <= day and r2[cash] <= r[cash] and r2[build] <= r[build] and all(p >= q - 1e-6 for a in (0, 20, 40, 60) for p, q in zip(g2.at(a), g.at(a))):
                    out.append(f"{r['name']} {cls} beside {r2['name']}")
    suits = {r["id"]: r for r in rows if r["class"] == "suit"}
    info = money.suits()
    num = lambda i, k: float(info[i][k] or 0)  # noqa: E731
    for i, r in suits.items():
        if info[i]["source"] == "vanilla":
            for j, r2 in suits.items():
                if info[j]["source"] != "vanilla" and r2["day"] <= r["day"] and r2[cash] <= r[cash] and r2[build] <= r[build] and num(j, "hp") >= num(i, "hp") \
                        and num(j, "armour_pen_reduction") >= num(i, "armour_pen_reduction") and num(j, "weight") <= num(i, "weight") and num(j, "tu_effect") >= num(i, "tu_effect"):
                    out.append(f"{r['name']} beside {r2['name']}")
    return out


def faults(rows, old=()):
    """broken rules of a price table; `old`: vanilla items that are senseless today already"""
    out = []
    for r in rows:
        if r["day"] <= 130 and (r["new_cash"], r["new_items"]) != (r["old_cash"], r["old_items"]):
            out.append(f"{r['id']}: opened on day {r['day']} and changes its price")
        if r["new_sell"] > LIMIT * r["new_build"]:
            out.append(f"{r['id']}: sells for {r['new_sell']}, more than half of {r['new_build']}")
        for q in rows:
            if q["class"] == r["class"] and r["class"] not in ("suit", "sale price only") and q["line"] == r["line"] and step(q["mk"]) < step(r["mk"]) and (q["new_cash"] > r["new_cash"] or q["new_build"] > r["new_build"]):
                out.append(f"{r['id']}: cheaper than {q['id']}")
    return out + [f"senseless: {t}" for t in senseless(rows, "new_cash", "new_build") if t not in old]


def fixtures(rows):
    good, old = faults(rows, senseless(rows, "old_cash", "old_build")), senseless(rows, "old_cash", "old_build")

    def bent(i, **k):       # by text, not by number: a wrong price can also end a fault
        return any(i in t for t in set(faults([{**r, **k} if r["id"] == i else r for r in rows], old)) - set(good))
    return [("Sonic Rifle MK3 at $50,000", bent("xo_sonic_rifle_mk3", new_cash=50000, new_build=60000)), ("Warden Armour for half the money", bent("warden", new_cash=12500)),
            ("Rail Rifle MK2 sells for $400,000", bent("xo_rail_rifle_mk2", new_sell=400000)), ("Plasma v2 rifle at $900,000", bent("plasma_rifle_v2", new_cash=900000, new_build=1000000))]


# ---------------------------------------------------------------- what sells too well
def patched(asset, patch, real=c.patched):
    """xo_crews.patched does not know `replace` in a list; only our own reading needs it"""
    try:
        return real(asset, patch)
    except ValueError:
        asset = json.loads(json.dumps(asset))
        for op in patch["operations"]:
            *parents, last = op["path"].strip("/").split("/")
            node = asset
            if op["op"] == "test":
                continue
            for part in parents:
                node = next(n for n in node if n.get("$t") == part[1:-1]) if part.startswith("<") else node[int(part)] if isinstance(node, list) else node[part]
            if isinstance(node, list) and op["op"] == "replace":
                node[int(last)] = op["value"]
            elif isinstance(node, list):
                node.insert(len(node) if last == "-" else int(last), op["value"]) if op["op"] == "add" else node.pop(int(last))
            elif op["op"] == "remove":
                del node[last]
            else:
                node[last] = op["value"]
        return asset


@functools.lru_cache(None)
def aircraft():
    """{aircraft type: profile}: a plane project names only the type"""
    out = {}
    for root in (c.VANILLA, c.MOD):
        for f in sorted((root / "template/strategy/aircraft/profiles/xenonaut").glob("*.json")):
            if "tutorial" not in f.stem:
                out.setdefault(c.template(f"strategy/aircraft/profiles/xenonaut/{f.name}")["XenonautAircraftType"]["$content"], f"aircraft/profiles/xenonaut/{f.stem}")
    return out


@functools.lru_cache(None)
def projects():
    """[(project, cash, [(item, n)], [(product, n, sale price, can be sold)])] of every engineering project, vanilla and ours, patches applied"""
    c.patched = patched
    ids, out = {f.stem for r in (c.VANILLA, c.MOD) for f in (r / PROJECTS).glob("*") if f.suffix in (".json", ".patch")}, []
    for i in sorted(ids):
        try:
            t = c.template(f"strategy/projects/engineering/{i}.json")
        except StopIteration:
            continue
        cash, need, made = [0.0], [], []

        def walk(o, fsm):
            if isinstance(o, dict):
                kind = o.get("$t")
                if not fsm and kind == "CashPq":
                    cash[0] += o["value"]
                elif not fsm and kind == "ItemsPq" and o.get("Consumes"):
                    need.append((o["Item"]["$content"].split("-::-")[1][:-5], float(o["Quantity"])))
                elif fsm and kind == "DeltaItemEffect":
                    made.append((o["Item"]["$content"], o["Quantity"]))
                    return
                elif fsm and kind == "ar_Template" and re.match(r"ST-::-(actor|aircraft)/", str(o.get("$content"))):
                    made.append((o["$content"], 1))
                elif fsm and kind == "StartBuildAircraftEffect":
                    made.append((f"ST-::-{aircraft()[o['AircraftType']]}.json", 1))
                for v in o.values():
                    walk(v, fsm)
            elif isinstance(o, list):
                for v in o:
                    walk(v, fsm)
        walk(t.get("Prerequisites"), False)
        walk(t.get("ProjectFSM"), True)
        goods = []
        for ref, n in dict.fromkeys(made):
            rel = ref.split("-::-")[1].removesuffix(".json")
            try:
                s = c.template(f"strategy/{rel}.json")
            except StopIteration:
                continue
            meta = (s.get("SItemMeta") or {}).get("$content") or ""
            can = rel.startswith("aircraft/") or "Sellable" in meta.split(",") and "ExcludeFromBaseStoresSell" not in meta
            goods.append((rel, n, float((s.get("SellPrice") or {}).get("$content") or 0), can))
        out.append((i, cash[0], need, goods))
    return out


def sells(rows=None):
    """[(project, build cost, sales, share, build cost and share with the table)] over the limit"""
    new = {r["id"]: {**r, **{k: float(r[k]) for k in ("new_build", "new_sell")}} for r in rows or rows_now()}
    out = []
    for i, cash, need, goods in projects():
        got = sum(n * p for _, n, p, can in goods if can and n > 0)
        build = cash + sum(n * worth(k) for k, n in need)
        mine = [new[g[0].split("/")[-1]] for g in goods if g[0].split("/")[-1] in new]
        n = next((g[1] for g in goods if mine and g[0].endswith("/" + mine[0]["id"])), 1)
        after = ((build if mine[0]["class"] == "sale price only" else mine[0]["new_build"]), mine[0]["new_sell"] * n) if mine else (build, got)
        if got > LIMIT * build or after[1] > LIMIT * after[0]:
            out.append((i, build, got, after[0], after[1]))
    return out


# ---------------------------------------------------------------- into a mod
@functools.lru_cache(None)
def stored():
    """rows of the table in use: balance/prices.csv once it is applied, the proposal before"""
    path = x.BALANCE / "prices.csv"
    with open(path if path.exists() else TABLE, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def applied():
    return (x.BALANCE / "prices.csv").exists()


def rows_now():
    return stored() if applied() else table() + sell_only()


def funding_patch(money_a_month):
    """phase 3 is an automatic project of vanilla that ends on 29 June; the effect is the one phase 2b raises the funding with"""
    if not money_a_month:
        return None
    phase = json.loads((x.VANILLA / f"{PHASE}.json").read_text(encoding="utf-8-sig"))["asset"]
    fsm = next(o for o in phase["_components"] if o["$t"] == "ProjectFSM")
    six = ["NorthAmerica", "WesternEurope", "Africa", "LatinAmerica", "SovietUnion", "AsiaPacific"]
    return {"$version": 1, "target": f"{PHASE}.json", "operations": [
        {"op": "test", "path": "/_components/<ProjectFSM>/EntryEffects/Finished/0/$t", "value": fsm["EntryEffects"]["Finished"][0]["$t"]},
        {"op": "add", "path": "/_components/<ProjectFSM>/EntryEffects/Finished/-", "value": {
            "selector": {"Targets": six, "IncludeLostRegions": False, "$t": "RegionsSe"},
            "effects": [{"ComponentType": "Xenonauts.Strategy.Components.FlatRelationsFunding", "OperationType": "Additive", "Minimum": 0.0, "MinimumRounding": "None",
                         "Value": float(round(money_a_month / len(six))), "ValueRounding": "None", "Maximum": 0.0, "MaximumRounding": "None", "$t": "DeltaRangeEffect"}],
            "$t": "AManyDelegateEffect"}}]}


def places(rows):
    """{file: [row id, project or product]}: where the prices of the rows stand"""
    by, out = {}, {}
    for i, _, _, goods in projects():
        for rel, n, _, _ in goods:
            if n > 0:
                by.setdefault(rel.split("/")[-1], []).append((i, rel))
    where = lambda rel: rel + (".json" if (c.MOD / f"{rel}.json").exists() else ".patch")  # noqa: E731
    for r in rows:
        if r["class"] == "upgrade" and (c.MOD / f"{PROJECTS}/{r['id']}.json").exists():      # turns old ones into new ones and makes nothing for the stores
            out[f"{PROJECTS}/{r['id']}.json"] = [r["id"], "project"]
            continue
        if not by.get(r["id"]):
            raise SystemExit(f"xo_prices: no project makes {r['id']}")
        for i, rel in by[r["id"]]:
            out[where(f"template/strategy/{rel}")] = [r["id"], "product"]
            if r["class"] != "sale price only":
                out[where(f"{PROJECTS}/{i}")] = [r["id"], "project"]
    return out


def differences(rows):
    """({file: its new text}, {file: [row id, kind]}) for all that is not as the table and FUNDING want it"""
    by, spots, out = {r["id"]: r for r in rows}, places(rows), {}
    for rel, (rid, kind) in spots.items():
        path = c.MOD / rel
        now = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else None
        new = x.priced(rel, now, by[rid], kind)
        if new != now:
            out[rel] = x.dump(new)
    path, new = c.MOD / f"{PHASE}.patch", funding_patch(FUNDING)
    now = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else None
    if now != new:
        out[f"{PHASE}.patch"] = x.dump(new) if new else None
    return out, {k: v for k, v in sorted(spots.items()) if k in out or (c.MOD / k).exists()}


def cmd_apply(mod="", *flags):
    if mod != "_xo_next":
        raise SystemExit("xo_prices: apply works on the staging copy, never on a frozen or live one")
    c.use(mod)
    rows = stored()
    bad = [f"{i}: sells for more than half and is not in the table: xo_prices.py propose" for i, _, _, b, g in sells(rows) if g > LIMIT * b and i not in LEAVE]
    if bad:
        raise SystemExit("\n".join(bad))
    files, spots = differences(rows)
    for rel, text in sorted(files.items()):
        print(("write " if "--write" in flags else "would write ") + f"mods/{mod}/{rel}" if text else f"no funding patch any more: mods/{mod}/{rel}")
    ours = sum(k.endswith(".json") for k in files)
    print(f"{len(files)} files differ: {ours} of ours, {len(files) - ours} patches; funding {FUNDING:,} $ a month")
    if "--write" not in flags:
        return
    for rel, text in files.items():
        path = c.MOD / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n") if text else path.unlink()
    (c.MOD / x.PRICED).write_text(json.dumps({"generator": "tools/xo_prices.py", "files": spots}, indent=1) + "\n", encoding="utf-8", newline="\n")
    if not applied():
        shutil.copyfile(TABLE, x.BALANCE / "prices.csv")
    print(f"written. Next: python tools/x2.py validate {mod}")


def cmd_verify(mod=""):
    c.use(mod)
    files, _ = differences(stored())
    for rel in sorted(files):
        print(f"ERROR {rel}: not at the table's price")
    print(f"{mod}: {len(files)} files differ from the price table and the funding")
    return bool(files) or not (c.MOD / x.PRICED).exists()


def cmd_funding(much=None):
    much = float(much if much is not None else FUNDING)
    rows = rows_now()
    print(f"{much:,.0f} $ a month from {money.START + datetime.timedelta(180):%d %B} on, $M left:")
    print(f"  weak, skips steps      {say(left('weak', rows, 1.0, much, True))}\n  average, skips steps   {say(left('mid', rows, 1.0, much, True))}"
          f"\n  average, buys all      {say(left('mid', rows, 1.0, much))}\n  strong, buys all       {say(left('strong', rows, 1.0, much))}")
    print(f"\n{PHASE}.patch:\n{x.dump(funding_patch(much))}" if much else f"\nno {PHASE}.patch")


# ---------------------------------------------------------------- commands
def left(who, rows, rich=1.0, more=0.0, skip=False):
    money.use_prices(rows, rich, more)
    try:
        return money.leaner(who) if skip else [(d, v) for d, *_, v in money.account(who)]
    finally:
        money.use_prices()


def least(rows, rich=1.0):
    """$ of extra funding a month from phase 3 on that keep the average player with the day's kit over zero; None: it comes too late for that"""
    short = [(-v, money.payments(d)) for d, v in left("mid", rows, rich, skip=True) if v < 0]
    return None if any(not n for _, n in short) else max([v / n for v, n in short] + [0.0])


def say(v):
    return ", ".join(f"{money.NAMES.get(d, d)}: {m / 1e6:+.1f}" for d, m in v)


def cmd_propose():
    if applied():
        raise SystemExit("xo_prices: the table is applied, so the old prices are gone from the mod. Edit new_cash, new_items or new_sell in balance/prices.csv; "
                         "for a new table take the mod and balance/ as they were before `apply`")
    rows = table() + sell_only()
    with open(TABLE, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for what, t in (("today", None), ("with the table", rows)):
        for rich in (1.0, 0.9, 0.8, 1.5):
            need = least(t, rich)
            print(f"\n{what}, income x {rich}\n  weak, skips steps      {say(left('weak', t, rich, skip=True))}\n  average, skips steps   {say(left('mid', t, rich, skip=True))}"
                  f"\n  average, buys all      {say(left('mid', t, rich))}\n  strong, buys all       {say(left('strong', t, rich))}"
                  f"\n  extra funding from 1 July that keeps the average player over zero: " + ("comes too late for that" if need is None else f"{need / 1e6:.2f}M a month"))
        money.use_prices(t)
        print("  the rest of the strong player's list: " + ", ".join(f"{money.NAMES.get(d, d)}: {sum(v for _, v in money.whole_list(d)) / 1e6:.1f}M" for d in money.CHECKPOINTS))
        money.use_prices()


def cmd_sells():
    kinds = {k: sum(any(g[0].startswith(k) for g in p[3]) for p in projects()) for k in ("item/weapon", "item/armour", "item/ammo", "item/aircraft_equipment", "actor/", "aircraft/")}
    print(f"{len(projects())} engineering projects; they make: " + ", ".join(f"{k} {n}" for k, n in kinds.items()))
    print("make nothing that lands in the stores: " + ", ".join(p[0] for p in projects() if not p[3]) + "\n")
    for i, b, g, b2, g2 in sells():
        print(f"{i:44} build {b / 1000:7.0f}k sells {g / 1000:7.0f}k {g / b if b else 9:5.0%}   with the table {b2 / 1000:7.0f}k {g2 / 1000:7.0f}k {g2 / b2 if b2 else 9:5.0%} {('left: ' + LEAVE[i] if i in LEAVE else 'STILL TOO MUCH') if g2 > LIMIT * b2 else ''}")


def cmd_check():
    rows = [{**r, **{k: float(r[k]) for k in FIELDS if k == "day" or k[4:] in ("cash", "build", "sell")}} for r in rows_now()]
    old = senseless(rows, "old_cash", "old_build")
    bad = faults(rows, old)
    print("vanilla items senseless today already: " + ("; ".join(old) or "none"))
    print("and with the table: " + ("; ".join(senseless(rows, "new_cash", "new_build")) or "none"))
    bad += [f"{i}: sells for more than half" for i, _, _, b, g in sells() if g > LIMIT * b and i not in LEAVE]
    for t in bad:
        print("ERROR " + t)
    for name, ok in fixtures(rows):
        bad += [] if ok else [name]
        print(f"{'ok   ' if ok else 'ERROR'} fixture: {name}: {'rejected' if ok else 'NOT rejected'}")
    print(f"{len(rows)} items, {len(bad)} errors")
    return bool(bad)


if __name__ == "__main__":
    todo = {"propose": cmd_propose, "sells": cmd_sells, "check": cmd_check, "funding": cmd_funding, "apply": cmd_apply, "verify": cmd_verify}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    sys.exit(__doc__ if not todo else 1 if todo(*sys.argv[2:]) else 0)
