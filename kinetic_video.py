"""Offline vertical MP4 skills for Signal Desk. Python 3.9+, FFmpeg/libass/libx264.

python3 kinetic_video.py title "Apni kahani sunao" kinetic-title.mp4
python3 kinetic_video.py captions '[{"start":0,"end":0.6,"word":"Apni"},{"start":0.6,"end":1.4,"word":"kahani"}]' kinetic-captions.mp4
python3 kinetic_video.py objects kinetic-objects.mp4
python3 kinetic_video.py selftest
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unicodedata

HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,54,&H00FFFFFF,&H00FFFFFF,&H00161616,&H00000000,-1,0,0,0,100,100,0,0,1,2,0,5,44,44,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def clean(text, limit):
    if not isinstance(text, str) or not 1 <= len(text) <= limit:
        raise ValueError(f'Expected 1–{limit} text characters')
    if any(ch in '{}\\' or unicodedata.category(ch).startswith('C') for ch in text):
        raise ValueError('Text contains unsupported markup or control characters')
    text = ' '.join(text.split())
    if not text or any(len(word) > 20 for word in text.split()):
        raise ValueError('Use nonempty text and words of at most 20 characters')
    return text


def stamp(cs):
    return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'


def event(start, end, text, layer=0):
    return f'Dialogue: {layer},{stamp(start)},{stamp(end)},Default,,0,0,0,,{text}\n'


def title(text):
    tag = r'{\move(360,735,360,630,0,650)\fad(210,350)\fscx82\fscy82\t(0,650,\fscx100\fscy100)}'
    return 360, event(0, 360, tag + clean(text, 72))


def captions(raw):
    if len(raw) > 10000:
        raise ValueError('Timing JSON is too large')
    rows = json.loads(raw)
    if not isinstance(rows, list) or not 1 <= len(rows) <= 60:
        raise ValueError('Supply 1–60 ordered word timings')
    words, previous = [], 0
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('Every timing must be an object')
        a, b = row.get('start'), row.get('end')
        if not all(type(x) in (int, float) and 0 <= x <= 20 for x in (a, b)):
            raise ValueError('Times must be numbers between 0 and 20 seconds')
        start, end = round(a * 100), round(b * 100)
        word = clean(row.get('word'), 20)
        if start < previous or end - start < 8 or ' ' in word:
            raise ValueError('Use single words and ordered, non-overlapping intervals of at least 0.08 seconds')
        words.append((start, end, word))
        previous = end
    groups = []
    for entry in words:
        if not groups or len(' '.join(x[2] for x in groups[-1]) + ' ' + entry[2]) > 24:
            groups.append([])
        groups[-1].append(entry)
    script = []
    for group in groups:
        for index, (a, b, _) in enumerate(group):
            line = ' '.join((r'{\c&H65E9FF&}' + x[2] + r'{\c&HFFFFFF&}') if i == index else x[2]
                            for i, x in enumerate(group))
            script.append(event(a, b, r'{\pos(360,950)\fs46}' + line))
    return previous + 30, ''.join(script)


def objects():
    square = 'm 0 0 l 110 0 110 110 0 110'
    diamond = 'm 55 0 l 110 55 55 110 0 55'
    triangle = 'm 55 0 l 110 110 0 110'
    items = [(r'{\an7\move(45,300,555,770)\p1\bord0\c&H65E9FF&}', square),
             (r'{\an7\move(540,275,55,820)\p1\bord0\c&HFC8F79&}', diamond),
             (r'{\an7\move(290,930,290,150)\p1\bord0\c&HAC6EEF&}', triangle)]
    return 360, ''.join(event(0, 360, tag + shape + r'{\p0}', i)
                        for i, (tag, shape) in enumerate(items))


def render(spec, dest):
    dest = Path(dest).resolve()
    if dest.suffix.lower() != '.mp4' or not dest.parent.is_dir() or dest.exists():
        raise ValueError('Choose a new .mp4 output in an existing directory')
    exe = shutil.which('ffmpeg')
    if not exe:
        raise ValueError('FFmpeg is not installed')
    duration, script = spec
    with tempfile.TemporaryDirectory(prefix='.kinetic-', dir=dest.parent) as work:
        folder = Path(work)
        (folder / 'motion.ass').write_text(HEADER + script, encoding='utf-8')
        subprocess.run([exe, '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
                        'color=c=0x101827:s=720x1280:r=25', '-vf', 'ass=motion.ass',
                        '-t', f'{duration / 100:.2f}', '-an', '-c:v', 'libx264', '-preset',
                        'veryfast', '-threads', '2', '-pix_fmt', 'yuv420p', '-movflags',
                        '+faststart', 'result.mp4'], cwd=folder, check=True, timeout=90)
        os.link(folder / 'result.mp4', dest)  # Atomic publish; never overwrite.
    return dest


def selftest():
    probe = shutil.which('ffprobe')
    if not probe:
        raise ValueError('FFprobe is required for selftest')
    demos = {
        'kinetic-title.mp4': title('Apni kahani sunao'),
        'kinetic-captions.mp4': captions('[{"start":0,"end":0.6,"word":"Apni"},'
                                         '{"start":0.6,"end":1.4,"word":"kahani"}]'),
        'kinetic-objects.mp4': objects(),
    }
    for name, spec in demos.items():
        path = render(spec, name)
        raw = subprocess.check_output([probe, '-v', 'error', '-show_streams',
                                       '-show_format', '-of', 'json', str(path)], timeout=15)
        info = json.loads(raw)
        stream = info['streams'][0]
        if ((stream['codec_name'], stream['width'], stream['height']) != ('h264', 720, 1280)
                or abs(float(info['format']['duration']) - spec[0] / 100) > 0.12):
            raise ValueError(f'{name}: unexpected dimensions, codec or duration')
        print(f'{name}: H.264, 720x1280, duration verified')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='mode', required=True)
    commands.add_parser('selftest')
    for mode, arg in [('title', 'text'), ('captions', 'timing_json'), ('objects', None)]:
        command = commands.add_parser(mode)
        if arg:
            command.add_argument(arg)
        command.add_argument('output')
    args = parser.parse_args()
    try:
        if args.mode == 'selftest':
            selftest()
        else:
            spec = title(args.text) if args.mode == 'title' else (
                captions(args.timing_json) if args.mode == 'captions' else objects())
            print(render(spec, args.output))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f'Kinetic video failed: {exc}\n')


if __name__ == '__main__':
    main()
