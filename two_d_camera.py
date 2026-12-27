"""Offline orthographic 2D camera. View size is in screen pixels."""
from dataclasses import dataclass
from math import exp


@dataclass
class Camera:
    width: float
    height: float
    x: float = 0
    y: float = 0
    zoom: float = 1


    def follow(self, target, dt, bounds=None, zoom=None, rate=8):
        """Follow world point; bounds are (left, top, right, bottom)."""
        if min(self.width, self.height, self.zoom) <= 0 or dt < 0 or rate < 0 or (zoom is not None and zoom <= 0):
            raise ValueError('Invalid camera parameters')
        k = 1-exp(-rate*dt)
        tx, ty = target
        self.x += (tx-self.x)*k
        self.y += (ty-self.y)*k
        if zoom is not None:
            self.zoom += (zoom-self.zoom)*k
        if bounds is not None:
            l,t,r,b = bounds
            self.x = self._bound(self.x,l,r,self.width/(2*self.zoom))
            self.y = self._bound(self.y,t,b,self.height/(2*self.zoom))


    @staticmethod
    def _bound(p, lo, hi, half):
        if hi < lo:
            raise ValueError('Reversed world bounds')
        return (lo+hi)/2 if hi-lo < 2*half else min(hi-half,max(lo+half,p))


    def to_screen(self, point):
        x,y = point
        return (x-self.x)*self.zoom+self.width/2, (y-self.y)*self.zoom+self.height/2


    def to_world(self, point):
        x,y = point
        return (x-self.width/2)/self.zoom+self.x, (y-self.height/2)/self.zoom+self.y


if __name__ == '__main__':
    c = Camera(100,80)
    c.follow((100,100),.1,zoom=2)
    assert 0 < c.x < 100 and 1 < c.zoom < 2
    c.follow((100,100),1,bounds=(0,0,10,20))
    assert (c.x,c.y) == (5,10)
    assert c.to_world(c.to_screen((5,10))) == (5,10)


@dataclass
class CameraRig:
    """Optional controller for Camera; extents and velocity use world units."""
    camera: Camera
    dead_zone: tuple = (24, 16)
    look_seconds: float = .18
    look_limit: float = 72
    _zoom: tuple = None

    def tween_zoom(self, target, duration):
        if not 0 < target < float('inf') or not 0 <= duration < float('inf'):
            raise ValueError('Invalid zoom tween')
        if duration == 0:
            self.camera.zoom = target
            self._zoom = None
        else:
            self._zoom = self.camera.zoom, target, duration, 0.0

    def update(self, target, dt, velocity=(0,0), bounds=None, rate=8):
        from two_d_game_math import dead_zone_target, ease
        if not 0 <= dt < float('inf') or not 0 <= self.look_limit < float('inf'):
            raise ValueError('Invalid elapsed time or look limit')
        cam = self.camera
        if self._zoom:
            start, end, duration, elapsed = self._zoom
            elapsed = min(duration, elapsed+dt)
            cam.zoom = start+(end-start)*ease(elapsed/duration)
            self._zoom = None if elapsed >= duration else (start,end,duration,elapsed)
        look = tuple(max(-self.look_limit,min(self.look_limit,v*self.look_seconds)) for v in velocity)
        point = tuple(p+d for p,d in zip(target,look))
        center = dead_zone_target((cam.x,cam.y), point, *self.dead_zone)
        cam.follow(center, dt, bounds=bounds, rate=rate)
        return cam


if __name__ == '__main__':
    rig = CameraRig(Camera(320,180))
    rig.tween_zoom(2,1)
    assert rig.update((0,0),.5).zoom == 1.5
    assert rig.update((0,0),.5,velocity=(300,0)).x > 0
    assert rig.camera.zoom == 2
