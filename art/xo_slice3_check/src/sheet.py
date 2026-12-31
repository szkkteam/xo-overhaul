"""Contact sheets from tmp/shots. python sheet.py"""
import os
from PIL import Image, ImageDraw, ImageFont
R=os.path.dirname(os.path.abspath(__file__))+'/../'; F=ImageFont.truetype('arial.ttf',15); FB=ImageFont.truetype('arialbd.ttf',17)
def sheet(name,title,rows,cols,fn,size=300,crop=None,verdict=None):
    W=130+size*len(cols); H=64+size*len(rows); im=Image.new('RGB',(W,H),(24,26,30)); d=ImageDraw.Draw(im); d.text((8,6),title,font=FB,fill='white')
    for i,(c,lab) in enumerate(cols):
        for k,t in enumerate(lab.split('\n')): d.text((134+i*size,28+k*16),t,font=F,fill=(255,210,120))
    for j,(r,lab) in enumerate(rows):
        for k,t in enumerate(lab.split('\n')): d.text((6,70+j*size+k*18),t,font=F,fill=(255,210,120))
        for i,(c,_) in enumerate(cols):
            f=R+'tmp/shots/'+fn(r,c)+'.png'
            if not os.path.exists(f): d.text((140+i*size,80+j*size),'(none)',font=F,fill='gray'); continue
            p=Image.open(f); p=p.crop(crop) if crop else p; im.paste(p.resize((size-4,size-4),Image.LANCZOS),(130+i*size,64+j*size))
            v=verdict and verdict(r,c)
            if v: d.rectangle([130+i*size,64+j*size,130+i*size+size-5,64+j*size+size-5],outline=(230,60,50),width=4)
    im.save(R+'renders/'+name+'.png'); print(name,im.size)
SP=[(s,s) for s in('psyon','sebillian','wraith','andron','secton')]
GC=[('0_sibling_plasma_rifle','SIBLING IN USE\nplasma rifle'),('1_magsniper_shipped','magnetic sniper\nas shipped (set sniper)'),('2_magsniper_rifleset','magnetic sniper\nwith set rifle'),('3_plasniper_shipped','plasma sniper\nas shipped (set rifle)'),('4_magshotgun_shipped','magnetic shotgun\nas shipped (set rifle)'),('5_plashotgun_shipped','plasma shotgun\nas shipped (set lmg)'),('6_plashotgun_rifleset','plasma shotgun\nwith set rifle')]
C=(60,60,500,500)
if __name__=='__main__':
    noset=lambda r,c:(c=='1_magsniper_shipped' and r in('psyon','sebillian','secton')) or (c=='5_plashotgun_shipped' and r!='andron')
    sheet('1_alien_guns','Aim pose with the clips the game picks, IK on. Red frame = no animation set, controller default clip',SP,GC,lambda r,c:f'w_{r}_{c}',crop=(0,40,520,560),verdict=noset)
    XC=[('idle1','idle'),('shoot','shoot'),('tleftFootRun','run'),('lowcov_idle','cover'),('lowcov_aim','cover aim'),('death','death end')]
    CB=[(f'{b}_{g}',f'{b}\n{l}') for g,l in(('2_magsniper_rifleset','mag sniper\nset rifle'),('3_plasniper_shipped','plasma\nsniper'),('4_magshotgun_shipped','magnetic\nshotgun'),('6_plashotgun_rifleset','plasma shotgun\nset rifle')) for b in('psyon','sebillian','wraith','andron')]
    sheet('1b_alien_guns_poses','Alien guns: the other poses, working set per gun (clips only, no IK)',CB,XC,lambda r,c:f'x_{r}_{c}',size=190,crop=(0,40,520,560))
    P=[('idle1','idle'),('aim','aim'),('shoot','shoot'),('tleftFootRun','run'),('lowcov_idle','low cover'),('hitreact','hit')]
    sheet('2_shield','Shield + plasma pistol (needs a shield clip set)',[('andron_noshield','andron\npistol only\n(sibling)'),('andron_shield','ANDRON\n+ shield'),('andron_rifle','andron\nrifle\n(in use)'),('sebillian_shield','sebillian\n+ shield'),('brute_shield','brute\n+ shield'),('psyon_shield','psyon\n+ shield'),('wraith_shield','wraith\n+ shield'),('secton_shield','secton\n+ shield'),('human_shield','human\n+ shield\n(in use)')],P,lambda r,c:f's_{r}_{c}',size=230,crop=C)
    PC=[(f'{p}_{y}',f'{l} {n}') for p,l in(('idle1','idle'),('aim','aim'),('tleftFootRun','run'),('death','death')) for y,n in((150,'front'),(330,'back'))]
    sheet('3_psyon_jumpsuit','Psyon jumpsuits, plasma rifle',[('red','red\n(soldier,\nin use)'),('blue','blue\n(noncom,\nin use)'),('purple','PURPLE\n(unused)')],PC,lambda r,c:f'p_{r}_{c}',size=250,crop=C)
    sheet('4_mars_turrets','MARS with the weapon prefab each template resolves to',[('130','front'),('40','rear')],[('none','no weapon'),('vehicle_cannon_ballistic','cannon (in use)'),('vehicle_rocket_standard','rockets (in use)'),('vehicle_lmg_ballistic','LMG laser and gauss\n(one shared prefab)'),('vehicle_smg','smoke launcher\n(vehicle_smg prefab)'),('human_ballistic_rifle','rangefinder_advanced\n(falls back to a rifle)')],lambda r,c:f'v_{c}_{r}',size=330)
    JC=[(f'{p}_{y}',f'{l} {n}') for p,l in(('idle1','idle'),('aim','aim'),('tleftFootRun','run'),('tidleFlying','fly, no flame'),('tidleFlyingglow','fly, flame on')) for y,n in((150,'front'),(330,'back'))]+[('tliftOffFlying_150','take-off'),('tlandFlying_150','landing')]
    sheet('5_warden_jetpack','Warden jetpack prefabs',[(f'{a}_{g}',f'{l}\n{g}') for a,l in(('warden','warden\n(in use)'),('warden_jetpack','WARDEN\nJETPACK'),('warden_extra_armour_jetpack','+ extra\narmour'),('tactical_jetpack','tactical\njetpack')) for g in('male','female')],JC,lambda r,c:f'j_{r}_{c}',size=210,crop=C)

    IC=R+'tmp/icons/texture/groundcombat/ui/item/weapon/'; L=[('alien_magnetic_rifle','used by magnetic rifle, SNIPER and SHOTGUN'),('alien_plasma_sniper','plasma sniper'),('alien_plasma_torch','used by PLASMA SHOTGUN'),('alien_plasma_shotgun','exists, unused'),('shield_combat','used by alien shields'),('vehicle/vehicle_lmg_laser','LMG laser'),('vehicle/vehicle_lmg_gauss','LMG gauss'),('vehicle/vehicle_smokelauncher','smoke launcher'),('vehicle/vehicle_rangefinder','both rangefinders')]
    im=Image.new('RGB',(3*400,3*220),(60,64,72)); d=ImageDraw.Draw(im)
    for i,(n,t) in enumerate(L):
        p=Image.open(IC+n+'.png').convert('RGBA'); p.thumbnail((380,180)); x,y=i%3*400,i//3*220; im.paste(p,(x+10,y+30),p); d.text((x+8,y+6),t,font=F,fill=(255,210,120))
    im.save(R+'renders/6_icons.png')
