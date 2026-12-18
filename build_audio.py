#!/usr/bin/env python3
"""Build de la piste audio V2 : voix off (prise homogene, 8 lignes) + nappe ambiante
remplacent l'audio d'origine (l'ancienne voix off correspondait a l'ancien texte)."""
import subprocess, wave, os
import numpy as np

FF = '/usr/local/lib/python3.11/dist-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2'
SR = 48000
TOTAL = 32.90

# (clip, depart_global_s, atempo)
SCHEDULE = [
    ('vo_new/l1',  0.35, 1.00),
    ('vo_new/l3',  4.15, 1.00),
    ('vo_new/l4',  8.30, 1.00),
    ('vo_new/l5', 12.45, 1.00),
    ('vo_new/l6', 17.15, 1.00),
    ('vo_new/l7', 20.50, 1.14),
    ('vo_new/l8', 24.65, 1.15),
    ('vo_new/l9', 28.90, 1.20),
]


os.makedirs('work/vopt', exist_ok=True)

def load_wav(path):
    w = wave.open(path)
    n = w.getnframes()
    x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    w.close()
    if w.getnchannels() == 2:
        x = x.reshape(-1, 2)
    else:
        x = np.stack([x, x], axis=1)
    return x

def apply_cut(x, t0, t1, sr=SR, xf=0.010):
    """supprime [t0, t1) (indices en echantillons) avec un fondu croise court"""
    i0, i1, n = int(t0), int(t1), int(round(xf * sr))
    if i0 < n or i1 + n > len(x) or i1 <= i0:
        return x
    a, b = x[:i0], x[i1:]
    ramp = np.linspace(0.0, 1.0, n)[:, None]
    mix = a[-n:] * (1 - ramp) + b[:n] * ramp
    return np.concatenate([a[:-n], mix, b[n:]], axis=0)

def norm_rms(x, target=0.105, limit=0.92):
    rms = float(np.sqrt(np.mean(x ** 2))) + 1e-9
    x = x * (target / rms)
    peak = float(np.max(np.abs(x)))
    if peak > limit:
        x = x * (limit / peak)
    return x

def silence_regions(x, sr=SR, thr=0.008, minlen=0.16, hop_ms=5):
    hop = int(sr * hop_ms / 1000)
    env = np.array([np.sqrt(np.mean(x[i:i + hop] ** 2))
                    for i in range(0, len(x) - hop, hop)])
    quiet = env < thr
    regs, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            if (j - i) * hop / sr >= minlen:
                regs.append((i * hop, j * hop))
            i = j
        else:
            i += 1
    return regs

# pause conservee apres compression des silences, par ligne (une virgule demande
# moins de respiration qu'un point)
PAUSES = {'vo_new/l1': 0.10, 'vo_new/l3': 0.09, 'vo_new/l7': 0.14,
          'vo_new/l8': 0.13, 'vo_new/l9': 0.20}

def tighten(x, lead=0.03, keep=0.10, trail=0.06, sr=SR):
    """raccourcit les silences : les pauses internes trop longues cassent la phrase,
    les silences de tete/pied ne servent a rien dans le mix"""
    for t0, t1 in reversed(silence_regions(x, sr)):
        if t0 == 0:
            c0, c1 = int(lead * sr), t1
        elif t1 >= len(x) - int(0.06 * sr):
            c0, c1 = t0 + int(trail * sr), len(x)
        else:
            c0, c1 = t0 + int(keep * sr), t1
        if c1 - c0 > int(0.02 * sr):
            x = apply_cut(x, c0, c1)
    return x

def process_vo(name, tempo):
    out = f'work/vopt/{name.replace("/", "_")}.wav'
    subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error',
                    '-i', f'work/{name}.mp3',
                    '-af', f'atempo={tempo}',
                    '-ar', str(SR), '-ac', '2', out], check=True)
    x = tighten(norm_rms(load_wav(out)), keep=PAUSES.get(name, 0.10))
    return norm_rms(x)

