"""Offline glow, rays, vignette, flicker, shadows and highlights."""
import math
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageOps


def light(im, center, time=0.0, strength=0.65):
    im = im.convert('RGB')
    w,h = im.size; x,y = center
    r = max(8,min(w,h)//5)
    mask = Image.new('L',im.size)
    d = ImageDraw.Draw(mask)
    pulse = max(0,min(1,strength*(0.88+0.08*math.sin(time*19)+0.04*math.sin(time*53))))
    for i in range(9):
        a = i*2*math.pi/9
        d.polygon([(x,y),(x+3*r*math.cos(a),y+3*r*math.sin(a)),
                   (x+3*r*math.cos(a+0.08),y+3*r*math.sin(a+0.08))],fill=int(110*pulse))
    d.ellipse((x-r,y-r,x+r,y+r), fill=int(240*pulse))
    mask = mask.filter(ImageFilter.GaussianBlur(r/4))
    glow = Image.composite(Image.new('RGB',im.size,(255,202,148)),Image.new('RGB',im.size),mask)
    out = ImageChops.screen(im,glow)
    edge = ImageOps.invert(Image.radial_gradient('L')).resize(im.size).point(lambda p: min(255,105+p))
    return ImageChops.multiply(out,edge.convert('RGB'))


def shadow(im, box, offset=(8,12), blur=15):
    mask = Image.new('L',im.size)
    x,y = offset
    ImageDraw.Draw(mask).rounded_rectangle((box[0]+x,box[1]+y,box[2]+x,box[3]+y),16,fill=155)
    return Image.composite(Image.new('RGB',im.size),im.convert('RGB'),mask.filter(ImageFilter.GaussianBlur(blur)))


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(); p.add_argument('--demo',action='store_true')
    if p.parse_args().demo:
        im = shadow(Image.new('RGB',(360,640),'#535763'),(40,260,320,400))
        light(im,(180,260),0.3).save('two_d_lighting_demo.png')
