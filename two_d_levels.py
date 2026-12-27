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