# ---------------------------------------------------------------- nappe
def make_pad(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    chords = [
        [130.81, 164.81, 196.00, 246.94, 293.66],   # Cmaj9
        [110.00, 130.81, 164.81, 196.00, 261.63],   # Am7
        [87.31, 130.81, 164.81, 220.00],            # Fmaj7
        [98.00, 146.83, 196.00, 246.94],            # G
    ]
    L = np.zeros(n); R = np.zeros(n)
    step = 8.4
    for ci, ch in enumerate(chords):
        t0 = ci * step
        seg = np.clip(t - t0, 0, None)
        env = np.minimum(np.clip(seg / 1.6, 0, 1),
                         np.clip((t0 + 10.5 - t) / 2.2, 0, 1))
        env = np.clip(env, 0, 1)
        if env.max() <= 0:
            continue
        for f in ch:
            for side, arr, det in ((0, L, +1), (1, R, -1)):
                ph = 2 * np.pi * f * (1 + det * 0.0013) * t
                v = (np.sin(ph) + 0.30 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph))
                arr += v * env / (len(ch) * 2.2)
    # low-pass doux (2x one-pole ~900 Hz)
    def lp(x, fc=900.0):
        a = np.exp(-2 * np.pi * fc / SR)
        y = np.empty_like(x); acc = 0.0
        for i in range(len(x)):
            acc = (1 - a) * x[i] + a * acc
            y[i] = acc
        return y
    # vectorisation approx : filtrage par blocs via convol (plus rapide)
    # -> on utilise une version fft pour rester rapide
    def lp_fft(x, fc=900.0):
        X = np.fft.rfft(x)
        fr = np.fft.rfftfreq(len(x), 1 / SR)
        H = 1.0 / (1.0 + (fr / fc) ** 2) ** 1.0   # ~12 dB/oct
        return np.fft.irfft(X * H, len(x))
    L = lp_fft(L); R = lp_fft(R)
    # respiration lente + largeur
    lfo = 1.0 + 0.22 * np.sin(2 * np.pi * 0.07 * t)
    L *= lfo; R *= (2.0 - lfo)
    pad = np.stack([L, R], axis=1)
    pad *= 0.042 / (np.max(np.abs(pad)) + 1e-9)
    return pad

def main():
    total_n = int(TOTAL * SR)
    mix = make_pad(TOTAL + 0.2)[:total_n].copy()
    for name, start, tempo in SCHEDULE:
        vo = process_vo(name, tempo)
        i0 = int(start * SR)
        i1 = min(i0 + len(vo), total_n)
        mix[i0:i1] += vo[:i1 - i0]
        print(f'{name}: {len(vo)/SR:.2f}s @ {start:.2f}s -> fin {(i0+len(vo))/SR:.2f}s')
    # fades
    fi = int(0.3 * SR)
    mix[:fi] *= np.linspace(0, 1, fi)[:, None]
    fo0 = int(31.9 * SR)
    ramp = np.linspace(1, 0, total_n - fo0)[:, None]
    mix[fo0:] *= ramp
    rms0 = float(np.sqrt(np.mean(mix ** 2))) + 1e-9
    mix *= 0.118 / rms0                    # niveau global cible (≈ -18,6 dBFS)
    mix = np.tanh(mix / 0.92) * 0.92       # limiteur doux : evite l'ecretage AAC
    peak = float(np.max(np.abs(mix)))
    data = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    w = wave.open('work/audio_v2.wav', 'wb')
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(data.tobytes()); w.close()
    rms = float(np.sqrt(np.mean(mix ** 2)))
    print(f'audio_v2.wav: {total_n/SR:.2f}s  rms={20*np.log10(rms):.1f} dBFS  peak={20*np.log10(peak):.1f} dBFS')

    subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error',
                    '-i', 'work/video_v2.mp4', '-i', 'work/audio_v2.wav',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-ar', '48000', '-shortest',
                    '-movflags', '+faststart', 'HelloLead-V2.mp4'], check=True)
    r = subprocess.run([FF, '-hide_banner', '-i', 'HelloLead-V2.mp4'],
                       capture_output=True, text=True)
    print('\n'.join(l for l in r.stderr.splitlines() if 'Duration' in l or 'Stream' in l))

if __name__ == '__main__':
    main()
