"""Lantern Trail: an offline sample, not an agent skill or background job.

python two_d_demo_game.py            # desktop preview (Tkinter + Pillow)
python two_d_demo_game.py --selftest # headless simulation and render check
Arrows/A/D move, Space jumps, Enter starts/interacts, Esc pauses, R restarts after game over. The desktop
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
from two_d_scene import SceneManager
from two_d_quest import Mission, Objective, QuestLog
from two_d_game_math import ease, jump_parameters, projectile_arc

WIDTH, HEIGHT = 640, 360
DT = 1 / 60
LANTERN = Item('lantern', 8)
MISSION = 'lantern_gate'
GOAL = 3


class Demo:
    def __init__(self, seed=12):
        self.scenes = SceneManager()
        self.reset_run(seed)

    def reset_run(self, seed=12):
        self.seed = seed
        self.quests = QuestLog()
        self.quests.start(Mission(MISSION,(Objective('lantern',GOAL),),(('gate_key',1),)))
        self.gate_unlocked = False
        level,palette = generate_themed(24,8,seed,.45,'cavern')
        self.palette = palette
        floor = [282 + (16 if level.solid(x,3) else 0) for x in range(level.width)]
        self.width = (len(floor)-1)*64
        self.surfaces = tuple(Surface(i*64,(i+1)*64,a,b) for i,(a,b) in enumerate(zip(floor,floor[1:])) if i != 13)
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

    @property
    def quest_count(self):
        return self.quests.progress(MISSION)[0][1]

    def step(self, direction=0, jump=False, interact=False, pause=False, restart=False):
        scene = self.scenes.current
        if self.scenes.pending is None:
            if scene == 'menu' and interact:
                self.scenes.request('gameplay')
            elif scene == 'gameplay' and pause:
                self.scenes.request('pause')
            elif scene == 'pause' and (pause or interact):
                self.scenes.request('gameplay')
            elif scene == 'game_over' and (restart or interact):
                self.scenes.request('gameplay')
        changed = self.scenes.tick(DT)
        if changed == ('game_over','gameplay'):
            self.reset_run(self.seed)
        if not self.scenes.playing or scene != 'gameplay':
            return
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
            p.x,p.y,p.vy,p.grounded = 160,230,0,False
            if not self.health:
                self.scenes.request('game_over')
            return
        cx,cy = p.x+p.w/2,p.y+p.h/2
        for x,y in list(self.items.items()):
            if abs(cx-x)<23 and abs(cy-y)<34 and self.bag.pickup(LANTERN)==0:
                del self.items[x]
                self.score += 1
                if MISSION in self.quests.record('lantern'):
                    rewards = self.quests.claim(MISSION)
                    self.gate_unlocked = dict(rewards or ()).get('gate_key',0) > 0
        self.won = cx >= self.exit and self.gate_unlocked
        if self.won:
            self.scenes.request('game_over')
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
        d.rectangle((x,y,x+15,y+48),fill='#7ae1ac' if self.gate_unlocked else '#cc927a')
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
        scene = self.scenes.current
        if scene == 'gameplay':
            d.text((20,335),'Arrows / A,D: Move    Space: Jump    Enter: Talk    Esc: Pause',fill='white')
            self.hud.draw(image,HUD(self.health,100,self.score),DT)
            d = ImageDraw.Draw(image)
            d.rounded_rectangle((444,8,624,54),radius=9,fill='#151526',outline='#93896c')
            d.text((454,15),'LANTERN QUEST',fill='#ffd36b')
            label = 'Gate unlocked' if self.gate_unlocked else '%d / %d lanterns' % (self.quest_count,GOAL)
            d.text((454,33),label,fill='white')
        else:
            image = Image.blend(image,Image.new('RGB',image.size,'#090e1b'),.65)
            d = ImageDraw.Draw(image)
            title,sub,hint = {
                'menu': ('LANTERN TRAIL','Recover three lanterns to unlock the gate.','ENTER or click to begin'),
                'pause': ('PAUSED','Lanterns recovered: %d / %d' % (self.quest_count,GOAL),'ESC, ENTER or click to resume'),
                'game_over': (('TRAIL COMPLETE' if self.won else 'GAME OVER'),
                              ('The lanterns opened the gate.' if self.won else 'The Keeper offers another attempt.'),
                              'R, ENTER or click to replay'),
            }[scene]
            d.rounded_rectangle((108,99,532,251),radius=20,fill='#151b30',outline='#8f7b50',width=2)
            d.text((320,137),title,fill='#ffd36b',anchor='mm')
            d.text((320,172),sub,fill='#eff1fa',anchor='mm')
            d.text((320,214),hint,fill='#adbed8',anchor='mm')
        if self.scenes.fade:
            image = Image.blend(image,Image.new('RGB',image.size,'#090e1b'),self.scenes.fade)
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
        if game.scenes.current != 'gameplay':
            pressed.add('return')
            return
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
        direction = int(bool(held & {'right','d'}))-int(bool(held & {'left','a'}))
        game.step(direction,'space' in pressed,'return' in pressed,
                  'escape' in pressed,'r' in pressed)
        pressed.clear()
        canvas.photo = ImageTk.PhotoImage(game.render())
        canvas.itemconfigure(frame,image=canvas.photo)
        root.after(16,tick)
    tick()
    root.mainloop()


def selftest():
    game = Demo()
    assert game.scenes.current == 'menu' and game.render().size == (WIDTH,HEIGHT)
    game.step(interact=True)
    assert game.scenes.fade > 0
    for _ in range(20):
        game.step()
    assert game.scenes.playing
    game.step(pause=True)
    for _ in range(20):
        game.step(1)
    assert game.scenes.current == 'pause'
    paused_x = game.player.x
    game.step(1)
    assert game.player.x == paused_x
    game.step(pause=True)
    for _ in range(20):
        game.step()
    assert game.scenes.playing
    for index,(x,y) in enumerate(list(game.items.items())[:GOAL],1):
        game.player.x,game.player.y = x-game.player.w/2,y-game.player.h/2
        game.player.vy,game.player.grounded = 0,False
        game.step()
        assert game.quest_count == index
        assert game.gate_unlocked == (index == GOAL)
    assert game.quests.state(MISSION) == 'claimed'
    game.player.x = game.exit
    game.step()
    for _ in range(20):
        game.step()
    assert game.won and game.scenes.current == 'game_over'
    game.step(restart=True)
    for _ in range(20):
        game.step()
    assert game.scenes.playing and game.quest_count == 0 and not game.gate_unlocked
    game.health,game.player.y = 20,HEIGHT+60
    game.step()
    for _ in range(20):
        game.step()
    assert not game.won and game.scenes.current == 'game_over'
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
