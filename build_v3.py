#!/usr/bin/env python3
"""HelloLead — vidéo « Le parcours d'un lead » (V3, contenu original).

Storytelling ~33 s : Thomas découvre une publicité, remplit le formulaire,
la demande arrive au CRM, un consultant qualifie, SMS de confirmation,
livraison au concessionnaire, vente. Photos générées + UI animées + pills.
"""
import os, sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import build_v2 as B

FF = B.FFMPEG
W, H, FPS = B.W, B.H, B.FPS
TOTAL = 32.90
NFRAMES = int(round(TOTAL * FPS))          # 987
TR = 0.30                                  # fondu enchaîné

L1 = 'Thomas cherche sa future voiture.'
L2 = 'Il repère votre publicité et clique.'
L3 = "En moins d'une minute, il remplit le formulaire."
L4 = 'Sa demande arrive en temps réel dans notre CRM.'
L5 = "Un consultant qualifie son projet d'achat."
L6 = 'Son intérêt est confirmé par SMS.'
L7 = 'Votre concessionnaire reçoit un contact qualifié.'
L8 = 'Thomas signe et repart avec sa voiture.'
L9 = 'HelloLead. Du clic à la vente.'
SIG = '« Du clic à la vente. »'

SCENES = [
    dict(t0=0.00,  t1=3.60,  kind='s1', line=L1, step=None),
    dict(t0=3.60,  t1=7.40,  kind='s2', line=L2, step='01 · DÉCOUVERTE'),
    dict(t0=7.40,  t1=11.40, kind='s3', line=L3, step='02 · FORMULAIRE'),
    dict(t0=11.40, t1=15.20, kind='s4', line=L4, step='03 · QUALIFICATION'),
    dict(t0=15.20, t1=19.40, kind='s5', line=L5, step='03 · QUALIFICATION'),
    dict(t0=19.40, t1=22.80, kind='s6', line=L6, step='03 · QUALIFICATION'),
    dict(t0=22.80, t1=26.60, kind='s7', line=L7, step='04 · LIVRAISON'),
    dict(t0=26.60, t1=29.70, kind='s8', line=L8, step='05 · VENTE'),
    dict(t0=29.70, t1=32.90, kind='s9', line=L9, step=None),
]
BOUNDARIES = [s['t0'] for s in SCENES[1:]]

# ---------------------------------------------------------------- utils
def smooth(x):
    x = B.clamp(x, 0, 1)
    return x * x * (3 - 2 * x)

def fit_cover(im, w, h, focus=0.5):
    r = max(w / im.width, h / im.height)
    im2 = im.resize((math.ceil(im.width * r), math.ceil(im.height * r)), Image.LANCZOS)
    x = (im2.width - w) // 2
    y = int((im2.height - h) * focus)
    return im2.crop((x, y, x + w, y + h))

def kenburns(base, w, h, p, z0=1.0, z1=1.06, drift=(0, 0)):
    k = z0 + (z1 - z0) * B.clamp(p, 0, 1)
    sw, sh = int(w * k), int(h * k)
    im = base.resize((sw, sh), Image.BILINEAR)
    dx = int((sw - w) * (0.5 + drift[0] * (p - 0.5)))
    dy = int((sh - h) * (0.5 + drift[1] * (p - 0.5)))
    return im.crop((dx, dy, dx + w, dy + h))

def to_bgr(pil):
    return np.array(pil.convert('RGB'))[:, :, ::-1].copy()

def blend_bgr(a, b, alpha):
    return (a.astype(np.float32) * (1 - alpha) + b.astype(np.float32) * alpha).astype(np.uint8)

# ---------------------------------------------------------------- fonds
def navy_bg():
    yy = np.linspace(0, 1, H)[:, None]
    top = np.array([11, 22, 42], np.float32)
    bot = np.array([17, 31, 55], np.float32)
    base = top[None, None, :] * (1 - yy)[..., None] + bot[None, None, :] * yy[..., None]
    base = np.repeat(base, W, axis=1)
    x0 = (np.arange(W)[None, :] - 960) / 1400.0
    y0 = (np.arange(H)[:, None] - 430) / 900.0
    rad = np.clip(1 - (x0 ** 2 + y0 ** 2), 0, 1) ** 1.5
    base += rad[..., None] * np.array([8, 14, 24], np.float32)
    img = np.clip(base, 0, 255).astype(np.uint8)
    pil = Image.fromarray(img).convert('RGBA')
    d = ImageDraw.Draw(pil)
    rng = np.random.default_rng(7)
    for gy in range(30, H, 74):
        for gx in range(36, W, 74):
            if rng.random() < 0.45:
                px, py = gx + int(rng.integers(-8, 8)), gy + int(rng.integers(-8, 8))
                d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(255, 255, 255, 36))
    return pil

