import os
from PIL import Image,ImageDraw,ImageFont
H=os.path.dirname(os.path.abspath(__file__))+'/../'; S=300
F=ImageFont.truetype('arial.ttf',17); B=ImageFont.truetype('arialbd.ttf',26)
def sheet(out,title,rows,drone=0):
    n=max(len(r[1]) for r in rows); im=Image.new('RGB',(S*n,46+(S+28)*len(rows)),(24,25,29)); d=ImageDraw.Draw(im); d.text((8,8),title,fill='white',font=B)
    for j,(lab,cells) in enumerate(rows):
        y=46+j*(S+28); d.text((8,y+4),lab,fill=(255,210,90),font=F)
        for i,(c,f) in enumerate(cells):
            im.paste(Image.open(f'{H}tmp/shots/{f}.png').convert('RGB').crop((60,30,660,630) if f[0] in 'hi' else (90,50,670,630)).resize((S-3,S-3),Image.LANCZOS),(i*S,y+26)); d.text((i*S+6,y+30),c,fill='white',font=F)
    im.save(H+'renders/'+out); print(out,im.size)
P=[('idle','idle1'),('aim','aim'),('shoot','shoot'),('run','tleftFootRun'),('cover','lowcov_idle'),('cover aim','lowcov_aim'),('hit','hitreact'),('death','death')]
sheet('praetor.png','Praetor: large_powerarmor + IK repair + alien_fusion_lmg',[
 ('Side by side, game camera and front (the ivory and violet maps are trial tints of the vanilla map)',[('Brute Elite','b_elite_idle1_game'),('Chieftain','b_chief_idle1_game'),('Praetor, vanilla map','b_praetor_idle1_game'),('Praetor, ivory/black/gold','q_idle1_game'),('Praetor, violet/gold','p_violet_idle1_game'),('Chieftain','b_chief_idle1_front'),('Praetor, vanilla map','b_praetor_idle1_front'),('Praetor, ivory','q_idle1_front')]),
 ('Vanilla textures, front',[(a,f'b_praetor_{b}_front') for a,b in P]),('Trial ivory set, front',[(a,f'q_{b}_front') for a,b in P]),('Trial ivory set, game camera',[(a,f'q_{b}_game') for a,b in P])])
w='e_w_human_gauss_lmg_'
sheet('droid.png','Combat droid: Andron tier3 body with our LMG models',[
 ('Enemy Androns (soldier, warrior, elite, praetorian) against the droid, game camera; right: other body (tier2_large) in droid colours',[('enemy tier1','d_andron_tier1_game'),('enemy tier2','d_andron_tier2_game'),('enemy tier2_large','d_andron_tier2_large_game'),('enemy tier3','d_andron_tier3_game'),('DROID tier3','e_w_human_gauss_lmg_idle1_game'),('DROID tier2_large','e_g_human_gauss_lmg_idle1_game'),('DROID front','e_w_human_gauss_lmg_idle1_front'),('MARS gun: box in the arm','d_vehicle_lmg_ballistic_shoot')]),
 ('Trial colours, gauss LMG, front',[(a,w+b+'_front') for a,b in P]),('Trial colours, gauss LMG, game camera',[(a,w+b+'_game') for a,b in P]),
 ('Other LMG models',[(g+' '+a,f'd_human_{k}_{b}') for g,k in(('ballistic','ballistic_lmg'),('laser','laser_hmg')) for a,b in(('idle','idle1'),('shoot','shoot'),('cover aim','lowcov_aim'),('run','tleftFootRun'))])])
V=['idle1_front','idle1_game','idle1_side','shoot_front','tleftFootRun_side','hitreact_front']
nm=['front','game camera','side','shoot','run','hit']
sheet('gundrone.png','Gundrone: cyberdrone_heavy',[
 ('Normal heavy cyberdrone; without the shield item the body has no upper shell',[('vanilla','h_a_vanilla_idle1_front'),('vanilla, game','h_a_vanilla_idle1_game'),('vanilla, side','h_a_vanilla_idle1_side'),('no shield item: open','g_cyberdrone_heavy_noshield'),('one LMG in the palm','h_b_single_idle1_front'),('one LMG, game','h_b_single_idle1_game')]),
 ('Recommended mount: twin guns under the chin, trial colours (stand-in model alien_magnetic_lmg)',[(a,'i_chin_'+v) for a,v in zip(nm,V)]),
 ('Alternative: side mounts (needs brackets; one muzzle in the middle would flash in the eye)',[(a,'i_side_'+v) for a,v in zip(nm,V)]),
 ('No shield item, own upper_heavy_mesh of the body switched on instead',[(a,'i_show_'+v) for a,v in zip(nm,V)])])
