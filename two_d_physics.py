"""Offline AABB platform physics. Units: pixels and seconds; positive Y is down."""
from dataclasses import dataclass

@dataclass
class Body:
    x: float
    y: float
    w: float
    h: float
    vx: float = 0
    vy: float = 0
    grounded: bool = False

    def jump(self, speed):
        if not self.grounded or speed <= 0:
            return False
        self.vy, self.grounded = -speed, False
        return True

    def step(self, dt, solids, gravity=980):
        """Move against static (x,y,w,h) solids; start without overlap."""
        if not 0 < dt <= .1 or gravity < 0:
            raise ValueError('Use a positive timestep <= .1 and nonnegative gravity')
        solids = tuple(solids)
        dx = self.vx * dt
        for x, y, w, h in solids:
            if self.y < y+h and self.y+self.h > y:
                if dx > 0 and self.x+self.w <= x:
                    dx = min(dx, x-self.x-self.w)
                elif dx < 0 and self.x >= x+w:
                    dx = max(dx, x+w-self.x)
        self.x += dx
        if abs(dx) < abs(self.vx * dt):
            self.vx = 0
        self.vy += gravity * dt
        dy = self.vy * dt
        self.grounded = False
        hit = False
        for x, y, w, h in solids:
            if self.x < x+w and self.x+self.w > x:
                if self.vy >= 0 and self.y+self.h <= y <= self.y+self.h+dy:
                    dy, hit, self.grounded = y-self.y-self.h, True, True
                elif self.vy < 0 and self.y+dy <= y+h <= self.y:
                    dy, hit = y+h-self.y, True
        self.y += dy
        if hit:
            self.vy = 0

if __name__ == '__main__':
    b = Body(0, 0, 10, 10, vy=1000)
    b.step(.1, [(0,30,100,2)])
    assert b.y == 20 and b.grounded and b.jump(250)
    b.step(.05, [(0,30,100,2)])
    assert b.y < 20 and not b.grounded
    b.vx = 1000
    b.step(.05, [(20,-100,2,200)])
    assert b.x == 10 and b.vx == 0


@dataclass(frozen=True)
class Surface:
    """Top surface from (left,y_left) to (right,y_right), with material settings."""
    left: float
    right: float
    y_left: float
    y_right: float
    vx: float = 0
    vy: float = 0
    restitution: float = 0
    friction: float = 0

    def height(self, x, seconds=0):
        u = (x-self.left-self.vx*seconds)/(self.right-self.left)
        return self.y_left+(self.y_right-self.y_left)*u+self.vy*seconds

    def __post_init__(self):
        from math import isfinite
        if not all(map(isfinite,vars(self).values())) or self.right <= self.left or not (
                0 <= self.restitution <= 1 and self.friction >= 0):
            raise ValueError('Invalid surface geometry or material')


class PlatformBody(Body):
    """AABB walls plus top-only slopes/platforms. Pass frame-start surfaces.

    Integrate each moving surface by (vx,vy)*dt after the call. Use small fixed
    timesteps; this is not a general rigid-body solver or a crush detector.
    """
    def step_platforms(self, dt, solids=(), surfaces=(), gravity=980, drop=False):
        from math import isfinite
        if not isfinite(dt) or not 0 < dt <= .1 or not isfinite(gravity) or gravity < 0:
            raise ValueError('Invalid timestep or gravity')
        surfaces = tuple(surfaces)
        old_x, old_bottom = self.x+self.w/2,self.y+self.h
        support = next((s for s in surfaces if self.grounded and not drop and
                        s.left <= old_x <= s.right and abs(old_bottom-s.height(old_x)) < 1e-6),None)
        if support:
            self.vx += support.vx
        super().step(dt,solids,gravity)
        if support:
            self.vx -= support.vx
        if drop:
            return
        center = self.x+self.w/2
        bottom = self.y+self.h
        hits = []
        for s in surfaces:
            if not s.left+s.vx*dt <= center <= s.right+s.vx*dt:
                continue
            top = s.height(center,dt)
            if s is support or (old_bottom <= s.height(old_x)+1e-6 and bottom >= top and self.vy >= s.vy):
                if not self.grounded or top <= bottom:
                    hits.append((top,s))
        if hits:
            top,s = min(hits,key=lambda pair:pair[0])
            impact = max(0,self.vy-s.vy)
            self.y = top-self.h
            self.grounded = not (s.restitution and impact > 1)
            self.vy = 0 if self.grounded else s.vy-impact*s.restitution
            if self.grounded:
                drag = min(abs(self.vx),s.friction*dt)
                self.vx += drag if self.vx < 0 else -drag


if __name__ == '__main__':
    p = PlatformBody(0,0,10,10,vy=100)
    p.step_platforms(.1,surfaces=(Surface(0,50,15,15,restitution=.5),),gravity=0)
    assert p.y == 5 and p.vy == -50 and not p.grounded
    p = PlatformBody(0,6,10,10,vx=20,grounded=True)
    p.step_platforms(.1,surfaces=(Surface(0,50,15,25,vx=10,friction=100),),gravity=0)
    assert p.grounded and abs(p.x-3) < 1e-9 and p.vx == 10
    p.step_platforms(.1,surfaces=(Surface(1,51,15,25),),drop=True)
    assert not p.grounded
