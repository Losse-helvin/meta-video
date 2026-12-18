#!/usr/bin/env python3
"""HelloLead V2 — applique les recommandations de l'analyse ChatGPT a la video.

- Accroche remplacee : « Un clic ne fait pas un client. »
- Tous les sous-titres remplaces par le nouveau script (pill elegant Montserrat)
- Anciens sous-titres V1 neutralises : effaces au fond propre du plan quand la camera est
  fixe (scene 1), sinon recouverts par le nouveau pill opaque (elargi si besoin)
- Nouveau logo transparent (boite blanche retiree, halo blanc)
- Nouvelle sequence « livraison du lead au concessionnaire »
- Signature finale : « Du clic a l'opportunité commerciale. »
"""
import os, sys, math, subprocess
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

SRC = 'HelloLead-V1.mp4'
FFMPEG = '/usr/local/lib/python3.11/dist-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2'
W, H, FPS = 1920, 1080, 30
F = 'assets/fonts/montserrat-latin-%s-normal.ttf'

# ---------------------------------------------------------------- timeline
T_INS = 722 / FPS          # 24.0333s  fin du recap, insertion livraison
T_DEL_FRAMES = 135         # 4.5s de sequence livraison
T_PB_START_FRAME = 750     # frame originale 25.0s = debut carte finale
PB_HOLD = 36               # freeze de 1.2s sur la carte finale
TOTAL_FRAMES = 722 + T_DEL_FRAMES + (844 - T_PB_START_FRAME) + PB_HOLD

# ---------------------------------------------------------------- textes
L1 = 'Un clic ne fait pas un client.'
L3 = 'Nous transformons leur intérêt en demande de contact.'
L4 = 'Chaque demande est intégrée en temps réel dans notre plateforme.'
L5 = 'Nos consultants contactent les prospects et qualifient leur projet d’achat.'
L6 = 'Leur demande est confirmée par SMS.'
L7 = 'De la publicité à la qualification : un seul processus.'
L8 = 'Vous recevez des contacts qualifiés, directement exploitables.'
L9 = 'HelloLead. Du clic à l’opportunité commerciale.'
SIG = '« Du clic à l’opportunité commerciale. »'

# boites de sous-titres : (t0, t1, cx, cy, cover_w, cover_h, texte ou callable)
def anim(x, a, b, ease=True):
    """progression 0..1 entre a et b"""
    k = clamp((x - a) / (b - a), 0, 1.0) if b != a else (1.0 if x >= b else 0.0)
    return ease_out(k) if ease else k

def geom3(t):
    """geometrie du pill L3 : s'agrandit vers le bas (6.24-6.50) pour recouvrir
    l'ancien pill V1 « Une page dediee pour chaque offre » et ses ornements."""
    k = anim(t, 6.24, 6.50)
    return 941, 866 + 74 * k, 1400 + 300 * k, 112 + 146 * k

BOXES = [
    (0.0000, 1.4500,  863, 856,  730,  82, L1),
    (3.9800, 8.0200,  941, 861, 1400,  84, L3, geom3),
    (8.0200, 11.8800, 956, 940, 1700, 220, L4),
    (11.8800, 15.5100, 962, 857, 1005, 165, lambda t: L4 if t < 12.35 else L5),
    (15.5100, 16.8500, 958, 995,  430,  78, L5),
    (16.8500, 20.5200, 958, 966, 1240, 162, L6),
    (20.5200, T_INS,   960, 930,  815,  78, L7),
    (T_INS, T_INS + T_DEL_FRAMES / FPS, 960, 930, 815, 78, L8),
    (T_INS + T_DEL_FRAMES / FPS, 99.0, 960, 926, 1030, 78, L9),
]

BAR_IN, BAR_FULL, BAR_OUT0, BAR_OUT1 = 1.70, 1.95, 4.15, 4.35
BAR_RECT = (446, 934, 1477, 1031)          # barre « hook »
SIG_RECT = (570, 652, 1352, 704)           # signature carte finale
LOGO_BOX = (0, 0, 498, 115)

FONT_CACHE = {}
def font(weight, size):
    key = (weight, size)
    if key not in FONT_CACHE:
        FONT_CACHE[key] = ImageFont.truetype(F % weight, size)
    return FONT_CACHE[key]

def ease_out(x): return 1 - (1 - x) ** 3
def clamp(x, a, b): return max(a, min(b, x))

