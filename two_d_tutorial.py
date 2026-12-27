"""Offline contextual tutorial state; no rendering or persistent storage."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Hint:
    key: str
    text: str
    requires: tuple = ()


class Tutorial:
    """Call encounter on a mechanic event; one hint is active at a time.

    A hint is marked seen when it becomes active, not when it gets queued.
    Keep this object alive across levels to suppress repeats for the session.
    """
    def __init__(self,hints):
        hints = tuple(hints)
        self._hints = {hint.key:hint for hint in hints}
        if len(self._hints) != len(hints) or any(not h.key or not h.text for h in hints):
            raise ValueError('Expected unique hint keys and nonempty text')
        if any(key not in self._hints for h in hints for key in h.requires):
            raise ValueError('Unknown hint prerequisite')
        resolved = set()
        while True:
            ready = {h.key for h in hints if set(h.requires) <= resolved}
            if ready == resolved:
                break
            resolved = ready
        if len(resolved) != len(hints):
            raise ValueError('Hint prerequisites contain a cycle')
        self._seen = set()
        self._pending = []
        self.active = None

    @property
    def seen(self):
        return frozenset(self._seen)

    def encounter(self,key):
        if key in self._hints and key not in self._seen and key not in self._pending:
            self._pending.append(key)
        return self._show_next()

    def dismiss(self):
        self.active = None
        return self._show_next()

    def _show_next(self):
        if self.active is None:
            for key in self._pending:
                hint = self._hints[key]
                if set(hint.requires) <= self._seen:
                    self._pending.remove(key)
                    self._seen.add(key)
                    self.active = hint
                    break
        return self.active


if __name__ == '__main__':
    tutorial = Tutorial((Hint('jump','Press Jump'),Hint('ledge','Jump to the ledge',('jump',))))
    assert tutorial.encounter('ledge') is None and not tutorial.seen
    assert tutorial.encounter('jump').key == 'jump'
    assert tutorial.encounter('jump').key == 'jump'
    assert tutorial.dismiss().key == 'ledge'
    assert tutorial.dismiss() is None and tutorial.encounter('ledge') is None
