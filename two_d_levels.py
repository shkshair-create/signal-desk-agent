"""Offline seeded tilemap generator for top-down 2D games."""
from random import Random

class TileMap:
    def __init__(self, rows):
        self.rows = tuple(rows)
        if not self.rows or not self.rows[0] or any(len(r) != len(self.rows[0]) or set(r)-set('#.SE') for r in self.rows):
            raise ValueError('Expected a nonempty rectangular map of # . S E')
        self.width, self.height = len(self.rows[0]), len(self.rows)

    def solid(self, x, y):
        return not (0 <= x < self.width and 0 <= y < self.height) or self.rows[y][x] == '#'

    def rects(self, tile_size):
        if tile_size <= 0:
            raise ValueError('Expected positive tile size')
        return [(x*tile_size,y*tile_size,tile_size,tile_size)
                for y,row in enumerate(self.rows) for x,tile in enumerate(row) if tile == '#']

def generate(width=24, height=16, seed=None, density=.27):
    """Return a bordered map with a guaranteed four-neighbor route S to E."""
    if min(width,height) < 4 or not 0 <= density <= 1:
        raise ValueError('Use dimensions >= 4 and density between 0 and 1')
    rng = Random(seed)
    rows = [['#' if x in (0,width-1) or y in (0,height-1) or rng.random() < density else '.'
             for x in range(width)] for y in range(height)]
    x = y = 1
    while (x,y) != (width-2,height-2):
        rows[y][x] = '.'
        if x < width-2 and (y == height-2 or rng.randrange(2)):
            x += 1
        else:
            y += 1
    rows[1][1], rows[y][x] = 'S','E'
    return TileMap(''.join(row) for row in rows)

if __name__ == '__main__':
    m = generate(10,8,42,1)
    assert m.rows == generate(10,8,42,1).rows and m.solid(-1,0)
    todo, seen = [(1,1)], {(1,1)}
    while todo:
        x,y = todo.pop()
        for p in [(x+1,y),(x-1,y),(x,y+1),(x,y-1)]:
            if p not in seen and not m.solid(*p):
                seen.add(p)
                todo.append(p)
    assert (8,6) in seen and (0,0,16,16) in m.rects(16)


THEMES = {
    'cavern': ('horizontal', ('#252238','#444055','#9bb7bb')),
    'ruins': ('vertical', ('#352c25','#896f55','#d8bd91')),
    'garden': ('mixed', ('#203728','#456940','#bdd784')),
}


def generate_themed(width=24, height=16, seed=None, difficulty=0, theme='cavern'):
    """Build a reproducible map; difficulty 0–1 adds obstacles by column.

    Return (TileMap, palette). Reserved main route always remains open.
    """
    if min(width,height) < 4 or not 0 <= difficulty <= 1:
        raise ValueError('Invalid dimensions or difficulty')
    style,palette = THEMES[theme]
    rng = Random(seed)
    rows = [['#']*width for _ in range(height)]
    route = [(1,1)]
    x = y = 1
    while (x,y) != (width-2,height-2):
        bias = {'horizontal':.72, 'vertical':.28, 'mixed':.5}[style]
        if x < width-2 and (y == height-2 or rng.random() < bias):
            x += 1
        else:
            y += 1
        route.append((x,y))
    for y in range(1,height-1):
        for x in range(1,width-1):
            progress = (x-1)/(width-3)
            density = .12+difficulty*(.18+.42*progress)
            rows[y][x] = '#' if rng.random() < density else '.'
    for x,y in route:
        rows[y][x] = '.'
    rows[1][1],rows[-2][-2] = 'S','E'
    return TileMap(''.join(row) for row in rows),palette


if __name__ == '__main__':
    easy,palette = generate_themed(seed=9,theme='ruins')
    hard,_ = generate_themed(seed=9,difficulty=1,theme='ruins')
    assert len(palette) == 3 and sum(r.count('#') for r in hard.rows) > sum(r.count('#') for r in easy.rows)
    todo, seen = [(1,1)], {(1,1)}
    while todo:
        x,y = todo.pop()
        for point in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if point not in seen and not hard.solid(*point):
                seen.add(point)
                todo.append(point)
    assert (hard.width-2,hard.height-2) in seen
