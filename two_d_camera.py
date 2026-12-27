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
