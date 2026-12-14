"""Walking, costume and prop helpers for the coffee-shop story (native 540x960)."""
import math
from performance import pose, sample, aimed
from poses import ik, polar, point
from actor import THIGH, SHIN, TORSO, UPPER, FORE
from drawing import Painter, clamp, ease, mix

GROUND = 816.0


def smooth(q):
    q = clamp(q)
    return q*q*q*(10+q*(-15+6*q))


def rest_arms(facing):
    """Relaxed arms hanging by the hips; mirrored for a left-facing actor."""
    if facing > 0:
        return (80., 58., 106., 66.)
    return (100., 122., 74., 114.)


def mirror_angle(a):
    return 180.-a


class Walk:
    """A planted-sole walk with continuous root travel and alternating support.

    x0/x1 are the hip positions at rest before and after the walk; feet rest at
    hip +/- 10px. Steps alternate starting with the rear foot. Every swing
    starts after the other foot has landed (single support during the swing).
    """

    def __init__(self, t0, x0, x1, steps, step_time, facing, hip_y=673., arms=None, held=None):
        self.t0, self.x0, self.x1 = t0, x0, x1
        self.n, self.dt, self.dir = steps, step_time, (1 if x1 > x0 else -1)
        self.facing, self.hip_y = facing, hip_y
        self.arms = arms or rest_arms(facing)
        self.held = held  # optional fixed hand target relative to the shoulder
        D = abs(x1-x0)
        self.s = D/steps
        d = self.dir
        front, back = x0+10*d, x0-10*d
        self.contacts = []   # (time, x)
        # moving foot alternates: 'back' first
        feet = {'A': back, 'B': front}  # A = far foot initially behind
        order = ['A', 'B']
        plan = {'A': [], 'B': []}
        lead = front
        t = t0
        for k in range(steps):
            m = order[k % 2]
            land = x0+10*d+(k+1)*self.s*d
            lift = t0+k*step_time
            plan[m].append((lift, lift+.16*step_time, t0+(k+1)*step_time, land))
            self.contacts.append((t0+(k+1)*step_time, land))
        other = order[steps % 2]
        lift = t0+steps*step_time
        close_hit = lift+.62*step_time
        plan[other].append((lift, lift+.14*step_time, close_hit, x1-10*d))
        self.contacts.append((close_hit, x1-10*d))
        self.plan = plan
        self.start = {'A': back, 'B': front}
        self.end_time = close_hit+.18
        # root waypoints: halfway between the feet at each contact
        pts = [(t0, x0)]
        last = {'A': back, 'B': front}
        for k in range(steps):
            m = order[k % 2]
            last[m] = x0+10*d+(k+1)*self.s*d
            pts.append((t0+(k+1)*step_time, (last['A']+last['B'])/2))
        pts.append((close_hit+.18, x1))
        self.root_pts = pts

    def root(self, t):
        pts = self.root_pts
        if t <= pts[0][0]:
            return pts[0][1]
        if t >= pts[-1][0]:
            return pts[-1][1]
        for i in range(len(pts)-1):
            (a, xa), (b, xb) = pts[i], pts[i+1]
            if t <= b:
                q = (t-a)/(b-a)
                if i == 0:
                    # accelerate from rest into the cruise velocity
                    v1 = (pts[2][1]-pts[1][1])/(pts[2][0]-pts[1][0]) if len(pts) > 2 else (xb-xa)/(b-a)
                    return hermite(q, xa, xb, 0., v1*(b-a))
                if i == len(pts)-2:
                    v0 = (xa-pts[i-1][1])/(a-pts[i-1][0])
                    return hermite(q, xa, xb, v0*(b-a), 0.)
                return xa+(xb-xa)*q
        return pts[-1][1]

    def roll(self, x, deg, local):
        d = self.dir
        a = math.radians(deg*d)
        px, py = local[0]*d, local[1]
        rx = px*math.cos(a)-py*math.sin(a)
        ry = px*math.sin(a)+py*math.cos(a)
        return (x+px-rx, GROUND+py-ry), deg*d

    def foot(self, t, key):
        x = self.start[key]
        for lift, leave, hit, nx in self.plan[key]:
            if t < lift:
                return (x, GROUND), 0.
            if t < leave:
                return self.roll(x, 16*smooth((t-lift)/(leave-lift)), (15, 9))
            if t < hit:
                q = (t-leave)/(hit-leave)
                u = smooth(q)
                a, _ = self.roll(x, 16, (15, 9))
                b, _ = self.roll(nx, -10, (-7, 9))
                ang = (16-26*u)*self.dir
                return (a[0]+(b[0]-a[0])*u, a[1]+(b[1]-a[1])*u-11*math.sin(math.pi*q)**2), ang
            if t < hit+.11:
                return self.roll(nx, -10*(1-smooth((t-hit)/.11)), (-7, 9))
            x = nx
        return (x, GROUND), 0.

    def pelvis(self, t):
        y = self.hip_y
        for ct, _ in self.contacts:
            dtc = t-ct
            if -.12 < dtc < .22:
                y += 3.2*math.sin(math.pi*(dtc+.12)/.34)
        return y

    def active(self, t):
        return self.t0 <= t < self.end_time

    def state(self, t, torso=None, head=4):
        a, pa = self.foot(t, 'A')
        b, pb = self.foot(t, 'B')
        st = smooth((t-self.t0)/(.6*self.dt))
        sp = 1-smooth((t-(self.end_time-.45))/.45)
        swing = st*sp*math.sin(math.pi*(t-self.t0)/self.dt)
        tr = -90+3.5*self.dir*st*sp if torso is None else torso
        hip = (self.root(t), self.pelvis(t))
        n0, n1, f0, f1 = self.arms
        arms = (n0-15*swing*self.dir, n1-12*swing*self.dir, f0+15*swing*self.dir, f1+10*swing*self.dir)
        p = pose(hip, tr, arms, (b, a), head)
        s = sample(0, [(0, p)], knee_bend=-self.facing)
        if self.held is not None:
            sh = s['shoulder']
            target = (sh[0]+self.held[0]*self.facing, sh[1]+self.held[1])
            s['hand'] = target
            s['elbow'] = ik(sh, target, UPPER, FORE, -self.facing)
        s['foot_pitch'] = pb
        s['farfoot_pitch'] = pa
        s['facing'] = self.facing
        return s


