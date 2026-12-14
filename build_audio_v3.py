#!/usr/bin/env python3
"""Audio V3 « Le parcours d'un lead » : voix off voice-00 (assets/vo) + nappe."""
import subprocess, wave, os
import numpy as np
from build_audio import FF, SR, TOTAL, make_pad

# (clip, depart_global_s, atempo) — calques alignes sur build_v3.SCENES
SCHEDULE = [
    ('parcours_vo1',  0.40, 1.00),
    ('parcours_vo2',  3.90, 1.00),
    ('parcours_vo3',  7.70, 1.00),
    ('parcours_vo4', 11.55, 1.00),
    ('parcours_vo5', 15.50, 1.00),
    ('parcours_vo6', 19.70, 1.00),
    ('parcours_vo7', 22.90, 1.00),
    ('parcours_vo8', 26.80, 1.00),
    ('parcours_vo9', 29.90, 1.04),
]

os.makedirs('work/vopt3', exist_ok=True)


def load_wav(path):
    w = wave.open(path)
    n = w.getnframes()
    x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    ch = w.getnchannels()
    w.close()
    if ch == 2:
        return x.reshape(-1, 2)
    return np.stack([x, x], axis=1)


def process_vo(name, tempo):
    out = f'work/vopt3/{name}.wav'
    subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error',
                    '-i', f'assets/vo/{name}.mp3',
                    '-af', f'atempo={tempo}',
                    '-ar', str(SR), '-ac', '2', out], check=True)
    x = load_wav(out)
    rms = float(np.sqrt(np.mean(x ** 2))) + 1e-9
    x *= 0.105 / rms
    peak = float(np.max(np.abs(x)))
    if peak > 0.92:
        x *= 0.92 / peak
    return x


def main():
    total_n = int(TOTAL * SR)
    mix = make_pad(TOTAL + 0.2)[:total_n].copy()
    for name, start, tempo in SCHEDULE:
        vo = process_vo(name, tempo)
        i0 = int(start * SR)
        i1 = min(i0 + len(vo), total_n)
        mix[i0:i1] += vo[:i1 - i0]
        print(f'{name}: {len(vo)/SR:.2f}s @ {start:.2f}s -> fin {(i0+len(vo))/SR:.2f}s')
    fi = int(0.3 * SR)
    mix[:fi] *= np.linspace(0, 1, fi)[:, None]
    fo0 = int(31.9 * SR)
    mix[fo0:] *= np.linspace(1, 0, total_n - fo0)[:, None]
    peak = float(np.max(np.abs(mix)))
    mix *= 0.92 / peak
    data = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    w = wave.open('work/pv_audio.wav', 'wb')
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(data.tobytes()); w.close()
    rms = float(np.sqrt(np.mean(mix ** 2)))
    print(f'pv_audio.wav: {total_n/SR:.2f}s  rms={20*np.log10(rms):.1f} dBFS  '
          f'peak={20*np.log10(peak):.1f} dBFS')

    subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error',
                    '-i', 'work/pv_video.mp4', '-i', 'work/pv_audio.wav',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-ar', '48000', '-shortest',
                    '-movflags', '+faststart', 'HelloLead-Parcours.mp4'], check=True)
    r = subprocess.run([FF, '-hide_banner', '-i', 'HelloLead-Parcours.mp4'],
                       capture_output=True, text=True)
    print('\n'.join(l for l in r.stderr.splitlines()
                    if 'Duration' in l or 'Stream' in l))


if __name__ == '__main__':
    main()