# ---------------------------------------------------------------- logo
def build_logo_rgba():
    raw = cv2.imread('work/logo_raw.png')            # BGR 115x498
    b, g, r = raw[:, :, 0].astype(int), raw[:, :, 1].astype(int), raw[:, :, 2].astype(int)
    alpha = 255 - np.minimum(np.minimum(b, g), r)
    alpha = np.clip(alpha, 0, 255).astype(np.uint8)
    alpha[alpha < 26] = 0                      # fond de boite : blanc -> transparent
    # retrouver le disque orange plein (le .PRO blanc ne doit pas devenir trou)
    orange = ((r > 170) & (g > 70) & (g < 190) & (b < 140)).astype(np.uint8)
    orange = cv2.morphologyEx(orange, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(orange, 8)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] > 400:
            region = (lab == i)
            alpha[region] = 255
    rgb = cv2.cvtColor(raw, cv2.COLOR_BGR2RGB)
    logo = Image.fromarray(np.dstack([rgb, alpha]), 'RGBA')
    # halo blanc doux
    a = np.array(logo.split()[3])
    halo_a = cv2.GaussianBlur(a, (0, 0), 9)
    halo_a = (halo_a.astype(np.float32) * 0.85).astype(np.uint8)
    halo = Image.new('RGBA', logo.size, (255, 255, 255, 0))
    halo.putalpha(Image.fromarray(halo_a))
    out = Image.alpha_composite(halo, logo)
    return out

LOGO_RGBA = None
def logo_rgba():
    global LOGO_RGBA
    if LOGO_RGBA is None:
        LOGO_RGBA = build_logo_rgba()
    return LOGO_RGBA

def logo_present(frame_bgr):
    """true si la boite blanche + logo sont visibles (score sur les glyphes)"""
    box = frame_bgr[LOGO_BOX[1]:LOGO_BOX[3], LOGO_BOX[0]:LOGO_BOX[2]].astype(np.int16)
    raw = cv2.imread('work/logo_raw.png').astype(np.int16)
    a = logo_rgba().split()[3]
    glyph = np.array(a) > 120
    if glyph.sum() < 100:
        return False
    score = float(np.mean(np.abs(box - raw)[glyph]))
    white_ratio = float(np.mean(box.min(axis=2) > 225))
    return score < 30 and white_ratio > 0.45

def composite_logo(frame_bgr, alpha=1.0):
    pil = Image.fromarray(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)).convert('RGBA')
    lg = logo_rgba()
    if alpha < 1.0:
        a = lg.split()[3].point(lambda v: int(v * alpha))
        lg.putalpha(a)
    pil.alpha_composite(lg, (0, 0))
    return cv2.cvtColor(np.array(pil.convert('RGB')), cv2.COLOR_RGB2BGR)

# ---------------------------------------------------------------- texte / pill
def text_size(txt, weight, size):
    f = font(weight, size)
    bbox = f.getbbox(txt)
    return bbox[2] - bbox[0], bbox[3] - bbox[1], bbox

def fit_size(txt, weight, max_w, lo=32, hi=46):
    s = hi
    while s > lo:
        w, _, _ = text_size(txt, weight, s)
        if w <= max_w:
            return s
        s -= 1
    return lo

def draw_centered(draw, txt, f, cx, cy, fill, spacing=0):
    if spacing == 0:
        bbox = f.getbbox(txt)
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((cx - w / 2 - bbox[0], cy - h / 2 - bbox[1]), txt, font=f, fill=fill)
        return
    widths = [f.getlength(ch) for ch in txt]
    total = sum(widths) + spacing * (len(txt) - 1)
    x = cx - total / 2
    for ch, w in zip(txt, widths):
        bbox = f.getbbox(ch)
        draw.text((x - bbox[0], cy - (bbox[3] - bbox[1]) / 2 - bbox[1]), ch, font=f, fill=fill)
        x += w + spacing

def box_for(t):
    for b in BOXES:
        if b[0] <= t < b[1]:
            return b
    return None

