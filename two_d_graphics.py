"""Offline 2D graphics, importable on demand 24/7."""
from PIL import Image, ImageDraw, ImageFont


def card(size, top=(18, 26, 48), bottom=(50, 18, 62)):
    im = Image.new('RGB', size)
    d = ImageDraw.Draw(im)
    for y in range(size[1]):
        t = y / max(1, size[1] - 1)
        d.line((0, y, size[0], y), fill=tuple(round(a+(b-a)*t) for a,b in zip(top,bottom)))
    return im


def shape(im, box, color, kind='rectangle'):
    d = ImageDraw.Draw(im)
    if kind == 'ellipse':
        d.ellipse(box, fill=color)
    else:
        d.rounded_rectangle(box, radius=16, fill=color)
    return im


def title(im, text, xy, size=40, color='white', font=None):
    try:
        f = ImageFont.truetype(font or 'DejaVuSans.ttf', size)
    except OSError:
        f = ImageFont.load_default()
    ImageDraw.Draw(im).multiline_text(xy,text,font=f,fill=color,anchor='mm',align='center')
    return im


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(); p.add_argument('--demo', action='store_true')
    if p.parse_args().demo:
        im = card((360,640)); shape(im,(28,250,332,390),'#354b70'); title(im,'Graphics',(180,320))
        im.save('two_d_graphics_demo.png')