NAVY = None
def navy():
    global NAVY
    if NAVY is None:
        NAVY = navy_bg()
    return NAVY.copy()

def left_scrim(pil, width=980, alpha=170):
    ov = Image.new('RGBA', pil.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for x in range(width):
        a = int(alpha * (1 - x / width) ** 1.4)
        d.line([(x, 0), (x, H)], fill=(6, 10, 20, a))
    pil.alpha_composite(ov)

# ---------------------------------------------------------------- textes
def text_left(d, txt, f, x, y, fill, spacing=0):
    if spacing == 0:
        bb = f.getbbox(txt)
        d.text((x - bb[0], y - bb[1]), txt, font=f, fill=fill)
        return f.getbbox(txt)[2] - f.getbbox(txt)[0]
    widths = [f.getlength(ch) for ch in txt]
    cx = x
    for ch, w in zip(txt, widths):
        bb = f.getbbox(ch)
        d.text((cx - bb[0], y - bb[1]), ch, font=f, fill=fill)
        cx += w + spacing
    return cx - x - spacing

def typing(txt, p):
    n = int(B.clamp(p, 0, 1) * (len(txt) + 0.99))
    return txt[:n]

def star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=fill)

def check(d, cx, cy, r, color, width):
    d.line([(cx - r * 0.5, cy), (cx - r * 0.12, cy + r * 0.42), (cx + r * 0.58, cy - r * 0.45)],
           fill=color, width=width, joint='curve')

def chip_step(pil, txt):
    d = ImageDraw.Draw(pil)
    f = B.font('700', 26)
    tw = f.getlength(txt)
    x0, y0 = 120, 235
    x1, y1 = x0 + tw + 56, y0 + 54
    d.rounded_rectangle([x0, y0, x1, y1], radius=27, fill=(18, 28, 56, 210),
                        outline=(77, 128, 255, 235), width=2)
    B.draw_centered(d, txt, f, (x0 + x1) / 2, (y0 + y1) / 2, (255, 255, 255, 255),
                    spacing=2)

