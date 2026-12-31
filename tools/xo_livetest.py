#!/usr/bin/env python3
"""Write the game-test scripts of question A7 (docs/live-tests.md) for one mod: every research and engineering project of ours, in an order
that respects its gates, each started through the base's real queue, finished, and its reward counted.

  python tools/xo_livetest.py _xo_next          # writes tools/harness/scripts/a7_1_projects.txt and a7_2_days.txt
  python tools/xo_livetest.py _xo_next --stats  # only counts
  python tools/xo_livetest.py _xo_next --texts  # writes f5_research.txt: our longest research texts, seen in the list as a player sees them
  python tools/xo_livetest.py --campaign          # writes f2_days.txt: 300 days as one run of the model in tools/xo_tree.py plays them

The order comes from the mod's own project files, not from balance/tech_tree.csv. The script's stock is simulated here, so an item is given
only when a gate or a price asks for it, and a gate is checked as "locked" before its item arrives. Vanilla projects are finished by force.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VANILLA = ROOT / "reference" / "vanilla"
OUT = ROOT / "tools" / "harness" / "scripts"
P = "template/strategy/projects"
DAYS = 200


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))["asset"]


def comps(a):
    c = a.get("_components") or []
    return {x.get("$t"): x for x in (c.get("$content", []) if isinstance(c, dict) else c)}


def rel(ref):
    """'ST-::-item/alloys.json' -> 'item/alloys'."""
    return ref["$content"].split("::-")[-1].removesuffix(".json")


class Script:
    def __init__(self, mod):
        self.mod = ROOT / "mods" / mod
        self.ours = {}
        for kind in ("research", "engineering"):
            for p in sorted((self.mod / P / kind).glob("xo_*.json")):
                self.ours[f"{kind}/{p.stem}"] = load(p)
        stems = [p for r in (VANILLA, self.mod) for p in (r / "template/strategy/item").rglob("*.json")]
        self.items = {p.relative_to(p.parents[len(p.parts) - p.parts.index("item") - 1]).with_suffix("").as_posix() for p in stems}
        self.stem_count = Counter(i.split("/")[-1] for i in self.items)
        self.done, self.store, self.lines, self.forced = set(), Counter(), [], []
        self.stats = Counter()
        self.seen = {"alenium"}  # a gate with Quantity 0 stays open once the item was in the stores, also when all of it is used up

    # --- names -----------------------------------------------------------------------------------------------------------------------
    def item(self, path):
        assert path in self.items, f"no such item: {path}"
        s = path.split("/")[-1]
        return s if self.stem_count[s] == 1 else rf"^{path}(\.|$)"  # weapon and ammo share a name: a pattern over the path instead

    def auto(self, pid):
        return "autocomplete" in (self.ours[pid].get("Parent") or {}).get("$content", "")

    # --- gates ----------------------------------------------------------------------------------------------------------------------
    @staticmethod
    def parts(pq):
        t = pq["$t"]
        if t == "CustomMessagePq":
            return "All", [pq["Prerequisite"]]
        if t == "LogicPq":
            return pq["Operator"], pq["Children"]
        if t == "ADelegatePq":
            return pq["Operator"], pq["prerequisites"]
        return None

    def holds(self, pq):
        g = self.parts(pq)
        if g:
            r = [self.holds(k) for k in g[1]]
            return {"All": all(r), "Any": any(r), "None": not any(r)}[g[0]]
        if pq["$t"] == "ProjectPq":
            return rel(pq["Project"]).removeprefix("projects/") in self.done
        if pq["$t"] in ("AggregateItemsPq", "ItemsPq"):
            i = rel(pq["Item"])
            return i in self.store and self.store[i] >= max(1, pq["Quantity"])
        assert pq["$t"] in ("CashPq", "AManyDelegatePq", "HasEmptyHangarPq"), pq["$t"]
        return True

    def plan(self, pq):
        """What to do so that it holds: [(verb, id, n)], or None when one of our own projects has to come first."""
        if self.holds(pq):
            return []
        g = self.parts(pq)
        if g:
            if g[0] == "None":
                return None
            ways = [self.plan(k) for k in g[1]]
            if g[0] == "All":
                return None if None in ways else [x for w in ways for x in w]
            ways = [w for w in ways if w is not None]
            return min(ways, key=len) if ways else None
        if pq["$t"] == "ProjectPq":
            p = rel(pq["Project"]).removeprefix("projects/")
            return None if p in self.ours else [("force", p, 1)]
        i = rel(pq["Item"])
        return [("give", i, max(1, pq["Quantity"]) - self.store.get(i, 0))]

    def gates(self, pid, variant):
        return [p for p in comps(self.ours[pid]).get("Prerequisites", {}).get("$content", []) if p.get("Variant") == variant]

    # --- script ---------------------------------------------------------------------------------------------------------------------
    def w(self, line, kind=None):
        self.lines.append(line)
        self.stats[kind or line.split()[0]] += 1

    def act(self, verb, x, n):
        if verb == "force":
            if x in self.done:
                return
            assert (VANILLA / P / f"{x}.json").exists(), x
            self.w(f"cmd project.force {x}")
            self.done.add(x)
            self.forced.append(x)
        else:
            self.w(f"cmd give {self.item(x)} {n:g}")
            self.store[x] += n
            self.seen.add(x)

    def effects(self, pid):
        fsm = comps(self.ours[pid]).get("ProjectFSM", {}).get("EntryEffects") or {}
        out = []

        def walk(e, sel):
            if "effects" in e:
                for k in e["effects"]:
                    walk(k, e.get("selector", {}))
            elif e["$t"] == "BinaryArgsDelegateEffect":
                out.append((e["Effect"], sel))
            else:
                out.append((e, sel))
        for e in fsm.get("Finished") or []:
            walk(e, {})
        return out

    def watched(self, pid):
        """[(what to measure, by how much it has to grow)] for effects that are no item."""
        out = []
        for e, sel in self.effects(pid):
            if e["$t"] == "DeltaSpeciesDamageModifiersEffect":
                out.append((f"damage {e['Species']}", e["Value"]))
            elif e["$t"] == "DeltaRangeEffect":
                c = e["ComponentType"].split(".")[-1]
                out.append((("region " if sel.get("$t") == "RegionsSe" else "player ") + c, e["Value"]))
            elif e["$t"] == "EntityModifierEffect":
                out.append(("var " + rel(sel["Target"]).split("/")[-1], e["Modifier"]["Value"]))
        return out

    def riders(self, pid, acts, left):
        """Projects without lab time that finish by themselves along the way, because pid or its items open them."""
        keep = self.done, self.store
        self.done, self.store = set(self.done), Counter(self.store)
        out, new = [], [pid]
        for verb, x, n in acts:
            if verb == "force":
                self.done.add(x)
            else:
                self.store[x] += n
        while new:
            for x in new:
                self.done.add(x)
                for e, _ in self.effects(x):
                    if e["$t"] == "DeltaItemEffect" and float(e["Quantity"]) > 0:
                        self.store[rel(e["Item"])] += min(1e9, float(e["Quantity"]))
            new = [p for p in left if p not in self.done and self.auto(p) and all(self.holds(g) for g in self.gates(p, "Unlocks"))]
            out += new
        self.done, self.store = keep
        return out

    def project(self, pid, left, avoid):
        """One project from start to reward: the projects finished, [] when it cannot open yet or would finish one of `avoid`."""
        unlock = [self.plan(p) for p in self.gates(pid, "Unlocks")]
        if None in unlock:
            return []
        unlock = [x for u in unlock for x in u]
        fx = [e for e, _ in self.effects(pid)]
        cost = [x for p in self.gates(pid, "Cost") for x in self.plan(p) or []] if not self.auto(pid) else []
        riders = self.riders(pid, unlock + cost, left)
        if avoid & {pid, *riders}:
            return []
        self.w(f"# {pid}", "comment")
        for name in dict.fromkeys(n for p in [pid, *riders] for n, _ in self.watched(p)):
            self.w(f"cmd remember {name}")
        for x in [u for u in unlock if u[0] == "force"]:
            self.act(*x)
        gives = list(dict.fromkeys(u for u in unlock if u[0] == "give"))
        if gives and not self.seen & {x for p in self.gates(pid, "Unlocks") for x in self.gate_items(p)}:
            self.w(f"assert project? {pid} locked", "locked before its item")
        for x in gives:
            self.act(*x)
        up = [(rel(e["From"]), rel(e["To"])) for e in fx if e["$t"] == "UpgradeItemsEffect"][:1]
        for a, b in up:
            self.act("give", a, 1)
        if self.auto(pid):
            self.w("wait 0.5")  # the effects come a moment after the state "done"
        else:
            for p in self.gates(pid, "Cost"):
                for x in self.plan(p):
                    self.act(*x)
            if any(e["$t"] == "FinishBuildAircraftEffect" for e in fx):
                self.w("cmd hangar 1")
            for i, n in self.costs(pid):
                self.store[i] -= n
                if self.store[i] <= 0:
                    del self.store[i]
            for line in ("wait 0.1", f"cmd project.start {pid}", "wait 0.1", "cmd research", "wait 0.2"):
                self.w(line)
        for a, b in up:
            self.store[b] += self.store.pop(a)
            self.w(f"assert store? {self.item(b)} >= 1", "item reward")
        for p in [pid, *riders]:
            self.reward(p)
        return [pid, *riders]

    def reward(self, pid):
        self.w(f"assert project? {pid} done", "finished")
        self.done.add(pid)
        for name, v in self.watched(pid):
            self.w(f"assert grew? {name} >= {v * 0.99:g}", "effect")
        got = Counter()
        for e, _ in self.effects(pid):
            if e["$t"] == "DeltaItemEffect":
                got[rel(e["Item"])] += min(1e9, float(e["Quantity"]))
            elif e["$t"] == "FinishBuildAircraftEffect":
                kind = re.search(r'"AircraftType": "([^"]+)"', json.dumps(self.ours[pid])).group(1)
                self.w(f'assert own? "^{kind}$" >= 1', "machine reward")
            elif "TemplateRef" in e:
                self.w(f"assert own? {rel(e['TemplateRef'])}$ >= 1", "machine reward")
            else:
                assert e["$t"] in ("AddItemToGeoBaseRequisitionEffect", "DeltaSpeciesDamageModifiersEffect", "DeltaRangeEffect",
                                   "EntityModifierEffect", "UpgradeItemsEffect"), (pid, e["$t"])
        for i, q in got.items():
            self.store[i] += q
            self.seen.add(i)
            if self.store[i] <= 0:
                del self.store[i]
                continue
            self.w(f"assert store? {self.item(i)} >= {min(self.store[i], 1e6):g}", "item reward")

    def gate_items(self, pq):
        g = self.parts(pq)
        return {i for k in g[1] for i in self.gate_items(k)} if g else {rel(pq["Item"])} if "Item" in pq else set()

    def costs(self, pid):
        out = []

        def walk(p):
            if p["$t"] == "ItemsPq" and p.get("Consumes"):
                out.append((rel(p["Item"]), p["Quantity"]))
            g = self.parts(p)
            for k in g[1] if g else ():
                walk(k)
        for p in self.gates(pid, "Cost"):
            walk(p)
        return out

    def hidden_by(self, pid):
        """Projects that hide this one when they are finished."""
        out = set()

        def walk(p, under):
            g = self.parts(p)
            if g:
                for k in g[1]:
                    walk(k, under or g[0] == "None")
            elif under and p["$t"] == "ProjectPq":
                out.add(rel(p["Project"]).removeprefix("projects/"))
        for p in self.gates(pid, "Unlocks"):
            walk(p, False)
        return out

    def run(self):
        total = len(self.ours)
        blocked = [p for p in self.ours if "BlockPq" in json.dumps(self.ours[p]["_components"])]    # taken out of play, kept for old saves
        for p in blocked:
            del self.ours[p]
        left = list(self.ours)
        hides = {p: self.hidden_by(p) for p in left}
        start = [p for p in left if all(self.holds(g) for g in self.gates(p, "Unlocks"))]
        res = [p for p in left if p.startswith("research/")]
        assert not start, start
        self.w("assert projects? /xo_ open == 0")
        self.w(f"assert projects? /xo_ any == {total}")
        for p in blocked:
            self.w(f"assert project? {p} locked")
        n = 0
        while left:
            moved = False
            # what a research project opens is built at once, before a later one can hide it
            # and what hides another one waits for it
            waits = {h for p in left for h in hides[p]}
            order = sorted(left, key=lambda p: (p.startswith("research/"), res.index(p) if p in res else 0))
            for pid, avoid in [(p, waits) for p in order] + [(p, set()) for p in order]:
                got = self.project(pid, [p for p in left if p != pid], avoid)
                if got:
                    left = [p for p in left if p not in got]
                    old, n, moved = n, n + len(got), True
                    if old // 10 < n // 10:
                        self.w("wait strategy 120")
                    if old // 40 < n // 40:
                        self.w("cmd cash 20000000")
                        self.w(f"log {n} of {n + len(left)} projects")
                    break  # what it opened comes next, before something later can hide it
            if not moved:
                break
        self.w("wait strategy 180")
        self.w(f"assert projects? /xo_ done == {len(self.ours) - len(left)}")
        return left


MOD = ROOT / "mods/_xo_next"  # only asked which items exist


def campaign(until=300, seed=1, step=10):
    """The lab, the finds and the dates of one simulated campaign, played in the real game: every 10 days the things that turned up go into
    the stores and the projects that were finished are finished. A project the game still has locked is a warning: model and game differ."""
    sys.path.insert(0, str(ROOT / "tools"))
    import random
    import xo_tree
    tree = xo_tree.Tree()
    ids = xo_tree.campaign_ids(tree, 9)
    away = random.Random(seed).choice(["psyon", "sebillian", "wraith"])  # the same dice as in simulate()
    day_of = {t: d + (random.Random(f"{seed} {t}").randint(0, 30) if d > 0 else 0) + (60 if away in t else 0) for t, (d, _) in tree.days.items()}
    out = ["# 300 days of campaign as a player has them: no exception, a late save loads, the research list on day 150 and 300",
           "# written by tools/xo_livetest.py --campaign, do not edit", "# needs: strategy", "policy missions autoresolve", "cmd nogameover", "cmd cash 50000000"]
    before, had = set(), set()
    for d in range(step, until + 1, step):
        out += [f"days {step}", "assert exceptions? == 0", "cmd nogameover", "cmd regions.hold", "cmd cash 3000000"]
        things = sorted(t for t, x in day_of.items() if x <= d and t not in had and any((r / "template/strategy" / f"{t}.json").exists() for r in (MOD, VANILLA)))
        had |= set(things)
        for i in range(0, len(things), 12):
            out.append("cmd evidence " + " ".join(things[i:i + 12]))
        if things:
            out.append("wait 1")
        done = xo_tree.simulate(tree, ids, seed, d + 1)[2]
        todo, ready = [k for k in ids if k in done - before and tree.points[k] > 0], set(before)

        def instant(ready):  # projects without points: the game finishes them by itself, a moment after their gates open
            while new := {k for k in done - ready if tree.points[k] == 0 and opened(tree.formula[k], ready, day_of, d)}:
                ready |= new

        instant(ready)
        while todo:  # in an order that respects the gates, one line per wave, so that the game can unlock the next
            wave = [k for k in todo if opened(tree.formula[k], ready, day_of, d)] or todo
            for i in range(0, len(wave), 8):
                out.append("cmd project.play " + " ".join("research/" + k for k in wave[i:i + 8]))
            out.append("wait 1")
            ready |= set(wave)
            instant(ready)
            todo = [k for k in todo if k not in wave]
        before = done
        if d % 50 == 0:
            out += ["cmd projects.finish engineering/ 6", "cmd where"]
        if d == 100:
            out += ["save f2_mid", "load f2_mid", "wait strategy 60", "assert strategy?", "policy missions autoresolve"]
        if d % 150 == 0:
            out += ["cmd clock stop", "wait strategy 180", "wait 3", "wait strategy 180", "cmd screen ResearchQueue", "wait 2", f"shot research_day_{d}", "cmd screen EngineeringQueue", "wait 2",
                    f"shot workshop_day_{d}", "cmd screen GeoscapeMain", "wait 2", "cmd clock go"]
    out += ["save f2_late", "load f2_late", "wait strategy 60", "assert strategy?", "assert nofail?"]
    (OUT / "f2_days.txt").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote f2_days.txt: {len(out)} lines, {len(had)} things, {sum(tree.points[k] > 0 for k in before)} projects by day {until}, {away} late")
    return 0


def opened(f, done, day_of, day):
    kind = f[0]
    if kind in ("and", "or"):
        return (all if kind == "and" else any)(opened(x, done, day_of, day) for x in f[1])
    return f[1] in done if kind == "proj" else day >= day_of.get(f[1], 9999) if kind == "item" else day >= f[1] if kind == "day" else kind == "true"


HEAD = "# written by tools/xo_livetest.py, do not edit; run it again after a change of the mod\n"


def texts(mod, n=6):
    """f5_research.txt: the n longest texts of ours that ever stand in the research list, and one vanilla text for scale. What comes before a project
    is forced, its own gate opens by itself. A project that finishes without lab time never stands in the list."""
    s = Script(mod)
    van = "research/weapon_lasers"
    s.ours[van] = load(VANILLA / P / f"{van}.json")
    size = lambda p: len(str(comps(s.ours[p]).get("Description", {}).get("$content", "")))
    mine = [p for p in s.ours if p.startswith("research/") and p != van and not s.auto(p)]
    want, out, given, forced = sorted(mine, key=size, reverse=True)[:n], [], set(), set()

    def needs(pq):
        """(projects, items) that make the gate hold; of an Any the way with the fewest projects."""
        g = s.parts(pq)
        if g:
            ways = [needs(k) for k in g[1]]
            assert g[0] in ("All", "Any"), g[0]
            if g[0] == "All":
                return [p for w in ways for p in w[0]], [i for w in ways for i in w[1]]
            return min(ways, key=lambda w: (len([p for p in w[0] if p not in forced]), len([i for i in w[1] if i not in given])))
        if pq["$t"] == "ProjectPq":
            return [rel(pq["Project"]).removeprefix("projects/")], []
        assert pq["$t"] in ("AggregateItemsPq", "ItemsPq"), pq["$t"]
        return [], [rel(pq["Item"])]

    def ready(p):
        for gate in s.gates(p, "Unlocks"):
            ps, items = needs(gate)
            for q in ps:
                force(q)
            for i in items:
                if i not in given:
                    given.add(i)
                    out.append(f"cmd give {s.item(i)} 1")

    def force(p):
        if p in forced:
            return
        if p in want or p == van:
            show(p)
        elif p in s.ours:
            ready(p)
        forced.add(p)
        out.append(f"cmd project.force {p}")

    shown = []

    def show(p):
        if p in shown:
            return
        shown.append(p)
        out.append(f"section {p.split('/')[-1]}")
        ready(p)
        f = p.split("/")[-1]
        out.extend(["wait 1", "wait strategy 60", f"assert project? {p} open", "cmd screen ResearchQueue", "wait 2", f"cmd project.pick {p}", "wait 1",
                    f"assert project.seen? {p}", f"shot {f} new", "cmd screen GeoscapeMain", "wait 1"])

    for p in [van, *want]:
        show(p)
    head = ["# Our longest research texts where the player reads them: in the row of the list. Each project is really on offer; the picture must show its whole text.",
            "# The first one is vanilla, for scale. Fails when the text is hidden, cut or covered, and when a picture repeats an earlier one. Needs next8 or newer.",
            f"# written by tools/xo_livetest.py --texts from {mod}, do not edit", "# needs: strategy", "cmd nogameover"]
    name = OUT / "f5_research.txt"
    tips = [s for i, shot in (("xo_serum_eternal_flesh", "tip_serum"), ("xo_hunter_composite", "tip_plates"), ("xo_mind_shield_mk2", "tip_mind_shield"))
            for s in (f"cmd give {i} 1", "wait 0.5", f"cmd tip {i}", "wait 3", "assert tip.seen?", f"shot {shot} new", "cmd tip off")]
    name.write_text("\n".join([*head, *out, "section tooltip", "# what hovering shows in the workshop (serum) and in the armoury (all but the serum); until 10p these had no text or only Placeholder",
                               *tips, "assert exceptions? == 0", "assert nofail?", "quit"]) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {name}, {len(out)} lines, {len(forced)} projects forced:", ", ".join(f"{p.split('/')[-1]} {size(p)}" for p in shown))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mod", nargs="?")
    ap.add_argument("--campaign", action="store_true", help="write f2_days.txt")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--texts", action="store_true", help="write f5_research.txt")
    a = ap.parse_args()
    if a.campaign:
        return campaign()
    if not a.mod:
        ap.error("which mod?")
    if a.texts:
        return texts(a.mod)
    s = Script(a.mod)
    left = s.run()
    r = sum(p.startswith("research/") for p in s.ours)
    print(f"{a.mod}: {r} research and {len(s.ours) - r} engineering projects, {len(left)} without a way: {left}")
    print(f"{len(s.lines)} steps:", ", ".join(f"{k} {v}" for k, v in s.stats.most_common()))
    print(f"{len(s.forced)} vanilla projects by force: {', '.join(s.forced)}")
    if a.stats:
        return 1 if left else 0
    one = [f"# A7: can every one of our {r} research and {len(s.ours) - r} engineering projects be opened by its gates, paid, finished, and does its reward arrive?",
           HEAD.strip(), "# needs: strategy", "cmd mods", "cmd cash 200000000", "cmd hire engineer 5", "cmd hire scientist 5",
           "# pictures and texts first: if the game cannot open a file, everything below is an echo",
           "assert projects.art? /xo_", "assert items.art? /xo_", *s.lines, "shot geoscape", "assert nofail?", "quit"]
    two = [f"# A7: do {DAYS} days of campaign run without an exception, with our crews, phases and modules, and does a late save load?", HEAD.strip(),
           "# needs: strategy", "cmd mods", "policy missions autoresolve", "cmd nogameover", "cmd cash 50000000"]
    for d in range(20, DAYS + 1, 20):
        two += ["days 20", "assert exceptions? == 0", "cmd regions.hold", "cmd where", "cmd cash 5000000"]
        if d == DAYS // 2:
            two += ["save a7_mid", "load a7_mid", "wait strategy", "assert strategy?", "policy missions autoresolve"]
    two += ["shot day200", "assert nofail?", "quit"]
    for name, lines in (("a7_1_projects", one), ("a7_2_days", two)):
        (OUT / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        print(f"wrote {OUT / name}.txt, {len(lines)} lines")
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main())