def hermite(q, x0, x1, v0, v1):
    q = clamp(q)
    return (2*q**3-3*q*q+1)*x0+(q**3-2*q*q+q)*v0+(-2*q**3+3*q*q)*x1+(q**3-q*q)*v1


def frame_quad(c0, c1, w0, w1):
    dx, dy = c1[0]-c0[0], c1[1]-c0[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy/L, dx/L
    return [(c0[0]+nx*w0, c0[1]+ny*w0), (c1[0]+nx*w1, c1[1]+ny*w1),
            (c1[0]-nx*w1, c1[1]-ny*w1), (c0[0]-nx*w0, c0[1]-ny*w0)]


def head_cap(p, s, fill, depth=.42, band=None, knot=None, facing=1):
    """A cap/bandana: the top part of the head circle, aligned to the torso axis."""
    hx, hy = s['head']; R = 35.6
    sx, sy = s['shoulder']
    up = math.atan2(hy-sy, hx-sx)
    span = math.acos(clamp(1-2*depth, -1, 1))
    pts = []
    for i in range(25):
        a = up-span+2*span*i/24
        pts.append((hx+R*math.cos(a), hy+R*math.sin(a)))
    p.poly(pts, fill)
    if band:
        a0, a1 = up-span, up+span
        inner = []
        for i in range(25):
            a = a0+(a1-a0)*i/24
            inner.append((hx+(R-.5)*math.cos(a), hy+(R-.5)*math.sin(a)))
        c = (math.cos(up), math.sin(up))
        chord = (R*math.cos(span))
        k = 7.5
        p.poly([(hx+c[0]*chord+(-c[1])*R*math.sin(span)*1.02, hy+c[1]*chord+c[0]*R*math.sin(span)*1.02),
                (hx+c[0]*chord-(-c[1])*R*math.sin(span)*1.02, hy+c[1]*chord-c[0]*R*math.sin(span)*1.02),
                (hx+c[0]*(chord-k)-(-c[1])*R*.99, hy+c[1]*(chord-k)-c[0]*R*.99),
                (hx+c[0]*(chord-k)+(-c[1])*R*.99, hy+c[1]*(chord-k)+c[0]*R*.99)], band)
    if knot:
        # knot sits at the back of the head (opposite to facing)
        bx = hx-facing*R*.86; by = hy-R*.28
        p.poly([(bx, by), (bx-facing*15, by-9), (bx-facing*12, by+3)], knot)
        p.poly([(bx, by), (bx-facing*13, by+12), (bx-facing*3, by+9)], knot)


def apron(p, s, fill='#2f5f48', string='#264c3a'):
    sh, hip = s['shoulder'], s['hip']
    c0 = point(sh, hip, .34)
    dx, dy = hip[0]-sh[0], hip[1]-sh[1]; L = math.hypot(dx, dy)
    c1 = (hip[0]+dx/L*34, hip[1]+dy/L*34)
    q = frame_quad(c0, c1, 12.5, 17.5)
    p.poly(q, fill)
    w = frame_quad(point(sh, hip, .62), point(sh, hip, .70), 13.6, 13.6)
    p.poly(w, string)
    # neck strap
    p.line([c0, point(s['neck'], sh, .4)], string, 2.2)


def raincoat(p, s, fill='#e9b738', shade='#c9952a'):
    sh, hip = s['shoulder'], s['hip']
    dx, dy = hip[0]-sh[0], hip[1]-sh[1]; L = math.hypot(dx, dy)
    c0 = point(sh, hip, -.04)
    c1 = (hip[0]+dx/L*30, hip[1]+dy/L*30)
    p.poly(frame_quad(c0, c1, 15.5, 23), fill)
    p.line([point(c0, c1, .05), point(c0, c1, .98)], shade, 1.6)
    # buttons
    for q in (.3, .5, .7):
        x, y = point(c0, c1, q)
        p.ellipse((x-1.8, y-1.8, x+1.8, y+1.8), '#8a6a1e')
    # sleeves on the upper arms
    from poses import limb
    limb(p, [s['farshoulder'], s['farelbow']], [9.4, 9.0], shade)
    limb(p, [s['shoulder'], s['elbow']], [10.2, 9.8], fill)
    # collar
    x, y = point(sh, s['neck'], .35)
    p.poly([(x-15, y+3), (x, y-6), (x+15, y+3), (x, y+9)], shade)


def knit_cap(p, s, fill='#2c3d63', band='#3a5080'):
    head_cap(p, s, fill, depth=.47, band=band)
    hx, hy = s['head']; sx, sy = s['shoulder']
    up = math.atan2(hy-sy, hx-sx)
    tx, ty = hx+38*math.cos(up), hy+38*math.sin(up)
    p.ellipse((tx-5, ty-5, tx+5, ty+5), band)
