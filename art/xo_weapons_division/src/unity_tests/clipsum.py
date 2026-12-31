import csv,sys,collections as C
def grp(r):
    r=r.replace('Bip001 ','')
    if r.startswith('R Hand') or r.startswith('R Finger'): return 'Rhand'
    if r.startswith('L Hand') or r.startswith('L Finger'): return 'Lhand'
    if r.startswith('R ') and any(k in r for k in('Fore','Upper','Clav')): return 'Rarm'
    if r.startswith('L ') and any(k in r for k in('Fore','Upper','Clav')): return 'Larm'
    if any(k in r for k in('Thigh','Calf','Foot','Toe')): return 'legs'
    if 'Head' in r or 'Neck' in r: return 'head'
    return 'torso'
def mode(c): return 'fire' if c in('aim','shoot','startshoot','endshoot') else 'crouch' if c.startswith('lowcov') else 'move' if c.startswith('run') else 'idle'
d=C.defaultdict(lambda:(0,'',''));n=C.Counter()
for r in csv.DictReader(open(sys.argv[1])):
    k=(r['gun'],r['body'].split('^')[0],mode(r['clip']),grp(r['region'])); v=float(r['depth_cm'])
    if v>d[k][0]: d[k]=(v,r['clip'],r['t'])
gs=list(dict.fromkeys(r['gun'] for r in csv.DictReader(open(sys.argv[1])))); bs=list(dict.fromkeys(k[1] for k in d)); G=['Rhand','Lhand','Rarm','Larm','torso','head','legs']
for b in bs:
  for m in('idle','move','crouch','fire'):
    print(f'\n{b} / {m}  (max depth cm)'.ljust(52)+''.join(g.rjust(16) for g in G))
    for g in gs: print('  '+g.replace('human_','').ljust(40)+''.join((f'{d[(g,b,m,x)][0]:.1f} {d[(g,b,m,x)][1][:9]}' if (g,b,m,x) in d else '-').rjust(16) for x in G))