def caption_pil(line):
    size = B.fit_size(line, '600', 1740, lo=32, hi=46)
    tw, th, _ = B.text_size(line, '600', size)
    pw, ph = tw + 64, th + 46
    cx, cy = 960, 968
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([cx - pw // 2, cy - ph // 2, cx + pw // 2, cy + ph // 2],
                        radius=24, fill=(8, 12, 24, 220),
                        outline=(255, 255, 255, 26), width=2)
    B.draw_centered(d, line, B.font('600', size), cx, cy, (255, 255, 255, 255))
    return layer

# ---------------------------------------------------------------- assets
def build_logo_v3():
    """Logo net : lettres solides, bande photo du bas et ombre de boîte retirées."""
    import cv2
    raw = cv2.imread('work/logo_raw.png')            # BGR 115x498
    b, g, r = [raw[:, :, i].astype(int) for i in range(3)]
    d = 255 - np.minimum(np.minimum(b, g), r)         # distance au blanc
    alpha = np.where(d >= 32, np.minimum(d * 3, 255), 0).astype(np.uint8)
    alpha[103:, :] = 0                                # bande photo du bas
    orange = ((r > 170) & (g > 70) & (g < 190) & (b < 140)).astype(np.uint8)
    orange = cv2.morphologyEx(orange, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(orange, 8)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] > 400:
            m = cv2.morphologyEx((lab == i).astype(np.uint8), cv2.MORPH_CLOSE,
                                 np.ones((31, 31), np.uint8))
            alpha[m] = 255                            # disque .PRO plein
    rgb = cv2.cvtColor(raw, cv2.COLOR_BGR2RGB)
    logo = Image.fromarray(np.dstack([rgb, alpha]), 'RGBA')
    ha = cv2.GaussianBlur(alpha, (0, 0), 7)
    ha = (ha.astype(np.float32) * 0.5).astype(np.uint8)
    halo = Image.new('RGBA', logo.size, (255, 255, 255, 0))
    halo.putalpha(Image.fromarray(ha))
    return Image.alpha_composite(halo, logo)

LOGO = None
def logo():
    global LOGO
    if LOGO is None:
        LOGO = build_logo_v3()
    return LOGO

_photos = {}
def photo(name):
    if name not in _photos:
        _photos[name] = Image.open(f'assets/img/{name}.jpg').convert('RGB')
    return _photos[name]

PANEL_S1 = None
PANEL_S5 = None
def panels():
    global PANEL_S1, PANEL_S5
    if PANEL_S1 is None:
        PANEL_S1 = fit_cover(photo('parcours_1_prospect'), 768, 1080, focus=0.10)
        PANEL_S5 = fit_cover(photo('parcours_3_consultante'), 768, 1080, focus=0.30)

BLEND_S3 = None
BLEND_S7 = None
BLEND_S8 = None
def bleeds():
    global BLEND_S3, BLEND_S7, BLEND_S8
    if BLEND_S3 is None:
        BLEND_S3 = fit_cover(photo('parcours_2_formulaire'), W, H)
        BLEND_S7 = fit_cover(photo('parcours_4_concession'), W, H)
        BLEND_S8 = fit_cover(photo('parcours_5_cles'), W, H)

AD_IMG = None
def ad_image():
    """crop voiture rouge pour le visuel de la pub dans le feed"""
    global AD_IMG
    if AD_IMG is None:
        im = photo('parcours_5_cles').crop((330, 150, 1290, 720))
        AD_IMG = fit_cover(im, 396, 234)
    return AD_IMG

# ---------------------------------------------------------------- scenes
def add_logo(pil):
    pil.alpha_composite(logo(), (0, 0))

def draw_step(pil, step):
    if step:
        chip_step(pil, step)

def scene_s1(t, dur):
    p = t / dur
    frame = kenburns(PANEL_S1, 768, 1080, p, 1.02, 1.09, drift=(0, -0.5))
    pil = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    pil.paste(frame, (0, 0))
    # colonne de droite : fond navy (portion droite du fond commun)
    bg = navy().crop((768, 0, W, H))
    pil.paste(bg, (768, 0))
    d = ImageDraw.Draw(pil)
    # bandeau prénom
    f_chip = B.font('700', 24)
    txt = 'THOMAS · 28 ANS'
    tw = f_chip.getlength(txt) + 8 * 2
    cx, cy = 1344, 380
    d.rounded_rectangle([cx - tw / 2 - 24, cy - 27, cx + tw / 2 + 24, cy + 27],
                        radius=27, fill=(220, 247, 236, 255))
    B.draw_centered(d, txt, f_chip, cx, cy, (16, 138, 96, 255), spacing=2)
    # titre
    f_t = B.font('800', 86)
    B.draw_centered(d, 'Le parcours', f_t, cx, 505, (255, 255, 255, 255))
    B.draw_centered(d, "d’un lead.", f_t, cx, 605, (255, 255, 255, 255))
    # filet bleu
    d.rounded_rectangle([cx - 90, 680, cx + 90, 686], radius=3, fill=(47, 98, 255, 255))
    add_logo(pil)
    return pil

def phone_shell(d, x0, y0, w, h):
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=44, fill=(16, 16, 20, 255))
    d.rounded_rectangle([x0 + 5, y0 + 5, x0 + w - 5, y0 + h - 5], radius=40,
                        fill=(30, 30, 36, 255))

