"""crops.py <jobs file> : marks in a cabbage field, with soldiers, a wall, a stone wall, a fence, and on short and tall grass (Fx.cs)"""
import sys
F='environment/farm/common/simple/'; s='actor/combatant/human/xenonaut/tactical2_extra_armour^default^male'; e='actor/combatant/sebillian/default/small_heavy^default^default'; o='effects/xo_strike/xo_strike_'
def field(n,fn): return ';'.join(f'{fn(x,z)}@{x},0,{z}@{90*((x*7+z*3)%4)}' for x in range(-n,n+1) for z in range(-n,n+1))
cab=lambda x,z: F+f'floor/field_cabbage_1x1_centre{(x*5+z*2)%3+1}'; gr=lambda x,z: F+'floor/farm_grass'
shell=[(0,0),(2,1),(-1,2),(1,-2),(-2,-1)]; cross=[(0,0),(1,0),(-1,0),(0,1),(0,-1)]
zone=[(x,z) for x in range(-4,5) for z in range(-4,5) if x*x+z*z<=17]
ours=';'.join(f'{o}zone_1x1@{x},0,{z}' for x,z in zone if (x,z) not in shell)+';'+';'.join(f'{o}ring_1x1@{x},0,{z}' for x,z in shell)
theirs=';'.join(f'{o}column_1x1@{x},0,{z}' for x,z in cross)+f';{o}lance_1x1@0,0,0'
men=f'{s}@0,0,0@160;{e}@2,0,1@220'
W=f'{F}walls/'; wall=';'.join(f'{F}building/barn_new/barn_exterior_wall@{x},0,-.5@180' for x in (-3,-2)); low=';'.join(f'{W}wall_stone_01@{x},0,-1.5' for x in (0,1)); fence=';'.join(f'{W}wood_fence2_temperate@{x},0,.5' for x in (-3,-2))
grass=lambda n: ';'.join(f'{n}@{x},0,{z}' for x in range(-2,3) for z in range(-2,3))
J=[]
for n,m in (('ours',ours),('theirs',theirs)):
    J.append(f'shot|crop_{n}|0|900|560|{field(11,cab)};{men};{m}|0,0,5,1')
    J.append(f'shot|cropwall_{n}|0|900|560|{field(11,cab)};{men};{wall};{low};{fence};{m}|0,0,5,1')
    J.append(f'shot|bare_{n}|0|900|560|{field(11,gr)};{men};{wall};{low};{fence};{m}|0,0,5,1')
    J.append(f'shot|grass_{n}|0|900|560|{field(11,gr)};{grass(F+"grass_1x1")};{men};{m}|0,0,5,1')
open(sys.argv[1],'w',newline='\n').write('\n'.join(J)+'\n')

# fallen bodies on the marks: soldier, Sebillian, a man the projector cannot see (clip "death0" keeps him on layer 0, as parts of the Wraith are), one standing
J=open(sys.argv[1]).read().split('\n')[:-1]
for n,m,b in (('ours',ours,((0,0),(2,1),(1,-2),(-1,2))),('theirs',theirs,((0,0),(1,0),(0,-1),(-1,0)))):
    z=f'{o}{"zone" if n=="ours" else "column"}@0,0,0'                                       # the wrapper carries the projector
    body=';'.join(f'{who}@{x},0,{y}@{r}' for who,(x,y),r in zip((s,e,s,s),b,('200@death','300@death','200@death0','160')))
    J.append(f'shot|bodycrop_{n}|0|900|560|{field(11,cab)};{body};{m};{z}|0,0,5,1'); J.append(f'shot|bodybare_{n}|0|900|560|{field(11,gr)};{body};{m};{z}|0,0,5,1')
open(sys.argv[1],'w',newline='\n').write('\n'.join(J)+'\n')
