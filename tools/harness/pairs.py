"""Old against new from FIGHT lines: python tools/harness/pairs.py <profile>... ; names in the scripts are <mission>.<anything>.<off|on>.<seed>."""
import re, sys
P = {}
for h in sys.argv[1:]:
    for l in open(f'tools/harness/player_xo_{h}.log', encoding='utf-8', errors='replace'):
        m = re.search(r'FIGHT (\w+)\.(?:[\w]+\.)*(off|on)\.(\d) (.*)', l)
        if m:
            d = {k: float(v) for k, v in re.findall(r'(\w+)=([\d.]+)', m[4])}
            P.setdefault((m[1], m[2], m[3], h), {})  # by run too: the same names in two runs are different fights
            P[(m[1], m[2], m[3], h)][int(d['rounds'])] = d
at = lambda v, r: v[min(r, max(v))]
for mis in dict.fromkeys(k[0] for k in P):
    for o in ('off', 'on'):
        g = [v for k, v in P.items() if k[0] == mis and k[1] == o]
        row = lambda key, r: [int(at(v, r)[key]) for v in g]
        print(f"{mis:8}{o:4} shots r1 {row('shots',1)} r1-4 {sum(row('shots',4))} r2-5 {sum(row('shots',5))-sum(row('shots',1))} | our men r1 {row('menleft',1)} r4 {row('menleft',4)} of {row('men',1)} | theirs r1 {row('aliensleft',1)} end {row('aliensleft',99)} of {row('aliens',1)}, dead without an attack {row('mute',99)} | together r4 {row('together',4)} | rounds {[max(v) for v in g]}")