def scene_s2(t, dur):
    pil = navy()
    d = ImageDraw.Draw(pil)
    draw_step(pil, '01 · DÉCOUVERTE')
    px, py, pw, ph = 1170, 110, 440, 860
    phone_shell(d, px, py, pw, ph)
    sx0, sy0, sx1, sy1 = px + 14, py + 14, px + pw - 14, py + ph - 14
    d.rounded_rectangle([sx0, sy0, sx1, sy1], radius=32, fill=(244, 245, 247, 255))
    # scroll progressif du feed
    scroll = int(-46 * smooth((t - 1.0) / 0.8)) if t > 1.0 else 0
    sy = sy0 + scroll
    # en-tête compte
    d.ellipse([sx0 + 24, sy + 22, sx0 + 56, sy + 54], fill=(210, 32, 46, 255))
    d.text((sx0 + 66, sy + 24), 'Citroën', font=B.font('700', 23), fill=(20, 20, 24, 255))
    d.text((sx0 + 66, sy + 52), 'Sponsorisé · Publicité', font=B.font('500', 15),
           fill=(150, 150, 158, 255))
    d.text((sx1 - 44, sy + 26), '···', font=B.font('700', 22), fill=(120, 120, 130, 255))
    # visuel de l'annonce
    ay = sy + 84
    pil.paste(ad_image(), (sx0, ay))
    d.rectangle([sx0, ay + 234, sx1, ay + 280], fill=(214, 28, 44, 255))
    d.text((sx0 + 18, ay + 244), 'OFFRE EXCLUSIVE', font=B.font('700', 19),
           fill=(255, 255, 255, 255))
    d.text((sx1 - 96, ay + 240), '-30%', font=B.font('800', 26),
           fill=(255, 255, 255, 255))
    # textes annonce
    ty = ay + 300
    d.text((sx0 + 18, ty), 'Nouvelle Citroën C4', font=B.font('800', 30),
           fill=(15, 15, 20, 255))
    d.text((sx0 + 18, ty + 44), 'Dès 179 €/mois · Sans apport', font=B.font('500', 20),
           fill=(95, 95, 105, 255))
    for i in range(5):
        star(d, sx0 + 30 + i * 26, ty + 92, 11, (255, 176, 32, 255))
    d.text((sx0 + 170, ty + 80), '4,8/5 · 12 400 avis', font=B.font('600', 18),
           fill=(120, 120, 130, 255))
    # bouton + clic
    bx0, by0, bx1, by1 = sx0 + 24, ty + 130, sx1 - 24, ty + 192
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=14, fill=(214, 28, 44, 255))
    B.draw_centered(d, 'Découvrir l’offre', B.font('700', 25),
                    (bx0 + bx1) / 2, (by0 + by1) / 2, (255, 255, 255, 255))
    d.text((sx0 + 18, by1 + 18), 'Voir plus · citroen.fr', font=B.font('500', 15),
           fill=(150, 150, 158, 255))
    # ripple de clic
    rt = (t - 2.35) / 0.75
    if 0 <= rt <= 1:
        r = 20 + 130 * rt
        a = int(150 * (1 - rt))
        ccx, ccy = (bx0 + bx1) / 2, (by0 + by1) / 2
        d.ellipse([ccx - r, ccy - r, ccx + r, ccy + r], outline=(255, 255, 255, a), width=6)
    add_logo(pil)
    return pil

