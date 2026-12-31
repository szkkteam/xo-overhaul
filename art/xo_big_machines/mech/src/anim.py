"""The walker's clips: each a function of time (seconds) returning the arguments of mech.pose(). All in place: the game moves
and turns the hidden M.A.R.S., the preview moves the armature object the same way (WALK_UNITS per second, TURN_DEG)."""
import math
import mech
from model import TOE
FPS = 20
tau = 2*math.pi
def smooth(u): u = max(0.0, min(1.0, u)); return u*u*(3-2*u)
def ramp(t, a, b): return smooth((t-a)/(b-a))
def imp(x, rise=.09):                 # a thud: fast up, slow out, 1 at x = rise, periodic in 0..1
    x %= 1.0; return (x/rise)*math.exp(1-x/rise)
def ring(t, t0, freq=3.0, decay=5.0): return 0.0 if t < t0 else math.sin(tau*freq*(t-t0))*math.exp(-decay*(t-t0))
def thud(t, t0, rise=.09): return 0.0 if t < t0 else ((t-t0)/rise)*math.exp(1-(t-t0)/rise)

# ---------------------------------------------------------------- walk: one cycle = two tiles, one step = one tile
WALK_T, DUTY, WALK_UNITS = 1.6, .62, 2.0/1.6       # the approved rhythm; two tiles per cycle
SPEED = WALK_UNITS/mech.SCALE         # authoring metres per second
def walk_foot(p):
    """p = phase of this foot, 0 = it lands -> (forward, lift, heel up, toes down)"""
    span = SPEED*WALK_T*DUTY
    if p < DUTY:
        u = p/DUTY; roll = smooth((u-.70)/.30)
        return span/2-span*u, 0.0, 30*roll, 0.0
    u = (p-DUTY)/(1-DUTY); m = -SPEED*WALK_T*(1-DUTY)
    h00, h10, h01, h11 = 2*u**3-3*u**2+1, u**3-2*u**2+u, -2*u**3+3*u**2, u**3-u**2
    y = h00*(-span/2)+h10*m+h01*(span/2)+h11*m
    lift = .46*math.sin(math.pi*min(1, u**.85))**1.3
    return y, lift, 30*(1-smooth(u/.55))-9*math.sin(math.pi*smooth((u-.45)/.55)), 28*math.sin(math.pi*smooth(u/.8))
def walk(t):
    """the approved walk, with a stronger moment of impact and the upper works following late"""
    p = (t/WALK_T) % 1.0; feet = {}
    for s, ph in (('R', p), ('L', (p+.5) % 1.0)):
        y, z, fp, tp = walk_foot(ph); feet[s] = ((0, y, z), fp, tp)
    x = (p % .5)/.5                                      # since the last footfall, 0..1
    bob = -.055-.060*math.cos(2*tau*(p-.075))
    hit = imp(x, .10)-imp(0, .10)*(1-x)
    late = lambda d: imp(x-d, .12)
    return dict(hips=(.13*math.cos(tau*(p-.31)), 0, bob-.075*hit), hips_rot=(5*math.cos(tau*(p-.02)), 3.2*math.cos(tau*(p-.31)), 1.2+2.0*hit),
                torso=(-7*math.cos(tau*(p-.08)), 1.5*math.sin(2*tau*(p-.1))+2.2*late(.12)-.8), torso_drop=.055*late(.11),
                arms=(1.8*math.sin(2*tau*(p-.18))-2.0*late(.18)+.8,)*2, boxes=1.6*math.sin(2*tau*(p-.15))+4.5*late(.2)-1.2,
                mast=11*math.sin(tau*2*(x-.3))*(1-.6*x), whip=16*math.sin(tau*2*(x-.38))*(1-.6*x), chin=8*math.sin(tau*p), feet=feet)

# ---------------------------------------------------------------- idle: weight from one leg to the other, the head looks around
STAND = {'R': ((0, .16, 0), 0, 0), 'L': ((0, -.20, 0), 0, 0)}
def idle(t):
    u = t/4.0
    return dict(hips=(.09*math.sin(tau*u), 0, -.05+.02*math.sin(2*tau*u)), hips_rot=(0, 1.4*math.sin(tau*u), 0),
                torso=(9*math.sin(tau*u+1.2)*ramp(t, 0, .8)*(1-ramp(t, 3.2, 4.0)), .8*math.sin(2*tau*u)), arms=(1.2*math.sin(tau*u), -1.2*math.sin(tau*u)),
                chin=20*math.sin(2*tau*u), mast=2*math.sin(3*tau*u), whip=4*math.sin(3*tau*u+1), feet=STAND)

