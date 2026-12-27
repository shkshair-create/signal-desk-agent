"""Offline storyboard to MP4. Importable 24/7 when Python, Pillow and FFmpeg
are available; does not start a service or change the bot or its schedule.
"""
from pathlib import Path
import subprocess
import tempfile
import wave
import shutil
from PIL import Image
from two_d_graphics import card,shape,title
from two_d_materials import texture
from two_d_lighting import light,shadow
from two_d_sounds import synthesize


def render(scenes, output, fps=24):
    scenes=list(scenes)
    if not scenes or not isinstance(fps,int) or not 1 <= fps <= 60 or 48000 % fps:
        raise ValueError('scenes required; FPS must divide 48000')
    output=Path(output).resolve(); size=(720,1280); frame=0
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        with wave.open(str(tmp/'audio.wav'),'wb') as audio:
            audio.setparams((1,2,48000,0,'NONE','not compressed'))
            for j,scene in enumerate(scenes):
                n=round(float(scene.get('seconds',2))*fps)
                if not 1 <= n <= 120*fps:
                    raise ValueError('scene duration out of range')
                synthesize(scene.get('sfx','ambience'),tmp/'effect.wav',max(0.04,n/fps))
                samples=n*48000//fps
                with wave.open(str(tmp/'effect.wav'),'rb') as effect:
                    audio.writeframes(effect.readframes(samples).ljust(samples*2,b'\0'))
                bg=Image.blend(card(size),texture(scene.get('material','cloth'),size,j),0.35)
                for i in range(n):
                    t=i/max(1,n-1); eased=t*t*(3-2*t); y=620+round(70*(1-eased))
                    im=light(bg,(round(240+220*eased),430),i/fps)
                    box=(54,y-100,666,y+100); im=shadow(im,box)
                    shape(im,box,'#26344f'); title(im,scene['text'],(360,y),48)
                    im.save(tmp/f'{frame:08d}.png'); frame+=1
        subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-framerate',str(fps),
                        '-i',str(tmp/'%08d.png'),'-i',str(tmp/'audio.wav'),'-c:v','libx264',
                        '-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(tmp/'out.mp4')],check=True)
        shutil.move(str(tmp/'out.mp4'),str(output))
    return output


if __name__ == '__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--demo',action='store_true')
    if p.parse_args().demo:
        render([dict(text='Signal Desk',material='metal',sfx='riser',seconds=1),
                dict(text='Offline 2D',material='glass',sfx='impact',seconds=1)],'two_d_edit_demo.mp4',fps=12)
