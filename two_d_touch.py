"""Offline landscape touch state. Feed OS pointer events by stable finger ID.
Coordinates are normalized to the game's viewport; x/y increase right/down.
No rendering, device service, or background loop is started by this module.
"""
from math import hypot, isfinite




class TouchControls:
    def __init__(self, aspect=2.0, radius=.10, deadzone=.15):
        if not all(isfinite(v) for v in (aspect, radius, deadzone)) or not (
                aspect > 0 and radius > 0 and 0 <= deadzone < 1):
            raise ValueError('Invalid aspect ratio, radius, or dead zone')
        self.aspect, self.radius, self.deadzone = aspect, radius, deadzone
        self.clear()


    def clear(self):
        """Release all fingers on focus loss or pointer stream reset."""
        self.fingers = {}
        self.stick_id = self.origin = None
        self.axis = (0.0, 0.0)


    def down(self, finger, x, y):
        if finger is None or finger in self.fingers or not (0 <= x <= 1 and 0 <= y <= 1):
            return None
        action = None
        if x < .5 and self.stick_id is None:
            self.stick_id, self.origin = finger, (x, y)
            action = 'stick'
        elif x >= .55 and y >= .5:
            action = 'jump' if x >= .78 else 'action'
        self.fingers[finger] = action
        return action


    def move(self, finger, x, y):
        if finger is None or finger != self.stick_id or not (isfinite(x) and isfinite(y)):
            return
        dx = (x - self.origin[0]) * self.aspect
        dy = y - self.origin[1]
        length = hypot(dx, dy)
        edge = self.radius * self.deadzone
        if length <= edge:
            self.axis = (0.0, 0.0)
        else:
            gain = min(1.0, (length - edge) / (self.radius - edge)) / length
            self.axis = (dx * gain, dy * gain)


    def up(self, finger):
        self.fingers.pop(finger, None)
        if finger == self.stick_id:
            self.stick_id = self.origin = None
            self.axis = (0.0, 0.0)


    cancel = up


    def held(self, action):
        return action in ('jump', 'action') and action in self.fingers.values()




if __name__ == '__main__':
    controls = TouchControls(aspect=1520 / 720)
    assert controls.down(0, .2, .7) == 'stick'
    assert controls.down(1, .9, .8) == 'jump'
    controls.move(0, .35, .7)
    assert controls.axis == (1.0, 0.0) and controls.held('jump')
    controls.cancel(1)
    assert not controls.held('jump') and controls.axis[0] > 0
    controls.clear()
    assert controls.axis == (0.0, 0.0) and not controls.fingers


class Gestures:
    """Independent recognizer for pointers not captured by game buttons.

    Positions are normalized viewport coordinates; times are monotonic seconds.
    Move returns incremental pinch scale or None; up returns a swipe or None.
    """
    def __init__(self, aspect=2.0):
        if not isfinite(aspect) or aspect <= 0:
            raise ValueError('Invalid aspect ratio')
        self.aspect = aspect
        self.clear()

    def clear(self):
        self.points, self.starts, self.paired = {}, {}, set()

    def down(self, finger, x, y, seconds):
        if finger in self.points or len(self.points) == 2 or not all(map(isfinite,(x,y,seconds))):
            return
        self.points[finger] = (x,y)
        self.starts[finger] = (x,y,seconds)
        if len(self.points) == 2:
            self.paired.update(self.points)

    def _span(self):
        (x,y),(a,b) = self.points.values()
        return hypot((x-a)*self.aspect,y-b)

    def move(self, finger, x, y):
        if finger not in self.points or not all(map(isfinite,(x,y))):
            return None
        paired = len(self.points) == 2
        before = self._span() if paired else 0
        self.points[finger] = (x,y)
        after = self._span() if paired else 0
        return after/before if min(before,after) > .005 else None

    def cancel(self,finger):
        self.points.pop(finger,None)
        self.starts.pop(finger,None)
        self.paired.discard(finger)

    def up(self,finger,x,y,seconds):
        start = self.starts.get(finger)
        paired = finger in self.paired
        self.cancel(finger)
        if not start or paired or not all(map(isfinite,(x,y,seconds))):
            return None
        a,b,t = start
        dx,dy = (x-a)*self.aspect,y-b
        if not 0 <= seconds-t <= .45 or hypot(dx,dy) < .10:
            return None
        return ('right' if dx > 0 else 'left') if abs(dx) >= abs(dy) else ('down' if dy > 0 else 'up')


if __name__ == '__main__':
    g = Gestures()
    g.down(0,.25,.5,0)
    assert g.up(0,.5,.5,.2) == 'right'
    g.down(0,.25,.5,1)
    g.down(1,.5,.5,1)
    assert g.move(1,.75,.5) == 2
    assert g.up(1,.75,.5,1.2) is None
