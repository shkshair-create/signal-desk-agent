"""Offline scene lifecycle and renderer-neutral fade progress.
The game owns input, rendering, and simulation; call tick with elapsed seconds.
"""
from math import isfinite
from two_d_game_math import ease


class SceneManager:
    routes = {
        'menu': frozenset(('gameplay',)),
        'gameplay': frozenset(('pause','game_over','menu')),
        'pause': frozenset(('gameplay','menu')),
        'game_over': frozenset(('gameplay','menu')),
    }

    def __init__(self):
        self.current = 'menu'
        self.pending = None
        self.elapsed = self.duration = 0.0

    @property
    def playing(self):
        return self.current == 'gameplay' and self.pending is None

    @property
    def fade(self):
        """Overlay opacity: 0 transparent, 1 fully covered."""
        if self.pending is None:
            return 0.0
        progress = self.elapsed/self.duration
        return ease(1-abs(2*progress-1))

    def request(self, target, duration=.25):
        if not isfinite(duration) or duration < 0:
            raise ValueError('Expected finite nonnegative duration')
        if self.pending is not None or target not in self.routes[self.current]:
            return False
        if duration == 0:
            self.current = target
        else:
            self.pending = target
            self.elapsed,self.duration = 0.0,duration
        return True

    def tick(self, dt):
        """Return (previous, current) once when the new scene is entered."""
        if not isfinite(dt) or dt < 0:
            raise ValueError('Expected finite nonnegative elapsed seconds')
        if self.pending is None:
            return None
        self.elapsed = min(self.duration,self.elapsed+dt)
        changed = None
        if self.elapsed >= self.duration/2 and self.current != self.pending:
            changed = self.current,self.pending
            self.current = self.pending
        if self.elapsed >= self.duration:
            self.pending = None
        return changed


if __name__ == '__main__':
    scenes = SceneManager()
    assert not scenes.request('pause') and scenes.request('gameplay',1)
    assert scenes.tick(.25) is None and scenes.fade == .5
    assert scenes.tick(.25) == ('menu','gameplay') and scenes.fade == 1
    assert scenes.tick(.5) is None and scenes.playing
    assert scenes.request('pause',0) and not scenes.playing
    assert scenes.request('gameplay',0) and scenes.request('game_over',0)
    assert scenes.current == 'game_over'
