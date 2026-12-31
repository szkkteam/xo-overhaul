"""Soldiers in a save (read only): medals, chosen abilities, kills, stats, what they carry.
python tools/x2_soldiers.py <save.json> [--raw]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__)); import x2_save
sys.setrecursionlimit(100000)


def entities(world):
    names = {v: k for k, v in world["ComponentIDs"].items()}; out = {}
    for i, m in enumerate(world["ComponentMatrix"]):
        n = names.get(i, "").split(".")[-1]
        for gaps, val in zip(m["ComponentIndicesV2"], m["ComponentAliases"]):
            at = 0
            for g in gaps: at += g; out.setdefault(at, {})[n] = val
    return out


if __name__ == "__main__":
    head, world = x2_save.load(sys.argv[1]); ents = entities(world); raw = "--raw" in sys.argv
    print(head["name"], [(p["DisplayName"], p["Version"]) for p in head["activeContentPacks"]])
    men = sorted(i for i, e in ents.items() if "ProgressHistoryComponent" in e)
    for n, i in enumerate(men):
        e = ents[i]; h = e.get("HistoryComponent") or {}
        val = lambda k: (e.get(k) or {}).get("_val") if isinstance(e.get(k), dict) else e.get(k)
        print(f"\n#{i} {e.get('NameComponent')} | {e.get('Rank')} | {e.get('RoleNameComponent')} | HP {val('HitPoints')}/{val('UnmodifiedHitPoints')}")
        print("  medals", [x["$type"].split(".")[-1] for x in e.get("MedalsComponent") or [] if isinstance(x, dict)])
        print("  notes ", {k: v for k, v in h.items() if k.startswith("xo.") and not k.startswith("xo.broke")})
        print("  record", {k: v for k, v in h.items() if k in ("TotalMissionCount", "TotalKillCount", "BestKillCount", "TotalDamageTaken", "MissionKillCount", "MissionDamageTaken")})
        if raw: print("  keys  ", {k: str(v)[:120] for k, v in e.items()})
