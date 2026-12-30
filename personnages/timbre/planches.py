"""Assemble les images finales à partir des rendus transparents. Usage : python planches.py <rendus> <sortie>"""
import math
import os
import sys
from PIL import Image, ImageDraw, ImageFilter

src, out = sys.argv[1], sys.argv[2]


def cut(name):
    im = Image.open(os.path.join(src, name + '.png')).convert('RGBA')
    return im.crop(im.getbbox())


def fit(im, h):
    return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


def radial(size, inner, outer, center):
    w, h = size
    g = Image.radial_gradient('L').resize((int(max(w, h) * 1.7),) * 2, Image.BICUBIC)
    m = Image.new('L', size, 255)
    m.paste(g, (int(center[0] * w - g.width / 2), int(center[1] * h - g.height / 2)))
    return Image.composite(Image.new('RGB', size, outer), Image.new('RGB', size, inner), m)


def hero():
    W, H = 1500, 1700
    bg = radial((W, H), '#38C4F0', '#2A2C9E', (.5, .46)).convert('RGBA')
    rays = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(rays)
    c = (W * .5, H * .50)
    for i in range(14):
        a, b = 2 * math.pi * i / 14 + .1, math.pi / 14
        d.polygon([c] + [(c[0] + 2200 * math.cos(a + k * b / 2), c[1] + 2200 * math.sin(a + k * b / 2)) for k in (-1, 1)], fill=(255, 255, 255, 26))
    bg.alpha_composite(rays)
    ch = fit(cut('hero'), 1440)
    x, y = (W - ch.width) // 2 + 20, 140
    sh = Image.new('RGBA', (W, H))
    ImageDraw.Draw(sh).ellipse((x + ch.width * .20, y + ch.height - 105, x + ch.width * .98, y + ch.height + 45), fill=(18, 14, 80, 170))
    bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    bg.alpha_composite(ch, (x, y))
    bg.convert('RGB').save(os.path.join(out, 'timbre_pose.png'), optimize=True)


def sheet():
    S = 1770
    bg = Image.new('RGBA', (S, S), '#5E5E5E')

    def put(im, h, cx, bottom):
        im = fit(im, h)
        bg.alpha_composite(im, (round(cx - im.width / 2), round(bottom - im.height)))
    put(cut('face_fil'), 470, 480, 560)
    put(cut('dos_fil'), 470, 250, 1080)
    put(cut('cote2_fil'), 470, 390, 1600)
    st = cut('tampon_fil')
    put(st, 180, 130, 545)
    put(st, 340, 720, 1130)
    put(cut('tq2_fil'), 980, 1300, 1290)
    bg.convert('RGB').save(os.path.join(out, 'timbre_mesh.png'), optimize=True)


hero()
sheet()
