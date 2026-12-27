"""Offline branching dialogue. Call update(dt) with elapsed seconds."""
from dataclasses import dataclass
from math import isfinite




@dataclass(frozen=True)
class Choice:
    label: str
    target: str = None




@dataclass(frozen=True)
class Line:
    speaker: str
    text: str
    choices: tuple = ()
    next_id: str = None




class Dialogue:
    def __init__(self, lines, start, chars_per_second=30):
        if not isfinite(chars_per_second) or chars_per_second <= 0:
            raise ValueError('Expected a positive finite typing speed')
        self.lines = dict(lines)
        if start not in self.lines or None in self.lines:
            raise ValueError('Invalid start or reserved node ID')
        for line in self.lines.values():
            if line.choices and line.next_id is not None:
                raise ValueError('Use choices or next_id, not both')
            for target in (line.next_id, *(c.target for c in line.choices)):
                if target is not None and target not in self.lines:
                    raise ValueError(f'Unknown node: {target}')
        self.node, self.speed, self.progress = start, chars_per_second, 0.0


    @property
    def line(self):
        return self.lines.get(self.node)


    @property
    def visible_text(self):
        return self.line.text[:int(self.progress)] if self.line else ''


    @property
    def choices(self):
        return self.line.choices if self.line and self.progress >= len(self.line.text) else ()


    def update(self, dt):
        if not isfinite(dt) or dt < 0:
            raise ValueError('Expected finite nonnegative elapsed seconds')
        if self.line:
            self.progress = min(len(self.line.text), self.progress + dt * self.speed)
        return self.visible_text


    def advance(self):
        if not self.line:
            return
        if self.progress < len(self.line.text):
            self.progress = len(self.line.text)
        elif not self.choices:
            self.node, self.progress = self.line.next_id, 0.0


    def choose(self, index):
        options = self.choices
        if not 0 <= index < len(options):
            raise IndexError('Choice is not available')
        self.node, self.progress = options[index].target, 0.0




if __name__ == '__main__':
    story = Dialogue({'a': Line('Guide', 'Hello', (Choice('Go', 'b'),)),
                      'b': Line('Guide', 'Bye')}, 'a', 10)
    assert story.update(.2) == 'He' and not story.choices
    story.advance()
    assert story.visible_text == 'Hello' and story.choices[0].label == 'Go'
    story.choose(0)
    assert story.update(1) == 'Bye'
    story.advance()
    assert story.line is None


@dataclass(frozen=True)
class ConditionalChoice(Choice):
    requires: tuple = ()
    changes: tuple = ()


class StoryDialogue(Dialogue):
    """Choice requirements and assignments are (variable, value) pairs."""
    def __init__(self, lines, start, chars_per_second=30, variables=None):
        super().__init__(lines,start,chars_per_second)
        self.variables = dict(variables or {})

    @property
    def choices(self):
        return tuple(c for c in super().choices if all(
            k in self.variables and self.variables[k] == v for k,v in getattr(c,'requires',())))

    def advance(self):
        if self.line and self.progress >= len(self.line.text) and self.line.choices and not self.choices:
            return
        super().advance()

    def choose(self,index):
        options = self.choices
        if not 0 <= index < len(options):
            raise IndexError('Choice is not available')
        choice = options[index]
        updates = dict(getattr(choice,'changes',()))
        super().choose(index)
        self.variables.update(updates)


if __name__ == '__main__':
    gate = ConditionalChoice('Enter','b',(('key',True),),(('entered',True),))
    story = StoryDialogue({'a':Line('Guard','',(gate,)), 'b':Line('Guard','Inside')},'a')
    story.advance()
    assert not story.choices and story.node == 'a'
    story.variables['key'] = True
    story.choose(0)
    assert story.node == 'b' and story.variables['entered']