# ---------------------------------------------------------------- turn on the spot, 90 degrees to the left
TURN_DEG, TURN_T = 90.0, 3.2
def turn_yaw(t): return TURN_DEG*smooth(t/TURN_T*1.08-.04)
# swings: (foot, start, end); a planted foot stays where it is in the world
SWINGS = (('L', .15, .80), ('R', .85, 1.60), ('L', 1.65, 2.40), ('R', 2.45, 3.05))
def turn(t):
    th = turn_yaw(t); feet = {}; lifts = {}
    for s, m in (('R', 1), ('L', -1)):
        rest = (TOE.x*m, TOE.y-mech.OFF)                 # about the centre of the square
        at = 0.0; y = 0.0; lift = 0.0
        sw = [w for w in SWINGS if w[0] == s]
        for i, (_, a, b) in enumerate(sw):
            land = TURN_DEG if i == len(sw)-1 else turn_yaw((b+sw[i+1][1])/2)
            if t >= b: at = land
            elif t > a:
                u = (t-a)/(b-a); at = at+(land-at)*smooth(u); lift = .42*math.sin(math.pi*u)**1.2
        local = math.radians(at-th)
        x, fy = rest[0]*math.cos(local)-rest[1]*math.sin(local), rest[0]*math.sin(local)+rest[1]*math.cos(local)
        feet[s] = ((x-TOE.x*m, fy+mech.OFF-TOE.y, lift), 10*lift/.42, 8*lift/.42, at-th); lifts[s] = lift
    hit = sum(thud(t, b) for _, a, b in SWINGS)
    return dict(hips=(.16*(lifts['R']-lifts['L'])/-.42, 0, -.07-.09*hit), hips_rot=(0, 3*(lifts['L']-lifts['R'])/.42, 1.5*hit),
                torso=((TURN_DEG*smooth(t/TURN_T*1.6)-th)*.45, 2*hit), torso_drop=.05*sum(thud(t, b+.08) for _, a, b in SWINGS),
                boxes=sum(5*thud(t, b+.14) for _, a, b in SWINGS), mast=sum(10*ring(t, b) for _, a, b in SWINGS),
                whip=sum(14*ring(t, b+.05) for _, a, b in SWINGS), feet=feet)

# ---------------------------------------------------------------- fire everything
FIRE = dict(cannon=(1.1, 3.9), rotary=(1.6, 3.5), missiles=(2.3, 3.2), yaw=-24.0)
def fire(t):
    aim = ramp(t, .1, .9)*(1-ramp(t, 4.6, 5.4))
    rec = kick = 0.0
    for s in FIRE['cannon']:
        if t >= s:
            rec += .34*ramp(t, s, s+.05)*(1-ramp(t, s+.10, s+.65)); kick += thud(t, s, .07)*math.exp(-(t-s)*2)
    r0, r1 = FIRE['rotary']
    spin = 0.0; u = r0-.4
    while u < min(t, r1+.8):
        spin += 1300*ramp(u, r0-.4, r0)*(1-ramp(u, r1, r1+.8))/FPS/2; u += 1/FPS/2
    shake = math.sin(t*tau*9)*ramp(t, r0, r0+.1)*(1-ramp(t, r1, r1+.1))
    m0, m1 = FIRE['missiles']
    lids = 112*ramp(t, m0-.6, m0-.1)*(1-ramp(t, m1+.4, m1+.9))
    salvo = sum(thud(t, m0+i*(m1-m0)/5, .05) for i in range(6))
    return dict(hips=(0, -.16*kick, -.06-.14*ramp(t, .2, .9)*(1-ramp(t, 4.6, 5.4))-.05*kick), hips_rot=(0, 0, -2.5*kick),
                torso=(FIRE['yaw']*aim+1.2*kick, -5*kick-1.2*salvo+.35*shake), arms=(3*aim+4*kick, 3*aim+.6*shake),
                recoil=rec, spin=spin, lids=(lids, lids), boxes=-2.5*salvo, chin=FIRE['yaw']*aim*.6+14*math.sin(t*5)*aim,
                mast=10*ring(t, 1.1)+10*ring(t, 3.9), whip=18*ring(t, 1.12)+18*ring(t, 3.92),
                feet={'R': ((.05, -.30*ramp(t, .1, .6)+.30*ramp(t, 4.9, 5.4)+.16, .16*math.sin(math.pi*ramp(t, .1, .6))+.16*math.sin(math.pi*ramp(t, 4.9, 5.4))), 0, 0),
                      'L': ((-.05, -.20, 0), 0, 0)})