def scene_s3(t, dur):
    p = t / dur
    base = kenburns(BLEND_S3, W, H, p, 1.0, 1.06)
    pil = base.convert('RGBA')
    left_scrim(pil, 1020, 175)
    d = ImageDraw.Draw(pil)
    draw_step(pil, '02 · FORMULAIRE')
    # carte formulaire
    cx0, cy0, cx1, cy1 = 1230, 130, 1870, 950
    d.rounded_rectangle([cx0 + 8, cy0 + 12, cx1 + 8, cy1 + 12], radius=26,
                        fill=(0, 0, 0, 70))
    d.rounded_rectangle([cx0, cy0, cx1, cy1], radius=26, fill=(255, 255, 255, 255))
    ix = cx0 + 44
    d.text((ix, cy0 + 44), 'Être rappelé sous 24h', font=B.font('800', 36),
           fill=(15, 20, 35, 255))
    d.text((ix, cy0 + 96), 'Un conseiller Citroën vous rappelle.', font=B.font('500', 21),
           fill=(110, 116, 132, 255))
    fields = [
        ('PRÉNOM', 'Thomas', 0.75, 1.55),
        ('TÉLÉPHONE', '06 42 17 89 03', 1.65, 2.75),
        ('CODE POSTAL', '75011', 2.85, 3.35),
    ]
    for k, (lab, val, ta, tb) in enumerate(fields):
        fy = cy0 + 170 + k * 150
        active = ta <= t < tb + 0.25
        d.text((ix, fy), lab, font=B.font('700', 17),
               fill=((214, 28, 44, 255) if active else (140, 146, 162, 255)))
        box = [ix, fy + 26, cx1 - 44, fy + 88]
        d.rounded_rectangle(box, radius=12,
                            fill=(250, 250, 252, 255),
                            outline=((214, 28, 44, 255) if active else (226, 229, 237, 255)),
                            width=(3 if active else 2))
        prog = (t - ta) / (tb - ta)
        shown = typing(val, prog) if t > ta else ''
        if shown:
            d.text((ix + 20, fy + 42), shown, font=B.font('600', 27),
                   fill=(20, 26, 44, 255))
        if active and int(t * 2) % 2 == 0:
            wtxt = B.font('600', 27).getlength(shown)
            d.rectangle([ix + 24 + wtxt, fy + 44, ix + 27 + wtxt, fy + 74],
                        fill=(214, 28, 44, 255))
    # consentement + bouton
    if t > 3.35:
        d.rounded_rectangle([ix, cy0 + 626, ix + 34, cy0 + 660], radius=8,
                            fill=(214, 28, 44, 255))
        check(d, ix + 17, cy0 + 643, 16, (255, 255, 255, 255), 5)
        d.text((ix + 50, cy0 + 632), "J’accepte d’être recontacté(e).",
               font=B.font('500', 20), fill=(70, 76, 92, 255))
    if t > 3.5:
        by0, by1 = cy0 + 700, cy0 + 774
        d.rounded_rectangle([ix, by0, cx1 - 44, by1], radius=14, fill=(214, 28, 44, 255))
        B.draw_centered(d, 'Je veux être rappelé(e)', B.font('700', 27),
                        (ix + cx1 - 44) / 2, (by0 + by1) / 2, (255, 255, 255, 255))
        rt = (t - 3.72) / 0.55
        if 0 <= rt <= 1:
            r = 16 + 110 * rt
            a = int(160 * (1 - rt))
            ccx, ccy = (ix + cx1 - 44) / 2, (by0 + by1) / 2
            d.ellipse([ccx - r, ccy - r, ccx + r, ccy + r],
                      outline=(255, 255, 255, a), width=6)
    add_logo(pil)
    return pil

