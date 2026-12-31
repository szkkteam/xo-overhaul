"""Rounds of the fights in player logs, one table per section: python tools/harness/fights.py LOG [LOG ...]   (scripts with xo_fight, `cmd hits on` and the TURN lines; docs/tools.md, Test harness)
men, al. = left after the round; dmg = on our men (HITS); atk = attacks of the aliens; turn = alien turn at normal speed; wait = the player's wait with hidden moves at x3; plan = planning ms; in = aliens in the ship"""
import re, sys
for path in sys.argv[1:]:
    cur, sec = None, []
    for l in open(path, encoding="utf-8", errors="replace"):
        if m := re.search(r"test: FIGHT (\S+) rounds=(\d+) men=(\d+) menleft=(\d+) aliens=(\d+) aliensleft=(\d+)", l):
            if not sec or sec[-1][0] != m[1]: sec.append((m[1], m[3], m[5], []))
            cur = dict(r=int(m[2]), men=int(m[4]), al=int(m[6]), dmg=0.0, hurt=0, atk=0, turn=0.0, wait=0.0, plan=0.0, inn=""); sec[-1][3].append(cur)
        if cur is None: continue
        if m := re.search(r"planning ([\d.]+) ms", l): cur["plan"] = float(m[1])
        if m := re.search(r"HITS INFO by shots and blows .*?damage (-?\d+), on (\d+) men; by explosions .*?damage (-?\d+)", l):
            cur["dmg"], cur["hurt"] = int(m[1]) + int(m[3]), int(m[2])
        if m := re.search(r"TURN INFO aliens in the UFO .*? before, (\d+) of", l): cur["inn"] = m[1]
        if m := re.search(r"TURN INFO alien ([\d.]+)s: .*? (\d+) attacks,.*on screen ([\d.]+)s, hidden ([\d.]+)s", l):
            cur["turn"], cur["atk"], cur["wait"] = float(m[1]), int(m[2]), float(m[3]) + float(m[4]) / 3; cur = None
    for name, men, al, rows in sec:
        print(f"\n{name}: {men} men, {al} aliens at the start\n  r  men  al.   dmg hurt atk   turn   wait   plan  in")
        for x in rows: print(f"{x['r']:>3} {x['men']:>4} {x['al']:>4} {x['dmg']:>5.0f} {x['hurt']:>4} {x['atk']:>3} {x['turn']:>6.1f} {x['wait']:>6.1f} {x['plan']:>6.1f} {x['inn']:>3}")
        n = len(rows)
        for a, b in ((1, 6), (7, 12)):
            t = [x for x in rows if a <= x["r"] <= b]
            if t: print(f"  {a}-{min(b, n)}: damage {sum(x['dmg'] for x in t):.0f}, attacks {sum(x['atk'] for x in t)}, turn {sum(x['turn'] for x in t)/len(t):.0f} s, wait {sum(x['wait'] for x in t)/len(t):.0f} s, planning at most {max(x['plan'] for x in t):.0f} ms")
