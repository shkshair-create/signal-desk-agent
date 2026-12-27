"""Offline, in-memory campaign progression; no save system or file writes."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Level:
    key: str
    stars_required: int = 0


class Progression:
    """Sequential levels require the previous clear and enough total stars.

    A replay can improve a level's best rating but never adds duplicate stars.
    The game supplies the earned rating for a successful clear (1 to 3).
    """
    def __init__(self,levels):
        self.levels = tuple(levels)
        self._index = {level.key:i for i,level in enumerate(self.levels)}
        if not self.levels or len(self._index)!=len(self.levels):
            raise ValueError('Expected at least one level and unique keys')
        for i,level in enumerate(self.levels):
            if not level.key or type(level.stars_required) is not int or not 0 <= level.stars_required <= i*3:
                raise ValueError('Invalid or unreachable star threshold')
        self._best = {}

    @property
    def total_stars(self):
        return sum(self._best.values())

    def stars(self,key):
        if key not in self._index:
            raise KeyError(key)
        return self._best.get(key,0)

    def unlocked(self,key):
        i = self._index[key]
        return (i == 0 or self.stars(self.levels[i-1].key)>0) and self.total_stars >= self.levels[i].stars_required

    def available(self):
        return tuple(level.key for level in self.levels if self.unlocked(level.key))

    def clear(self,key,stars):
        """Record a best rating and return newly unlocked level IDs."""
        if type(stars) is not int or not 1 <= stars <= 3:
            raise ValueError('A clear earns 1 to 3 stars')
        if not self.unlocked(key):
            raise ValueError('Level is locked')
        before = set(self.available())
        self._best[key] = max(self.stars(key),stars)
        return tuple(level for level in self.available() if level not in before)


if __name__ == '__main__':
    game = Progression((Level('trail'),Level('cave',2),Level('gate',5)))
    assert game.available() == ('trail',)
    assert game.clear('trail',1) == ()
    assert game.clear('trail',2) == ('cave',)
    assert game.clear('trail',1) == () and game.total_stars == 2
    assert game.clear('cave',3) == ('gate',) and game.total_stars == 5
