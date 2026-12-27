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