def caption_layer(t, bg_rgb):
    """pil RGBA (plein cadre) contenant le pill + le sous-titre actif"""
    b = box_for(t)
    if b is None:
        return None
    cx, cy, cw, ch = b[2], b[3], b[4], b[5]
    if len(b) > 7 and callable(b[7]):
        cx, cy, cw, ch = b[7](t)
    txt_fn = b[6]
    txt = txt_fn(t) if callable(txt_fn) else txt_fn
    size = fit_size(txt, '600', 1780)
    tw, th, tb = text_size(txt, '600', size)
    pw = max(cw, tw + 64)
    ph = max(ch, th + 46)
    x0, y0 = int(cx - pw / 2), int(cy - ph / 2)
    x1, y1 = x0 + pw, y0 + ph
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([x0, y0, x1, y1], radius=24, fill=(8, 12, 24, 250),
                        outline=(255, 255, 255, 26), width=2)
    f = font('600', size)
    draw_centered(d, txt, f, cx, cy, (255, 255, 255, 255))
    return layer, (x0, y0, x1, y1)

def mask_text_in(rect, frame_bgr, dilate=5):
    x0, y0, x1, y1 = rect
    z = frame_bgr[y0:y1, x0:x1]
    mn, mx = z.min(axis=2), z.max(axis=2)
    m = ((mn > 215) | (mx < 70)).astype(np.uint8)
    m = cv2.dilate(m, np.ones((dilate, dilate), np.uint8))
    full = np.zeros(frame_bgr.shape[:2], np.uint8)
    full[y0:y1, x0:x1] = m
    return full

# ------------------------------------------------- recouvrement anciens textes
S1_CLEAN = None

