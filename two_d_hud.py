"""Offline Pillow HUD; draw over a framebuffer and route screen-space taps."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Button:
    action: str
    label: str
    box: tuple


    def contains(self, point):
        x,y = point
        l,t,r,b = self.box
        return l <= x < r and t <= y < b


@dataclass(frozen=True)
class HUD:
    health: float
    max_health: float
    score: int
    touch: tuple = ()
    menu_title: str = ''
    menu: tuple = ()


    def buttons(self):
        return self.menu if self.menu_title else self.touch


    def tap(self, x, y):
        return next((b.action for b in reversed(self.buttons()) if b.contains((x,y))), None)


    def draw(self, image):
        from PIL import ImageDraw
        w,h = image.size
        if w < 80 or h < 64 or self.max_health <= 0:
            raise ValueError('Use a canvas >= 80x64 and positive max_health')
        d = ImageDraw.Draw(image)
        bar = min(w-16,140)
        ratio = min(1,max(0,self.health/self.max_health))
        d.rectangle((8,8,7+bar,21), fill='#43212b', outline='#ffffff')
        fill = round((bar-2)*ratio)
        if fill:
            d.rectangle((9,9,8+fill,20), fill='#54e89a')
        d.text((8,25),f'Score: {self.score}', fill='#ffffff',stroke_width=1,stroke_fill='#111111')
        if self.menu_title:
            d.rectangle((0,0,w-1,h-1),fill='#202334')
            d.text((10,10),self.menu_title,fill='#ffffff')
        for b in self.buttons():
            l,t,r,bot = b.box
            d.rounded_rectangle((l,t,r-1,bot-1),radius=5,fill='#293f62',outline='#a9c6ed')
            d.text(((l+r)//2,(t+bot)//2),b.label,fill='#ffffff',anchor='mm')
        return image


if __name__ == '__main__':
    from PIL import Image
    img = Image.new('RGB',(160,100))
    b = Button('jump','Jump',(100,50,150,95))
    hud = HUD(5,10,7,(b,))
    assert hud.tap(100,50) == 'jump' and hud.tap(150,50) is None
    assert hud.draw(img).getpixel((10,10)) == (84,232,154)
    paused = HUD(5,10,7,(b,),'Paused',(Button('resume','Resume',(20,40,95,90)),))
    assert paused.tap(100,50) is None and paused.tap(25,50) == 'resume'
    paused.draw(img)


@dataclass
class HUDAnimator:
    """Presentation-only animation. Route taps through the current HUD."""
    health: float = None
    opacity: float = 0.0
    rate: float = 9.0

    def draw(self, image, hud, dt, visible=True):
        from dataclasses import replace
        from math import exp, isfinite
        from PIL import Image
        if not isfinite(dt) or dt < 0 or not isfinite(self.rate) or self.rate <= 0:
            raise ValueError('Invalid elapsed time or animation speed')
        weight = 1-exp(-dt*self.rate)
        if self.health is None:
            self.health = hud.health
        self.health += (hud.health-self.health)*weight
        self.opacity += (float(visible)-self.opacity)*weight
        if self.opacity > 0:
            overlay = image.copy()
            replace(hud, health=self.health).draw(overlay)
            image.paste(Image.blend(image,overlay,self.opacity))
        return image


if __name__ == '__main__':
    animator = HUDAnimator()
    animator.draw(Image.new('RGB',(160,100)), HUD(10,10,0), .1)
    animator.draw(Image.new('RGB',(160,100)), HUD(0,10,0), .1, visible=False)
    assert 0 < animator.health < 10 and 0 < animator.opacity < 1
