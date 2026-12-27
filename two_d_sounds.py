"""Offline synthesized sound effects; no samples or services required."""
import subprocess

SOURCES = {
    'whoosh': ('anoisesrc=color=pink:amplitude=0.6', 'highpass=f=350,lowpass=f=2600'),
    'impact': ('aevalsrc=0.75*sin(2*PI*(85*t-20*t*t))*exp(-8*t)', 'lowpass=f=240'),
    'riser': ('aevalsrc=0.6*sin(2*PI*(160*t+380*t*t))', 'highpass=f=120'),
    'ambience': ('anoisesrc=color=brown:amplitude=0.45', 'lowpass=f=650'),
}


def synthesize(kind, output, duration=1.0):
    if not 0.04 <= duration <= 120:
        raise ValueError('duration must be between 0.04 and 120 seconds')
    src, filt = SOURCES[kind]
    attack, release = duration * 0.2, duration * 0.35
    if kind == 'impact':
        attack = 0.005
    if kind == 'riser':
        attack, release = duration * 0.9, duration * 0.08
    filt += f',afade=t=in:d={attack:.6f},afade=t=out:st={duration-release:.6f}:d={release:.6f}'
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-f','lavfi','-i',src,
                    '-af',filt,'-t',str(duration),'-ar','48000','-ac','1','-c:a','pcm_s16le',str(output)],check=True)


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(); p.add_argument('--demo',action='store_true')
    if p.parse_args().demo:
        for effect in SOURCES:
            synthesize(effect, f'two_d_{effect}_demo.wav')