def build_scene1_clean():
    """fond propre de la scene 1 : mediane de frames ou aucun texte n'est encore
    incruste (1.50s - 1.93s). Le plan est fixe, la plaque est donc alignee."""
    pipe = subprocess.Popen(
        [FFMPEG, '-hide_banner', '-loglevel', 'error', '-ss', '1.5', '-i', SRC,
         '-frames:v', '14', '-vf', 'fps=30', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
        stdout=subprocess.PIPE, bufsize=10 ** 8, stderr=subprocess.DEVNULL)
    got = []
    for _ in range(14):
        buf = pipe.stdout.read(FRAME_BYTES)
        if len(buf) < FRAME_BYTES:
            break
        got.append(np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy())
    pipe.stdout.close(); pipe.wait()
    return np.median(np.stack(got), axis=0).astype(np.uint8)

def plate_fill(img, rect, plate, feather=5.0):
    """remplace le rectangle par la plaque (fond fixe), bords adoucis"""
    x0, y0, x1, y1 = rect
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    m = np.zeros(img.shape[:2], np.float32)
    m[y0:y1, x0:x1] = 1.0
    m = cv2.GaussianBlur(m, (0, 0), feather)[..., None]
    return (img * (1 - m) + plate * m).astype(np.uint8)

def lerp_fill(img, rect, pad=6):
    """comble une bande de texte par interpolation verticale (fonds unis/degrades)"""
    out = img.copy()
    x0, y0, x1, y1 = rect
    y0, y1 = max(4, y0 - pad), min(H - 4, y1 + pad)
    x0, x1 = max(0, x0), min(W, x1)
    top = img[y0 - 4:y0, x0:x1].mean(axis=0).astype(np.float32)
    bot = img[y1:y1 + 4, x0:x1].mean(axis=0).astype(np.float32)
    h = y1 - y0
    for k in range(h):
        a = k / max(1, h - 1)
        a = a * a * (3 - 2 * a)
        out[y0 + k, x0:x1] = (top * (1 - a) + bot * a).astype(np.uint8)
    # adoucir les bords verticaux de la bande
    band = out[y0:y1, x0:x1].astype(np.float32)
    ref = img[y0:y1, x0:x1].astype(np.float32)
    m = np.ones((h, x1 - x0), np.float32)
    m[:6] = np.linspace(0, 1, 6)[:, None]
    m[-6:] = np.linspace(1, 0, 6)[:, None]
    out[y0:y1, x0:x1] = (band * m[..., None] + ref * (1 - m[..., None])).astype(np.uint8)
    return out

# anciens elements incrustes de la V1, uniquement ceux que le nouveau habillage
# ne recouvre pas : (rect, t0, t1, methode)
LEGACY_PLATE = [
    ((490, 745, 1240, 855), 1.86, 3.44),        # « Une offre attire son attention. »
    ((398, 843, 1085, 952),  2.03, 3.26),        # chip « ^ ^ CITROËN »
    ((345, 894, 1478, 1044), 2.10, 3.22),        # ancienne barre « Tout commence... »
]
LEGACY_LERP = []                                 # (le pill couvre la bande)

def erase_legacy(img, t):
    for rect, t0, t1 in LEGACY_PLATE:
        if t0 <= t < t1:
            img = plate_fill(img, rect, S1_CLEAN)
    for rect, t0, t1 in LEGACY_LERP:
        if t0 <= t < t1:
            img = lerp_fill(img, rect)
    return img

# ---------------------------------------------------------------- barre hook
def bar_layer(t):
    a = 1.0
    dy = 0
    if t < BAR_FULL:
        k = clamp((t - BAR_IN) / (BAR_FULL - BAR_IN), 0, 1)
        a = ease_out(k)
        dy = int((1 - ease_out(k)) * 26)
    elif t >= BAR_OUT0:
        a = 1 - clamp((t - BAR_OUT0) / (BAR_OUT1 - BAR_OUT0), 0, 1)
    if a <= 0:
        return None
    x0, y0, x1, y1 = BAR_RECT
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([x0, y0 + dy, x1, y1 + dy], radius=18,
                        fill=(10, 8, 22, int(242 * a)))
    f = font('700', 46)
    draw_centered(d, L1, f, (x0 + x1) // 2, 966 + dy, (255, 255, 255, int(255 * a)))
    d.rectangle([446, 998 + dy, 625, 1004 + dy], fill=(226, 42, 42, int(255 * a)))
    return layer

# ---------------------------------------------------------------- signature
def signature_layer(frame_bgr):
    mask = mask_text_in(SIG_RECT, frame_bgr, dilate=6)
    clean = cv2.inpaint(frame_bgr, mask, 6, cv2.INPAINT_TELEA)
    pil = Image.fromarray(cv2.cvtColor(clean, cv2.COLOR_BGR2RGB)).convert('RGBA')
    d = ImageDraw.Draw(pil)
    f = font('700', 42)
    draw_centered(d, SIG, f, 960, 678, (255, 255, 255, 255))
    return cv2.cvtColor(np.array(pil.convert('RGB')), cv2.COLOR_RGB2BGR)

# ---------------------------------------------------------------- frame ops
def process_original(frame, t):
    """t = temps global (== temps source dans la partie A)"""
    img = frame
    # --- boite blanche du logo -> logo transparent ---
    # (pendant les fondus ou le logo disparait/revient, on laisse l'original)
    fade_zone = 3.45 <= t < 4.35 or 9.5 <= t < 10.0
    if logo_present(img) and not fade_zone:
        m = np.zeros(img.shape[:2], np.uint8)
        m[0:134, 0:514] = 255                  # boite + ombre portee
        img = cv2.inpaint(img, m, 14, cv2.INPAINT_TELEA)
        img = composite_logo(img)
    # --- anciens sous-titres incrustes non couverts par le nouvel habillage ---
    if S1_CLEAN is not None:
        img = erase_legacy(img, t)
    # --- carte finale : changer la signature ---
    if t >= T_PB_START_FRAME / FPS:
        img = signature_layer(img)
    # --- pill sous-titre ---
    cap = caption_layer(t, None)
    if cap is not None:
        layer, rect = cap
        pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).convert('RGBA')
        pil.alpha_composite(layer)
        img = cv2.cvtColor(np.array(pil.convert('RGB')), cv2.COLOR_RGB2BGR)
    # --- barre hook ---
    if BAR_IN <= t < BAR_OUT1:
        bl = bar_layer(t)
        if bl is not None:
            pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).convert('RGBA')
            pil.alpha_composite(bl)
            img = cv2.cvtColor(np.array(pil.convert('RGB')), cv2.COLOR_RGB2BGR)
    return img

