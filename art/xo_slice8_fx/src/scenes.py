"""scenes.py <jobs file> : all test scenes for Fx.cs (four grounds, both sides, pulse low point, room, roof, 110-tile field, GIF frames)"""
import sys
G={'grass':'environment/farm/common/simple/floor/farm_grass','snow':'environment/polar/common/floor/polar_ground_snow','sand':'environment/desert/common/ground/desert_base','asphalt':'environment/town_western/common/floor/townwest_road_parkingtarmac_1x1'}
ground=lambda f,n:';'.join(f'{f}@{x},0,{z}' for x in range(-n,n+1) for z in range(-n,n+1))
s='actor/combatant/human/xenonaut/tactical2_extra_armour^default^male'; e='actor/combatant/sebillian/default/small_heavy^default^default'; o='effects/xo_strike/xo_strike_'
shell=[(0,1),(2,1),(-1,2),(1,-2),(-2,-1),(3,0)]; cross=[(0,0),(1,0),(-1,0),(0,1),(0,-1)]
def zone(R): return [(x,z) for x in range(-R,R+1) for z in range(-R,R+1) if x*x+z*z<=(R+.2)**2]
men=f'{s}@0,0,1@160;{s}@-3,0,2@200;{e}@3,0,2@220'
def ours(g,n,R=4,sh=shell): return ground(G[g],n)+f';{men};'+';'.join(f'{o}zone_1x1@{x},0,{z}' for x,z in zone(R) if (x,z) not in sh)+';'+';'.join(f'{o}ring_1x1@{x},0,{z}' for x,z in sh)
def theirs(g,n): return ground(G[g],n)+f';{s}@0,0,0@160;{s}@-3,0,1@200;{e}@1,0,1@220;'+';'.join(f'{o}column_1x1@{x},0,{z}' for x,z in cross)+f';{o}lance_1x1@0,0,0'
J=[]
for g in G: J+=[f'shot|ours_{g}|0|900|560|{ours(g,14)}|0,0,5,1',f'shot|theirs_{g}|0|900|560|{theirs(g,14)}|0,0,3,1']
J.append(f'shot|theirslow_grass|1.25|900|560|{theirs("grass",14)}|0,0,3,1')
W='environment/farm/common/simple/building/barn_new/barn_exterior_wall'
room=';'.join(f'{W}@{x},0,1.5@180' for x in range(-2,2))+';'+';'.join(f'{W}@1.5,0,{z}@270' for z in range(-2,2))
J.append(f'shot|room|0|900|560|{theirs("asphalt",14)};{room}')
J.append(f'shot|roof|0|900|560|{theirs("asphalt",14)};{room};'+';'.join(f'{G["asphalt"]}@{x},1.5,{z}' for x in range(-2,2) for z in range(-2,2)))
print('field tiles',len(zone(6))); J.append(f'shot|field_grass|0|1400|860|{ours("grass",16,6,shell+[(-4,3),(4,-3)])}|0,0,7,1')
for i in range(25):
    t=i*.1
    J.append(f'shot|g1_{i:02d}|{t+5:.2f}|640|400|{ground(G["grass"],9)};{men};sfx/smokeandfire/smoke1x1@0,0,0')
    J.append(f'shot|g2_{i:02d}|{t:.2f}|640|400|{ours("grass",9)}'); J.append(f'shot|g3_{i:02d}|{t:.2f}|640|400|{theirs("grass",9)}')
open(sys.argv[1],'w',newline='\n').write('\n'.join(J)+'\n')
