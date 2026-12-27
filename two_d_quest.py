"""Offline in-memory objectives and one-time reward claims.
Rewards are identifiers and counts for the caller to apply, not inventory writes.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Objective:
    event: str
    goal: int

    def __post_init__(self):
        if not self.event or type(self.goal) is not int or self.goal < 1:
            raise ValueError('Objective requires an event and a positive goal')


@dataclass(frozen=True)
class Mission:
    key: str
    objectives: tuple
    rewards: tuple = ()

    def __post_init__(self):
        objectives = tuple(self.objectives)
        rewards = tuple((key,amount) for key,amount in self.rewards)
        if not self.key or not objectives or any(not isinstance(o,Objective) for o in objectives):
            raise ValueError('Mission requires a key and objectives')
        if any(not k or type(n) is not int or n < 1 for k,n in rewards):
            raise ValueError('Invalid reward')
        object.__setattr__(self,'objectives',objectives)
        object.__setattr__(self,'rewards',rewards)


class QuestLog:
    def __init__(self):
        self._missions = {}
        self._counts = {}
        self._claimed = set()

    def start(self,mission):
        if mission.key in self._missions:
            return False
        self._missions[mission.key] = mission
        self._counts[mission.key] = [0]*len(mission.objectives)
        return True

    def progress(self,key):
        mission = self._missions[key]
        return tuple((o.event,n,o.goal) for o,n in zip(mission.objectives,self._counts[key]))

    def state(self,key):
        if key in self._claimed:
            return 'claimed'
        return 'complete' if all(n==goal for _,n,goal in self.progress(key)) else 'active'

    def record(self,event,amount=1):
        """Apply a game event; return missions completed by this event."""
        if type(amount) is not int or amount < 1:
            raise ValueError('Expected a positive integer amount')
        completed = []
        for key,mission in self._missions.items():
            if self.state(key) != 'active':
                continue
            counts = self._counts[key]
            for i,objective in enumerate(mission.objectives):
                if objective.event == event:
                    counts[i] = min(objective.goal,counts[i]+amount)
            if self.state(key) == 'complete':
                completed.append(key)
        return tuple(completed)

    def claim(self,key):
        if self.state(key) != 'complete':
            return None
        self._claimed.add(key)
        return self._missions[key].rewards


if __name__ == '__main__':
    log = QuestLog()
    mission = Mission('gate',(Objective('lantern',3),Objective('exit',1)),(('coin',5),))
    assert log.start(mission) and not log.start(mission)
    assert log.record('lantern',7) == () and log.claim('gate') is None
    assert log.progress('gate') == (('lantern',3,3),('exit',0,1))
    assert log.record('exit') == ('gate',)
    assert log.claim('gate') == (('coin',5),) and log.claim('gate') is None