# ---------------------------------------------------------------- scene livraison
def delivery_frame(i):
    tau = i / FPS
    # fond degrade + points
    yy = np.linspace(0, 1, H)[:, None]
    top = np.array([11, 22, 42], np.float32)
    bot = np.array([17, 31, 55], np.float32)
    base = top[None, None, :] * (1 - yy)[..., None] + bot[None, None, :] * yy[..., None]
    base = np.repeat(base, W, axis=1)
    # halo radial
    x0 = (np.arange(W)[None, :] - 960) / 1400.0
    y0 = (np.arange(H)[:, None] - 430) / 900.0
    rad = np.clip(1 - (x0 ** 2 + y0 ** 2), 0, 1) ** 1.5
    base += (rad[..., None] * np.array([8, 14, 24], np.float32))
    img = np.clip(base, 0, 255).astype(np.uint8)
    # points
    rng = np.random.default_rng(7)
    pts = []
    for gy in range(30, H, 74):
        for gx in range(36, W, 74):
            if rng.random() < 0.45:
                pts.append((gx + int(rng.integers(-8, 8)), gy + int(rng.integers(-8, 8))))
    ov = Image.fromarray(img).convert('RGBA')
    d = ImageDraw.Draw(ov)
    for (px, py) in pts:
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(255, 255, 255, 36))

    # logo
    ov.alpha_composite(logo_rgba(), (0, 0))

    # panneau CRM
    pa = clamp((tau - 0.30) / 0.45, 0, 1)
    if pa > 0:
        e = ease_out(pa)
        dy = int((1 - e) * 44)
        panel = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        pd = ImageDraw.Draw(panel)
        px0, py0, px1, py1 = 140, 250 + dy, 1010, 858 + dy
        pd.rounded_rectangle([px0 + 6, py0 + 10, px1 + 6, py1 + 10], radius=26,
                             fill=(0, 0, 0, int(70 * e)))
        pd.rounded_rectangle([px0, py0, px1, py1], radius=26,
                             fill=(255, 255, 255, int(255 * e)))
        # en-tête
        f_h = font('700', 27)
        draw_centered(pd, 'CRM CONCESSIONNAIRE', f_h, px0 + 250, py0 + 58,
                      (16, 28, 52, int(255 * e)), spacing=5)
        gx = px1 - 210
        pd.ellipse([gx, py0 + 50, gx + 16, py0 + 66], fill=(24, 190, 128, int(255 * e)))
        draw_centered(pd, 'EN DIRECT', font('600', 21), px1 - 118, py0 + 58,
                      (20, 160, 110, int(255 * e)), spacing=2)
        pd.line([px0 + 40, py0 + 96, px1 - 40, py0 + 96], fill=(228, 232, 240, int(255 * e)), width=2)

        rows = [
            ('Formulaire reçu', 'Formulaire Citroën · il y a 12 min', False, 'Nouveau'),
            ('Thomas Martin', 'C4 Business Électrique · 06 42 17 89 03', True, 'Qualifié'),
            ('Confirmation SMS', 'Demande confirmée à 09:44', False, 'Confirmé'),
        ]
        for k, (title, sub, hot, badge) in enumerate(rows):
            ry = py0 + 126 + k * 172
            fill = (234, 240, 255, int(255 * e)) if hot else (246, 247, 251, int(255 * e))
            pd.rounded_rectangle([px0 + 34, ry, px1 - 34, ry + 140], radius=18, fill=fill)
            if hot:
                pulse = 0.55 + 0.45 * math.sin((tau - 2.0) * 3.1) if tau > 2.0 else 1.0
                pulse = clamp(pulse, 0.35, 1)
                pd.rounded_rectangle([px0 + 34, ry, px1 - 34, ry + 140], radius=18,
                                     outline=(47, 98, 255, int(255 * pulse * e)), width=3)
            # pastille
            cxp, cyp = px0 + 104, ry + 70
            col = (47, 98, 255) if hot else (140, 150, 170)
            pd.ellipse([cxp - 36, cyp - 36, cxp + 36, cyp + 36],
                       fill=col + (int(255 * e),))
            ini = 'TM' if hot else ('NL' if k == 0 else 'OK')
            draw_centered(pd, ini, font('700', 26), cxp, cyp, (255, 255, 255, int(255 * e)))
            # textes alignes a gauche
            fb = font('700', 30)
            bx = fb.getbbox(title)
            pd.text((px0 + 176 - bx[0], ry + 44 - bx[1]), title, font=fb,
                    fill=(16, 24, 44, int(255 * e)))
            fs = font('500', 23)
            bs = fs.getbbox(sub)
            pd.text((px0 + 176 - bs[0], ry + 94 - bs[1]), sub, font=fs,
                    fill=(110, 118, 135, int(255 * e)))
            bw = 176
            bx1 = px1 - 66
            bcol = (220, 247, 236) if badge != 'Nouveau' else (232, 236, 246)
            tcol = (16, 138, 96) if badge != 'Nouveau' else (90, 100, 120)
            pd.rounded_rectangle([bx1 - bw, ry + 46, bx1, ry + 94], radius=24,
                                 fill=bcol + (int(255 * e),))
            draw_centered(pd, badge.upper(), font('700', 20), bx1 - bw / 2, ry + 70,
                          tcol + (int(255 * e),), spacing=1)
        ov.alpha_composite(panel)

    # carte lead
    ca = clamp((tau - 0.90) / 0.55, 0, 1)
    if ca > 0:
        e = ease_out(ca)
        dx = int((1 - e) * 300)
        card = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cx0, cy0, cx1, cy1 = 1090 + dx, 300, 1800 + dx, 760
        alpha = int(255 * e)
        cd.rounded_rectangle([cx0 + 8, cy0 + 12, cx1 + 8, cy1 + 12], radius=26,
                             fill=(0, 0, 0, int(75 * e)))
        cd.rounded_rectangle([cx0, cy0, cx1, cy1], radius=26, fill=(255, 255, 255, alpha))
        # check vert (pop)
        ka = clamp((tau - 1.55) / 0.30, 0, 1)
        if ka > 0:
            s = ease_out(ka)
            if ka < 1:
                s = 1 + 0.25 * math.sin(ka * math.pi)
            r = int(36 * min(s, 1.25))
            ccx, ccy = cx0 + 84, cy0 + 78
            cd.ellipse([ccx - r, ccy - r, ccx + r, ccy + r], fill=(28, 180, 120, alpha))
            if ka > 0.55:
                cd.line([(ccx - 16, ccy + 1), (ccx - 5, ccy + 13), (ccx + 17, ccy - 13)],
                        fill=(255, 255, 255, alpha), width=7, joint='curve')
        draw_centered(cd, 'NOUVEAU LEAD QUALIFIÉ', font('700', 24), cx0 + 400, cy0 + 60,
                      (16, 138, 96, alpha), spacing=4)
        draw_centered(cd, 'Thomas Martin', font('800', 46), cx0 + 355, cy0 + 140,
                      (16, 24, 44, alpha))
        cd.line([cx0 + 46, cy0 + 190, cx1 - 46, cy0 + 190],
                fill=(230, 234, 242, alpha), width=2)
        fields = [('Téléphone', '06 42 17 89 03'),
                  ('Projet', 'C4 Business Électrique'),
                  ('Confirmation', 'SMS confirmé · prêt à rappeler')]
        for k, (lab, val) in enumerate(fields):
            fy = cy0 + 236 + k * 66
            fl = font('600', 20)
            bl = fl.getbbox(lab.upper())
            cd.text((cx0 + 52 - bl[0], fy - bl[1]), lab.upper(), font=fl,
                    fill=(140, 148, 166, alpha))
            fv = font('700', 26)
            bv = fv.getbbox(val)
            col = (16, 138, 96) if k == 2 else (24, 34, 56)
            cd.text((cx0 + 268 - bv[0], fy - bv[1] - 3), val, font=fv,
                    fill=col + (alpha,))
        # badge statut (rond vert + check dessine, pas de glyphe manquant)
        bcx, bcy = cx0 + 60, cy1 - 44
        cd.ellipse([bcx - 13, bcy - 13, bcx + 13, bcy + 13], fill=(28, 180, 120, alpha))
        cd.line([(bcx - 6, bcy), (bcx - 2, bcy + 5), (bcx + 7, bcy - 6)],
                fill=(255, 255, 255, alpha), width=3, joint='curve')
        fb2 = font('700', 23)
        bb2 = fb2.getbbox('LIVRÉ AU CONCESSIONNAIRE')
        cd.text((bcx + 24 - bb2[0], bcy - (bb2[3] - bb2[1]) / 2 - bb2[1]),
                'LIVRÉ AU CONCESSIONNAIRE', font=fb2,
                fill=(16, 138, 96, alpha))
        ov.alpha_composite(card)

    # pill sous-titre (meme logique que le reste)
    cap = caption_layer(T_INS + tau, None)
    if cap is not None:
        layer, _ = cap
        ov.alpha_composite(layer)

    return cv2.cvtColor(np.array(ov.convert('RGB')), cv2.COLOR_RGB2BGR)

