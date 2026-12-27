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
