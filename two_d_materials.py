"""Deterministic procedural cloth, wood, metal and glass textures."""
import math
import random
from PIL import Image

PALETTE = {'cloth':(68,87,128),'wood':(133,83,48),'metal':(141,148,158),'glass':(50,106,128)}


def texture(kind, size, seed=0):
    base = PALETTE[kind]
    rng = random.Random(seed)
    w,h = size
    im = Image.new('RGB',size)
    pixels = im.load()
    for y in range(h):
        row = rng.uniform(-8,8)
        for x in range(w):
            n = rng.uniform(-5,5)
            if kind == 'cloth':
                v = 9*math.sin(x*2.1)+8*math.cos(y*2.1)
            elif kind == 'wood':
                v = 16*math.sin(y*0.25+2*math.sin(x*0.018))+7*math.sin(y*1.9+x*0.025)
            elif kind == 'metal':
                v = 38*math.exp(-((x/max(w,1)-0.55)/0.22)**2)+row
            else:
                u = x/max(w,1)+0.28*y/max(h,1)
                v = 75*math.exp(-((u-0.45)/0.035)**2)+25*math.exp(-((u-0.55)/0.14)**2)-n*0.8
            pixels[x,y] = tuple(max(0,min(255,int(c+v+n))) for c in base)
    return im


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(); p.add_argument('--demo',action='store_true')
    if p.parse_args().demo:
        out = Image.new('RGB',(360,640));
        for i, kind in enumerate(PALETTE):
            out.paste(texture(kind,(360,160)),(0,i*160))
        out.save('two_d_materials_demo.png')