# ---------------------------------------------------------------- encodage
def open_source():
    """flux de frames aligne sur les timestamps (fps=30 force) :
    l'index cv2 etait legerement decoince des mesures ffmpeg."""
    return subprocess.Popen(
        [FFMPEG, '-hide_banner', '-loglevel', 'error', '-i', SRC,
         '-vf', 'fps=30', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
        stdout=subprocess.PIPE, bufsize=10 ** 8)

FRAME_BYTES = W * H * 3

def read_frame(pipe):
    buf = pipe.stdout.read(FRAME_BYTES)
    if len(buf) < FRAME_BYTES:
        return None
    return np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()

def start_encoder(path):
    return subprocess.Popen(
        [FFMPEG, '-y', '-hide_banner', '-loglevel', 'error',
         '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS),
         '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-b:v', '8600k', '-minrate', '8600k', '-maxrate', '8600k', '-bufsize', '17200k',
         '-x264-params', 'nal-hrd=cbr',
         '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path],
        stdin=subprocess.PIPE)

def write(enc, frame):
    enc.stdin.write(frame.tobytes())

def main():
    global LOGO_RGBA, S1_CLEAN
    LOGO_RGBA = build_logo_rgba()
    S1_CLEAN = build_scene1_clean()
    os.makedirs('work', exist_ok=True)
    test = '--test' in sys.argv

    if test:
        os.makedirs('work/test', exist_ok=True)
        pipe = open_source()
        want = {15, 75, 150, 285, 420, 525, 660, 750}
        i = 0
        while True:
            fr = read_frame(pipe)
            if fr is None: break
            if i in want:
                if i == 750:
                    out = process_original(fr, T_INS + T_DEL_FRAMES / FPS)
                    cv2.imwrite('work/test/endcard.png', out)
                    ref = cv2.imread('frames/f_026.png')
                    d = np.abs(out.astype(int) - ref.astype(int)).sum(axis=2)
                    ys, xs = np.where(d > 40)
                    if len(ys):
                        print('zones modifiees vs original: y', ys.min(), ys.max(),
                              'x', xs.min(), xs.max())
                else:
                    out = process_original(fr, i / FPS)
                    cv2.imwrite(f'work/test/orig_{i:04d}_t{i/FPS:.2f}.png', out)
            i += 1
        pipe.stdout.close(); pipe.wait()
        for tau_i in (30, 60, 100):
            cv2.imwrite(f'work/test/del_{tau_i:03d}.png', delivery_frame(tau_i))
        print('test frames written')
        return

    # ---- partie A ----
    enc = start_encoder('work/partA.mp4')
    pipe = open_source()
    for i in range(722):
        fr = read_frame(pipe)
        assert fr is not None
        write(enc, process_original(fr, i / FPS))
    pipe.stdout.close(); pipe.wait()
    enc.stdin.close(); enc.wait()
    print('partA done')

    # ---- livraison ----
    enc = start_encoder('work/del.mp4')
    for i in range(T_DEL_FRAMES):
        write(enc, delivery_frame(i))
    enc.stdin.close(); enc.wait()
    print('delivery done')

    # ---- partie B (carte finale + freeze) ----
    enc = start_encoder('work/partB.mp4')
    pipe = open_source()
    i = 0; last = None
    while True:
        fr = read_frame(pipe)
        if fr is None: break
        if i >= T_PB_START_FRAME:
            out = process_original(fr, T_INS + T_DEL_FRAMES / FPS + (i - T_PB_START_FRAME) / FPS)
            write(enc, out)
            last = out
        i += 1
    pipe.stdout.close(); pipe.wait()
    for _ in range(PB_HOLD):
        write(enc, last)
    enc.stdin.close(); enc.wait()
    print('partB done')

    with open('work/concat.txt', 'w') as f:
        f.write("file 'partA.mp4'\nfile 'del.mp4'\nfile 'partB.mp4'\n")
    subprocess.run([FFMPEG, '-y', '-hide_banner', '-loglevel', 'error',
                    '-f', 'concat', '-safe', '0', '-i', 'work/concat.txt',
                    '-c', 'copy', 'work/video_v2.mp4'], check=True)
    r = subprocess.run([FFMPEG, '-hide_banner', '-i', 'work/video_v2.mp4'],
                       capture_output=True, text=True)
    print([l for l in r.stderr.splitlines() if 'Duration' in l])
    print('video_v2.mp4 ready')

if __name__ == '__main__':
    main()
