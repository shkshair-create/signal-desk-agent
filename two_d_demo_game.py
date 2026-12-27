"""Lantern Trail: an offline sample, not an agent skill or background job.

python two_d_demo_game.py            # desktop preview (Tkinter + Pillow)
python two_d_demo_game.py --selftest # headless simulation and render check
Arrows/A/D move, Space jumps, Enter interacts, R restarts. The desktop
mouse emulates one touch; adapters can forward independent finger IDs.
"""
from math import sin
from PIL import Image, ImageDraw
from two_d_physics import PlatformBody, Surface
from two_d_camera import Camera, CameraRig
from two_d_levels import generate_themed
from two_d_hud import HUD, HUDAnimator
from two_d_dialogue import Choice, Line, StoryDialogue
from two_d_inventory import Item, WeightedInventory
from two_d_touch import TouchControls
from two_d_game_math import ease, jump_parameters, projectile_arc

WIDTH, HEIGHT = 640, 360
DT = 1 / 60
LANTERN = Item('lantern', 8)


class Demo:
    def __init__(self, seed=12):
        level,palette = generate_themed(24,8,seed,.45,'cavern')
        self.palette = palette
        floor = [282 + (16 if level.solid(x,3) else 0) for x in range(level.width)]
        self.width = (len(floor)-1)*64
        self.surfaces = tuple(Surface(i*64,(i+1)*64,a,b) for i,(a,b) in enumerate(zip(floor,floor[1:])))
        self.items = {i*64: floor[i]-13 for i in (4,8,12,16,20)}
        self.exit = self.width-48
        self.player = PlatformBody(24,230,20,26)
        self.rig = CameraRig(Camera(WIDTH,HEIGHT,WIDTH/2,HEIGHT/2))
        self.rig.tween_zoom(1.05,1)
        self.hud = HUDAnimator()
        self.bag = WeightedInventory(3,8,{'lantern':1})
        self.touch = TouchControls(aspect=WIDTH/HEIGHT)
        self.story = StoryDialogue({
            'intro': Line('Keeper','Collect three lanterns and reach the gate.',next_id='tip'),
            'tip': Line('Keeper','Follow the trail. Jump onto the floating ledge.',(Choice('Continue'),)),
        },'intro',38)
        self.health = 100
        self.time = 0.0
        self.score = 0
        self.won = False
        self.jump_speed,self.gravity = jump_parameters(65,.35)

    def step(self, direction=0, jump=False, interact=False):
        self.time += DT
        self.story.update(DT)
        if interact:
            if self.story.choices:
                self.story.choose(0)
            else:
                self.story.advance()
        if self.won:
            return
        p = self.player
        p.vx = 172*max(-1,min(1,direction or self.touch.axis[0]))
        if jump or self.touch.held('jump'):
            p.jump(self.jump_speed)
        ledge = Surface(345,435,237,237)
        platform = self.mover()
        p.step_platforms(DT,surfaces=(*self.surfaces,ledge,platform),gravity=self.gravity)
        p.x = max(0,min(self.width-p.w,p.x))
        if p.y > HEIGHT+40:
            self.health = max(0,self.health-20)
            p.x,p.y,p.vy,p.grounded = 24,230,0,False
        cx,cy = p.x+p.w/2,p.y+p.h/2
        for x,y in list(self.items.items()):
            if abs(cx-x)<23 and abs(cy-y)<34 and self.bag.pickup(LANTERN)==0:
                del self.items[x]
                self.score += 1
        self.won = cx >= self.exit and self.score >= 3
        self.rig.update((cx,HEIGHT/2),DT,(p.vx,0),(0,0,self.width,HEIGHT))

    def mover(self):
        offset = 20*sin(self.time*2)
        velocity = (20*sin((self.time+DT)*2)-offset)/DT
        return Surface(605,695,228+offset,228+offset,vy=velocity)

    def render(self):
        image = Image.new('RGB',(WIDTH,HEIGHT),self.palette[0])
        d = ImageDraw.Draw(image)
        screen = self.rig.camera.to_screen
        for s in self.surfaces:
            a,b = screen((s.left,s.y_left)),screen((s.right,s.y_right))
            d.polygon((a,b,(b[0],HEIGHT),(a[0],HEIGHT)),fill=self.palette[1])
            d.line((a,b),fill=self.palette[2],width=2)
        for s in (Surface(345,435,237,237),self.mover()):
            d.line((screen((s.left,s.y_left)),screen((s.right,s.y_right))),fill='#9ed5ef',width=5)
        for x,y in self.items.items():
            sx,sy = screen((x,y))
            radius = 4+3*ease(abs(sin(self.time*3)))
            d.ellipse((sx-radius,sy-radius,sx+radius,sy+radius),fill='#ffd36b')
        x,y = screen((self.exit,243))
        d.rectangle((x,y,x+15,y+48),fill='#7ae1ac' if self.score>=3 else '#cc927a')
        p = self.player
        if p.grounded:
            for point in projectile_arc((p.x+p.w/2,p.y+p.h/2),(p.vx or 130,-self.jump_speed),.45,12,self.gravity):
                a,b = screen(point)
                d.ellipse((a-1,b-1,a+1,b+1),fill='#809ab9')
        a,b = screen((p.x,p.y)),screen((p.x+p.w,p.y+p.h))
        d.rectangle((*a,*b),fill='#e2f1ff')
        if self.story.line:
            d.rounded_rectangle((20,77,620,126),radius=8,fill='#151526')
            d.text((30,86),self.story.line.speaker+': '+self.story.visible_text,fill='white')
            d.text((30,106),'Enter / Action to continue',fill='#bac7dc')
        d.text((20,335),'Arrows / A,D: Move   Space: Jump   Enter: Talk   R: Restart',fill='white')
        d.text((WIDTH-190,16),'Lanterns: %d / 3' % self.score,fill='#ffd36b')
        if self.won:
            d.rounded_rectangle((150,140,490,200),radius=10,fill='#18392c')
            d.text((182,164),'Trail complete!  Press R to replay.',fill='white')
        self.hud.draw(image,HUD(self.health,100,self.score),DT)
        return image


