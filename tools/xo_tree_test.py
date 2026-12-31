"""Break one thing at a time in memory and see that `xo_tree.py check` reports it (about two minutes). Reads the repo, writes nothing."""
import contextlib, copy, io
import xo_tree as x

base = x.rows()
x.report_sim = lambda *a: ([], {k: 1.0 for k in x.HEADLINES.values()})
real_open = x.report_open
x.report_open = lambda *a: {60: 0}
LASER = "xo_laser_tech_ultimate: grant weapon"
C = "item/corpse/"


def run(change):
    rs = copy.deepcopy(base)
    by = {r["id"]: r for r in rs}
    change(by, rs)
    x.rows = lambda *a: copy.deepcopy(rs)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = x.check()
    return code, [l for l in out.getvalue().splitlines() if l.startswith("ERROR") and LASER not in l]


def s(i, k, v):
    return lambda by, rs: by[i].__setitem__(k, v)


cases = [
    ("clean table", lambda by, rs: None, None),
    ("cycle", s("xo_division_tech", "science", "xo_division_tech_ultimate"), "cycle"),
    ("cap", s("xo_rail_tech", "points", 9500), "the cap for mk1"),
    ("mk2 costs lab time", s("xo_rail_tech_advanced", "points", 100), "the cap for mk2"),
    ("empty project in the last slice", s("xo_mech_ursa_full", "grants", ""), "empty project in slice 9"),
    ("blocked vanilla prerequisite", s("xo_alloy_hardening", "science", "abstract_alien_alloy_fabrication"), "unreachable"),
    ("single route", s("xo_salvage_protocol", "evidence", "item/datacore_mimic"), "only one route"),
    ("unknown project", s("xo_salvage_protocol", "science", "no_such_project"), "unknown project"),
    ("unknown item", s("xo_salvage_protocol", "evidence", "item/nope|item/datacore_mimic"), "does not exist"),
    ("item nobody drops", s("xo_brood_study", "evidence", C + "corpse_reaper_alpha|" + C + "corpse_reaper"), "no vanilla mission"),
    ("evidence too late", s("xo_salvage_protocol", "evidence", "item/datacore_cruiser|item/datacore_abductor"), "not obtainable by day 87"),
    ("MK2 without officer", s("xo_mag_tech_advanced", "expert", ""), "needs an expert gate"),
    ("MK3 with officers only", s("xo_rail_tech_ultimate", "expert", "xo_int_officer_psyon|xo_int_officer_wraith"), "leaders only"),
    ("later slice needed", s("xo_salvage_protocol", "science", "xo_mag_tech"), "of slice 3"),
    ("planned grant in slice 1", s("xo_salvage_protocol", "grants", "planned:something"), "may not promise"),
    ("empty project in slice 2", s("xo_alenium_handling", "grants", ""), "empty project in slice 2"),
    ("promise in slice 2", s("xo_alenium_handling", "grants", "item:item/alenium:10;planned:more"), "may not promise"),
    ("instant without its master", s("xo_alenium_handling", "points", 0), "autocomplete"),
    ("points on an instant master", s("xo_chieftain_study", "points", 5000), "autocomplete"),
    ("slice 2 gate on slice 3", s("xo_armour_fox", "science", "xo_toxin_samples"), "of slice 3"),
    ("bad species", s("xo_salvage_protocol", "grants", "damage:goblin:0.1"), "no such species"),
    ("duplicate id", lambda by, rs: rs.append(copy.deepcopy(rs[0])), "duplicate id"),
    ("missed capture", s("xo_liaison", "science", "xo_int_cleaner_command;xo_terror_afteraction"), "closes for good"),
    ("missed capture, further down", s("xo_liaison", "expert", "xo_int_cleaner_command"), "xo_fs_heavy_battery: closes for good"),
    ("one-off mission loot", s("xo_salvage_protocol", "evidence", "item/objective_cleaner_data|item/objective_cleaner_supplies"), "closes for good"),
    ("vanilla depends on ours", None, "depends on"),
]
bad = 0
for name, change, want in cases:
    if change is None:
        keep = x.parse_pq
        v = x.vanilla_projects()
        old = v["plot_uoo_2"]["formula"] if "plot_uoo_2" in v else None
        key = "plot_uoo_2" if old else next(k for k in v if v[k]["folder"] == "phases")
        old = v[key]["formula"]
        v[key]["formula"] = ("and", [old, ("proj", "xo_salvage_protocol")])
        code, errs = run(lambda by, rs: None)
        v[key]["formula"] = old
    else:
        code, errs = run(change)
    ok = not errs if want is None else any(want in e for e in errs)
    bad += not ok
    print("ok  " if ok else "FAIL", name, "|", len(errs), "errors", "|", next((e for e in errs if want and want in e), "")[:120])
# verify: one word changed in a description of the table, in the plain column and in `later`, must show as a different file
import argparse
for i, k in (("xo_liaison", "description"), ("xo_apc_mastiff", "description")):
    rs = copy.deepcopy(base)
    next(r for r in rs if r["id"] == i)[k] += " Changed."
    out = io.StringIO()
    x.rows = lambda *a: copy.deepcopy(rs)
    with contextlib.redirect_stdout(out):
        code = x.cmd_verify(argparse.Namespace(mod=x.WORK_MOD, slice=9))
    x.rows = lambda *a: copy.deepcopy(base)
    ok = code == 1 and f"DIFFERS {x.RESEARCH}/{i}.json" in out.getvalue()
    bad += not ok
    print("ok  " if ok else "FAIL", f"verify sees a changed {k} of {i}")
print("missed:", bad)
raise SystemExit(1 if bad else 0)
