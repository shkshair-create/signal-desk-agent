"""Offline realistic 3D-feel video from stills; not a 3D game or character animator."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

FPS = 30
SIZE = (1080, 1920)
NAMES = 'start closeup sprint feet leap aerial landing street finish'.split()


ORIGINALS = ["photo-0169ac92.jpg","photo-cc975b0d.jpg","photo-2e43bc4c.jpg","photo-17e87c15.jpg","photo-86cc227d.jpg","photo-1c8daec0.jpg","photo-1b8bb19d.jpg","photo-895956b0.jpg","photo-d9920e9e.jpg"]


def render(folder, output):
    folder = Path(folder)
    frames = []
    for i, name in enumerate(NAMES, 1):
        matches = [p for p in folder.glob(f'{i:02d}_{name}.*')
                   if p.suffix.lower() in {'.jpg', '.jpeg', '.png'}]
        original = folder / ORIGINALS[i-1]
        if not matches and original.is_file():
            matches = [original]
        if len(matches) != 1:
            raise ValueError(f'Expected one image for {i:02d}_{name}')
        frames.append(matches[0])
    # 8 × 80 + 104 − 8 × 18 = 600 frames (20 seconds).
    with tempfile.TemporaryDirectory() as temp:
        clips = []
        for i, path in enumerate(frames):
            count = 104 if i == 8 else 80
            smooth = f'(1-cos(PI*on/{count-1}))/2'
            zoom = f'1.04+0.07*{smooth}'
            pan = f'0.5+{0.24 if i % 2 else -0.24}*{smooth}'
            filt = ('scale=3240:5760:force_original_aspect_ratio=increase,crop=3240:5760,'
                    f'zoompan=z={zoom}:x=(iw-iw/zoom)*({pan}):y=(ih-ih/zoom)*0.48:'
                    f'd={count}:s=1080x1920:fps=30,'
                    'colorbalance=rs=0.025:bs=-0.025:rm=0.02:bm=-0.02,format=yuv420p')
            clip = Path(temp) / f'{i}.mp4'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(path),
                            '-filter_threads','2','-vf',filt,'-an','-c:v','libx264',
                            '-preset','fast','-crf','18',str(clip)], check=True)
            clips.append(clip)
        args = ['ffmpeg','-nostdin','-v','error','-y']
        for clip in clips:
            args += ['-i', str(clip)]
        chain = []
        for i in range(1,9):
            prev = '[0:v]' if i == 1 else f'[x{i-1}]'
            chain.append(f'{prev}[{i}:v]xfade=transition=fade:duration=0.6:offset={i*62/30:.9f}[x{i}]')
        subprocess.run(args + ['-filter_complex_threads','2','-filter_complex',';'.join(chain),
                       '-map','[x8]','-frames:v','600','-an','-c:v','libx264','-preset','fast',
                       '-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(output)], check=True)


def selftest(output):
    result = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
                        '-of','json',str(output)]))['streams']
    if len(result) != 1:
        raise ValueError('Expected a single silent video stream')
    v = result[0]
    if (v['width'],v['height']) != SIZE or v['codec_name'] != 'h264' or v['avg_frame_rate'] != '30/1' or int(v['nb_frames']) != 600 or float(v['duration']) != 20:
        raise ValueError('Expected 600 H.264 frames, 1080x1920, at 30 fps')
    print(f"ffprobe: {v['duration']}s, {v['width']}x{v['height']}, {v['nb_frames']} frames")
    print('Verified: 20 seconds, 1080x1920, 30 fps, silent H.264')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--selftest', action='store_true')
    args = parser.parse_args()
    render(args.folder, args.output)
    if args.selftest:
        selftest(args.output)