def play():
    import tkinter as tk
    from PIL import ImageTk
    root = tk.Tk()
    root.title('Lantern Trail')
    canvas = tk.Canvas(root,width=WIDTH,height=HEIGHT,highlightthickness=0)
    canvas.pack()
    frame = canvas.create_image(0,0,anchor='nw')
    game = Demo()
    held,pressed = set(),set()

    def key_down(event):
        key = event.keysym.lower()
        if key not in held:
            pressed.add(key)
        held.add(key)

    def blur(event):
        held.clear()
        pressed.clear()
        game.touch.clear()

    def pointer_down(event):
        action = game.touch.down(0,event.x/WIDTH,event.y/HEIGHT)
        if action == 'action':
            pressed.add('return')

    root.bind('<KeyPress>',key_down)
    root.bind('<KeyRelease>',lambda e: held.discard(e.keysym.lower()))
    root.bind('<FocusOut>',blur)
    canvas.bind('<ButtonPress-1>',pointer_down)
    canvas.bind('<B1-Motion>',lambda e: game.touch.move(0,e.x/WIDTH,e.y/HEIGHT))
    root.bind('<ButtonRelease-1>',lambda e: game.touch.up(0))

    def tick():
        nonlocal game
        if 'r' in pressed:
            game = Demo()
        direction = int(bool(held & {'right','d'}))-int(bool(held & {'left','a'}))
        game.step(direction,'space' in pressed,'return' in pressed)
        pressed.clear()
        canvas.photo = ImageTk.PhotoImage(game.render())
        canvas.itemconfigure(frame,image=canvas.photo)
        root.after(16,tick)
    tick()
    root.mainloop()


def selftest():
    game = Demo()
    game.step(interact=True)
    game.step(interact=True)
    assert game.story.line.speaker == 'Keeper'
    game.touch.down(1,.2,.7)
    game.touch.move(1,.36,.7)
    assert game.touch.axis[0] > 0
    for _ in range(720):
        game.step()
        if game.won:
            break
    assert game.won and game.score >= 3 and game.bag.weight == game.score
    assert game.render().size == (WIDTH,HEIGHT)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selftest',action='store_true')
    args = parser.parse_args()
    if args.selftest:
        selftest()
        print('Lantern Trail selftest passed')
    else:
        play()