def scene_s4(t, dur):
    pil = navy()
    d = ImageDraw.Draw(pil)
    draw_step(pil, '03 · QUALIFICATION')
    # notification CRM
    ea = smooth((t - 0.30) / 0.45)
    if ea > 0:
        dy = int((1 - ea) * 46)
        tx0, ty0, tx1, ty1 = 530, 300 + dy, 1390, 545 + dy
        d.rounded_rectangle([tx0 + 8, ty0 + 12, tx1 + 8, ty1 + 12], radius=26,
                            fill=(0, 0, 0, int(75 * ea)))
        d.rounded_rectangle([tx0, ty0, tx1, ty1], radius=26,
                            fill=(255, 255, 255, int(255 * ea)))
        # pastille check
        ka = smooth((t - 0.85) / 0.30)
        if ka > 0:
            rr = int(40 * (0.6 + 0.4 * ka))
            ccx, ccy = tx0 + 84, ty0 + 96
            d.ellipse([ccx - rr, ccy - rr, ccx + rr, ccy + rr],
                      fill=(28, 180, 120, int(255 * ea)))
            if ka > 0.5:
                check(d, ccx, ccy, 34, (255, 255, 255, int(255 * ea)), 8)
        d.text((tx0 + 156, ty0 + 46), 'NOUVEAU LEAD REÇU', font=B.font('700', 23),
               fill=(16, 138, 96, int(255 * ea)))
        d.text((tx0 + 156, ty0 + 84), 'Thomas Martin', font=B.font('800', 46),
               fill=(16, 24, 44, int(255 * ea)))
        d.text((tx0 + 156, ty0 + 148), 'C4 Business Électrique · Formulaire Citroën',
               font=B.font('500', 24), fill=(110, 118, 135, int(255 * ea)))
        bw = 190
        d.rounded_rectangle([tx1 - bw - 44, ty0 + 96, tx1 - 44, ty0 + 148],
                            radius=26, fill=(220, 247, 236, int(255 * ea)))
        B.draw_centered(d, 'QUALIFIÉ', B.font('700', 22), tx1 - bw / 2 - 44,
                        ty0 + 122, (16, 138, 96, int(255 * ea)), spacing=1)
    # etapes du pipeline
    labels = ['FORMULAIRE', 'CRM', 'SMS', 'CONCESSIONNAIRE']
    cw, gap, y = 268, 44, 660
    total_w = 4 * cw + 3 * gap
    x = (W - total_w) // 2
    d.line([x + cw // 2, y + 28, x + total_w - cw // 2, y + 28],
           fill=(70, 86, 130, 255), width=3)
    for i, lab in enumerate(labels):
        lit = smooth((t - (1.35 + i * 0.55)) / 0.30)
        cx0 = x + i * (cw + gap)
        if lit > 0.6:
            fill = (47, 98, 255, 255)
            tcol = (255, 255, 255, 255)
        elif lit > 0:
            fill = (int(30 + 40 * lit), int(44 + 54 * lit), int(80 + 120 * lit), 255)
            tcol = (255, 255, 255, int(255 * lit))
        else:
            fill = (24, 34, 62, 255)
            tcol = (130, 142, 175, 255)
        d.rounded_rectangle([cx0, y, cx0 + cw, y + 56], radius=28, fill=fill,
                            outline=(90, 116, 190, 255), width=2)
        B.draw_centered(d, lab, B.font('700', 21), cx0 + cw / 2, y + 28, tcol,
                        spacing=1)
    add_logo(pil)
    return pil

def scene_s5(t, dur):
    frame = kenburns(PANEL_S5, 768, 1080, t / dur, 1.02, 1.09, drift=(0, 0.4))
    pil = navy()
    pil.paste(frame, (1152, 0))
    d = ImageDraw.Draw(pil)
    draw_step(pil, '03 · QUALIFICATION')
    ea = smooth((t - 0.30) / 0.45)
    if ea > 0:
        dy = int((1 - ea) * 40)
        cx0, cy0, cx1, cy1 = 120, 420 + dy, 1030, 870 + dy
        d.rounded_rectangle([cx0 + 8, cy0 + 12, cx1 + 8, cy1 + 12], radius=26,
                            fill=(0, 0, 0, int(75 * ea)))
        d.rounded_rectangle([cx0, cy0, cx1, cy1], radius=26,
                            fill=(255, 255, 255, int(255 * ea)))
        a = int(255 * ea)
        # avatar
        d.ellipse([cx0 + 60, cy0 + 56, cx0 + 168, cy0 + 164], fill=(47, 98, 255, a))
        B.draw_centered(d, 'SM', B.font('700', 42), cx0 + 114, cy0 + 110,
                        (255, 255, 255, a))
        d.text((cx0 + 200, cy0 + 58), 'Sophie M.', font=B.font('800', 42),
               fill=(16, 24, 44, a))
        d.text((cx0 + 200, cy0 + 112), 'Consultante HelloLead', font=B.font('500', 25),
               fill=(110, 118, 135, a))
        d.ellipse([cx1 - 250, cy0 + 74, cx1 - 226, cy0 + 98], fill=(28, 180, 120, a))
        d.text((cx1 - 214, cy0 + 70), 'EN APPEL', font=B.font('700', 23),
               fill=(16, 138, 96, a))
        # chronometre
        sec = max(0, int(t - 0.8))
        d.text((cx1 - 260, cy0 + 130), f'00:{sec:02d}', font=B.font('800', 62),
               fill=(16, 24, 44, a))
        # waveform
        n_bars = 34
        x0 = cx0 + 60
        span = (cx1 - 60) - x0
        for i in range(n_bars):
            hgt = 16 + 52 * abs(math.sin(t * 5.2 + i * 0.72)) * (0.55 + 0.45 * math.sin(i * 1.7))
            bx = x0 + i * (span / n_bars)
            d.rounded_rectangle([bx, cy0 + 300 - hgt / 2, bx + 12, cy0 + 300 + hgt / 2],
                                radius=6, fill=(47, 98, 255, a))
        d.text((cx0 + 60, cy0 + 360),
               'Projet : C4 Business Électrique · Budget 27 900 €',
               font=B.font('600', 24), fill=(80, 88, 105, a))
    add_logo(pil)
    return pil

def scene_s6(t, dur):
    pil = navy()
    d = ImageDraw.Draw(pil)
    draw_step(pil, '03 · QUALIFICATION')
    px, py, pw, ph = 750, 110, 420, 860
    phone_shell(d, px, py, pw, ph)
    sx0, sy0, sx1, sy1 = px + 14, py + 14, px + pw - 14, py + ph - 14
    d.rounded_rectangle([sx0, sy0, sx1, sy1], radius=32, fill=(13, 18, 34, 255))
    B.draw_centered(d, '17:32', B.font('800', 92), (sx0 + sx1) / 2, sy0 + 170,
                    (255, 255, 255, 255))
    B.draw_centered(d, 'mardi 10 décembre', B.font('500', 26), (sx0 + sx1) / 2,
                    sy0 + 246, (170, 180, 205, 255))
    # notification
    na = smooth((t - 0.80) / 0.45)
    if na > 0:
        ny = sy0 + 330 - int((1 - na) * 90)
        nx0, nx1 = sx0 + 26, sx1 - 26
        ny1 = ny + 300
        d.rounded_rectangle([nx0, ny, nx1, ny1], radius=22,
                            fill=(255, 255, 255, int(255 * na)))
        a = int(255 * na)
        d.rounded_rectangle([nx0 + 22, ny + 24, nx0 + 66, ny + 68], radius=12,
                            fill=(47, 98, 255, a))
        B.draw_centered(d, 'H', B.font('800', 28), nx0 + 44, ny + 46,
                        (255, 255, 255, a))
        d.text((nx0 + 80, ny + 24), 'HELLO LEAD', font=B.font('700', 20),
               fill=(40, 44, 66, a))
        d.text((nx1 - 118, ny + 26), 'maintenant', font=B.font('500', 17),
               fill=(140, 145, 160, a))
        # deux etats : recu -> confirme
        swap = smooth((t - 2.15) / 0.35)
        # etat 1
        if swap < 1:
            a1 = int(255 * (1 - swap) * na)
            d.text((nx0 + 22, ny + 96), 'Votre demande C4 Business',
                   font=B.font('600', 22), fill=(25, 30, 45, a1))
            d.text((nx0 + 22, ny + 130), 'Électrique est bien reçue.',
                   font=B.font('600', 22), fill=(25, 30, 45, a1))
            d.text((nx0 + 22, ny + 206), 'Répondez OUI pour confirmer.',
                   font=B.font('700', 21), fill=(47, 98, 255, a1))
        # etat 2
        if swap > 0:
            a2 = int(255 * swap * na)
            d.ellipse([nx0 + 22, ny + 100, nx0 + 74, ny + 152],
                      fill=(28, 180, 120, a2))
            check(d, nx0 + 48, ny + 126, 22, (255, 255, 255, a2), 6)
            d.text((nx0 + 92, ny + 104), 'Demande confirmée.', font=B.font('700', 26),
                   fill=(16, 138, 96, a2))
            d.text((nx0 + 22, ny + 190), 'Votre conseiller vous rappelle.',
                   font=B.font('600', 23), fill=(70, 76, 92, a2))
    add_logo(pil)
    return pil

def scene_s7(t, dur):
    base = kenburns(BLEND_S7, W, H, t / dur, 1.0, 1.07, drift=(0.4, 0))
    pil = base.convert('RGBA')
    left_scrim(pil, 980, 165)
    d = ImageDraw.Draw(pil)
    draw_step(pil, '04 · LIVRAISON')
    # toast haut droite
    ea = smooth((t - 0.50) / 0.45)
    if ea > 0:
        dx = int((1 - ea) * 120)
        tx0, ty0, tx1, ty1 = 1160 + dx, 150, 1830 + dx, 282
        d.rounded_rectangle([tx0 + 6, ty0 + 10, tx1 + 6, ty1 + 10], radius=20,
                            fill=(0, 0, 0, int(70 * ea)))
        d.rounded_rectangle([tx0, ty0, tx1, ty1], radius=20,
                            fill=(255, 255, 255, int(255 * ea)))
        a = int(255 * ea)
        d.ellipse([tx0 + 30, ty0 + 38, tx0 + 82, ty0 + 90], fill=(28, 180, 120, a))
        check(d, tx0 + 56, ty0 + 64, 22, (255, 255, 255, a), 6)
        d.text((tx0 + 104, ty0 + 30), 'CRM CONCESSIONNAIRE', font=B.font('700', 19),
               fill=(16, 138, 96, a))
        d.text((tx0 + 104, ty0 + 62), 'Lead qualifié livré — Thomas Martin',
               font=B.font('700', 27), fill=(16, 24, 44, a))
    add_logo(pil)
    return pil

def scene_s8(t, dur):
    base = kenburns(BLEND_S8, W, H, t / dur, 1.0, 1.07, drift=(-0.3, 0))
    pil = base.convert('RGBA')
    left_scrim(pil, 980, 165)
    d = ImageDraw.Draw(pil)
    draw_step(pil, '05 · VENTE')
    add_logo(pil)
    return pil

def scene_s9(t, dur):
    pil = navy()
    d = ImageDraw.Draw(pil)
    ka = smooth((t - 0.15) / 0.35)
    if ka > 0:
        rr = int(56 * (0.7 + 0.3 * ka))
        ccx, ccy = 960, 300
        d.ellipse([ccx - rr, ccy - rr, ccx + rr, ccy + rr],
                  outline=(28, 180, 120, int(255 * ka)), width=11)
        if ka > 0.55:
            check(d, ccx, ccy, 48, (28, 180, 120, int(255 * ka)), 11)
    fa = smooth((t - 0.30) / 0.40)
    if fa > 0:
        a = int(255 * fa)
        B.draw_centered(d, 'HelloLead', B.font('800', 112), 960, 470,
                        (255, 255, 255, a))
        d.rounded_rectangle([860, 552, 1060, 558], radius=3, fill=(47, 98, 255, a))
        B.draw_centered(d, SIG, B.font('700', 46), 960, 630, (255, 255, 255, a))
        B.draw_centered(d, 'Chaque clic peut devenir une vente.',
                        B.font('500', 27), 960, 700, (150, 162, 190, a))
    return pil

SCENE_FN = dict(s1=scene_s1, s2=scene_s2, s3=scene_s3, s4=scene_s4, s5=scene_s5,
                s6=scene_s6, s7=scene_s7, s8=scene_s8, s9=scene_s9)

def render_scene(s, t):
    local = B.clamp(t - s['t0'], 0, s['t1'] - s['t0'] - 1e-6)
    pil = SCENE_FN[s['kind']](local, s['t1'] - s['t0'])
    pil.alpha_composite(caption_pil(s['line']))
    return to_bgr(pil)

def scene_at(t):
    for s in SCENES:
        if s['t0'] <= t < s['t1']:
            return s
    return SCENES[-1]

def render(t):
    t = min(t, TOTAL - 1e-6)
    for b in BOUNDARIES:
        if b - TR / 2 <= t < b + TR / 2:
            a = smooth((t - (b - TR / 2)) / TR)
            prev = next(s for s in SCENES if abs(s['t1'] - b) < 1e-6)
            curr = next(s for s in SCENES if abs(s['t0'] - b) < 1e-6)
            return blend_bgr(render_scene(prev, t), render_scene(curr, t), a)
    return render_scene(scene_at(t), t)

# ---------------------------------------------------------------- encodage
def start_encoder(path):
    return subprocess.Popen(
        [FF, '-y', '-hide_banner', '-loglevel', 'error',
         '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS),
         '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17',
         '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path],
        stdin=subprocess.PIPE)

def main():
    panels(); bleeds(); logo()
    os.makedirs('work', exist_ok=True)
    if '--test' in sys.argv:
        os.makedirs('work/test3', exist_ok=True)
        for tt in (1.5, 5.5, 9.5, 13.5, 17.5, 21.2, 24.5, 28.0, 31.5):
            cv2_img = render(tt)
            import cv2
            cv2.imwrite(f'work/test3/t{tt:04.1f}.png', cv2_img)
        print('test frames written')
        return
    enc = start_encoder('work/pv_video.mp4')
    for i in range(NFRAMES):
        enc.stdin.write(render(i / FPS).tobytes())
        if i % 200 == 0:
            print(f'frame {i}/{NFRAMES}', flush=True)
    enc.stdin.close(); enc.wait()
    r = subprocess.run([FF, '-hide_banner', '-i', 'work/pv_video.mp4'],
                       capture_output=True, text=True)
    print([l for l in r.stderr.splitlines() if 'Duration' in l])
    print('pv_video.mp4 ready')

if __name__ == '__main__':
    main()