# ---------------------------------------------------------------- stomp with the right foot
STOMP_HIT = 1.55
def stomp(t):
    up = ramp(t, .5, 1.2); down = ramp(t, 1.38, STOMP_HIT); back = ramp(t, 2.3, 2.9)
    z = 1.05*up*(1-down)+.22*math.sin(math.pi*back); y = .16+.55*up-.20*down*up-.35*back
    hit = thud(t, STOMP_HIT, .07)*math.exp(-(t-STOMP_HIT)*1.2) if t >= STOMP_HIT else 0
    lean = ramp(t, .1, .55)*(1-ramp(t, 1.4, 1.7))
    return dict(hips=(-.34*lean, .10*up*(1-back), -.05+.10*up*(1-down)-.30*hit), hips_rot=(0, -5*lean, -5*up*(1-down)+5*hit),
                torso=(-8*up*(1-back), -6*up*(1-down)+9*hit), torso_drop=.12*(thud(t, STOMP_HIT+.08, .09) if t > STOMP_HIT+.08 else 0),
                arms=(9*up*(1-down)-8*hit, 9*up*(1-down)-8*hit), boxes=11*thud(t, STOMP_HIT+.14, .1), mast=22*ring(t, STOMP_HIT, 3, 3),
                whip=30*ring(t, STOMP_HIT+.05, 2.6, 2.5), feet={'R': ((0, y, z), -12*up*(1-down), -10*up*(1-down)), 'L': ((0, -.20, 0), 0, 0)})

# ---------------------------------------------------------------- power-down and death
DEATH_HITS = (.3, .9)
def death(t):
    jolt = sum(ring(t, s, 4, 6) for s in DEATH_HITS)
    stag = ramp(t, .2, 1.1); fall = ramp(t, 1.7, 2.55); fall = fall*fall*(1.6-.6*fall)
    slam = thud(t, 2.55, .08) if t >= 2.55 else 0
    sag = ramp(t, 2.6, 3.5)
    return dict(hips=(.14*fall+.05*jolt, -.22*stag+.45*fall, -.05-.10*stag-.86*fall+.07*slam), hips_rot=(5*jolt, -4*stag+13*fall+3*jolt, -7*stag*(1-fall)+15*fall),
                torso=(10*stag-22*fall+6*jolt, -9*stag*(1-fall)+13*fall+7*sag-2*slam), torso_drop=.08*sag, arms=(-30*fall-6*sag+10*jolt, -38*fall-4*sag+6*jolt),
                lids=(24*ramp(t, 2.6, 2.8)-6*ramp(t, 2.8, 3.0), 75*ramp(t, 2.62, 2.95)), boxes=9*slam+5*sag, mast=28*sag+14*ring(t, 2.55), whip=55*sag+20*ring(t, 2.6),
                chin=25*sag, spin=60*(1-math.exp(-t*2)),
                feet={'R': ((.10*fall, .16+.25*fall, 0), 0, 0, -12*fall), 'L': ((-.14*fall, -.20-.12*stag+.20*math.sin(math.pi*stag)*0, .14*math.sin(math.pi*ramp(t, .2, .75))), 0, 0, 14*fall)})

CLIPS = {'idle': (idle, 4.0), 'walk': (walk, WALK_T), 'turn_left': (turn, TURN_T), 'fire_all': (fire, 5.4), 'stomp': (stomp, 3.0), 'death': (death, 4.0)}

def drift():
    """how far a planted toe wanders in the world while the preview moves the body at walking speed (units)"""
    from mathutils import Vector
    worst = 0
    for s, m, off in (('R', 1, 0), ('L', -1, .5)):
        seen = []
        for i in range(300):
            t = i/300*WALK_T*DUTY+(-off % 1)*WALK_T
            at = mech.pose(**walk(t))[f'toe_{s}'] @ mech.P(TOE.x*m, TOE.y, TOE.z)
            seen.append(at+Vector((0, -WALK_UNITS*t, 0)))
        worst = max(worst, max((q-seen[0]).length for q in seen))
    return worst
