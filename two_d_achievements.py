"""Offline session badges, reusing the existing quest objective tracker.
The game reports successful jumps, pickups, damage and completed runs.
No rendering, notifications or persistence are performed by this module.
"""
from two_d_quest import Mission, Objective, QuestLog


class Achievements:
    titles = {'first_jump':'First Jump', 'all_lanterns':'All Lanterns',
              'no_damage':'No Damage Run'}

    def __init__(self, lantern_total):
        if type(lantern_total) is not int or lantern_total <= 0:
            raise ValueError('Expected a positive lantern total')
        self.lantern_total = lantern_total
        self._badges = QuestLog()
        for key in self.titles:
            self._badges.start(Mission(key,(Objective(key,1),)))
        self.begin_run()

    def begin_run(self):
        self._run = QuestLog()
        self._run.start(Mission('lanterns',(Objective('lantern',self.lantern_total),)))
        self._damaged = False
        self._ended = False

    def record(self,event,amount=1):
        """Return newly unlocked badge IDs; finish means successful completion."""
        if event not in ('jump','lantern','damage','finish','fail'):
            raise ValueError('Unknown achievement event')
        if type(amount) is not int or amount < 1:
            raise ValueError('Expected a positive integer amount')
        if self._ended:
            return ()
        if event == 'jump':
            return self._badges.record('first_jump')
        if event == 'lantern' and self._run.record('lantern',amount):
            return self._badges.record('all_lanterns')
        if event == 'damage':
            self._damaged = True
        if event in ('finish','fail'):
            self._ended = True
            if event == 'finish' and not self._damaged:
                return self._badges.record('no_damage')
        return ()

    @property
    def unlocked(self):
        return tuple(key for key in self.titles if self._badges.state(key)=='complete')

    @property
    def lantern_progress(self):
        _,count,goal = self._run.progress('lanterns')[0]
        return count,goal


if __name__ == '__main__':
    badges = Achievements(5)
    assert badges.record('jump') == ('first_jump',) and badges.record('jump') == ()
    assert badges.record('lantern',3) == () and badges.lantern_progress == (3,5)
    badges.record('damage')
    assert badges.record('finish') == ()
    badges.begin_run()
    assert badges.lantern_progress == (0,5)
    assert badges.record('lantern',5) == ('all_lanterns',)
    assert badges.record('finish') == ('no_damage',)
    assert badges.record('finish') == () and len(badges.unlocked) == 3
