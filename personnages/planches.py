"""Assemble les images finales à partir des rendus transparents.
Usage : python planches.py <personnage> <rendus> <sortie>   ou   python planches.py groupe <sortie> <rendu.png>..."""
import math
import os
import sys
from PIL import Image, ImageDraw, ImageFilter



def cut(path):
    im = Image.open(path).convert('RGBA')
    return im.crop(im.getbbox())


def fit(im, h):
    return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


def radial(size, inner, outer, center):
    w, h = size
    g = Image.radial_gradient('L').resize((int(max(w, h) * 1.7),) * 2, Image.BICUBIC)
    m = Image.new('L', size, 255)
    m.paste(g, (int(center[0] * w - g.width / 2), int(center[1] * h - g.height / 2)))
    return Image.composite(Image.new('RGB', size, outer), Image.new('RGB', size, inner), m)


def burst(W, H, inner, outer):
    """Fond de présentation : dégradé radial et rayons."""
    bg = radial((W, H), inner, outer, (.5, .46)).convert('RGBA')
    rays = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(rays)
    c, R = (W * .5, H * .50), W + H
    for i in range(14):
        a, b = 2 * math.pi * i / 14 + .1, math.pi / 28
        d.polygon([c] + [(c[0] + R * math.cos(a + k * b), c[1] + R * math.sin(a + k * b)) for k in (-1, 1)], fill=(255, 255, 255, 26))
    bg.alpha_composite(rays)
    return bg


def stand(bg, im, x, y, shade, a=.20, b=.98):
    """Pose un personnage avec son ombre au sol ; a et b bornent l'ombre en largeur."""
    sh = Image.new('RGBA', bg.size)
    ImageDraw.Draw(sh).ellipse((x + im.width * a, y + im.height - 105, x + im.width * b, y + im.height + 45), fill=shade)
    bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    bg.alpha_composite(im, (round(x), round(y)))


STYLE = {   # fond, ombre, hauteur du personnage, bornes de l'ombre, hauteurs dans la planche filaire
    'timbre': (('#38C4F0', '#2A2C9E'), (18, 14, 80, 170), 1440, (.20, .98), 470, 980),
    'gros_sel': (('#FFC24A', '#D8432F'), (84, 14, 40, 165), 1130, (.12, .92), 440, 830),
}


def hero(who, src, out):
    colors, shade, h, (a, b), *_ = STYLE[who]
    W, H = 1500, 1700
    bg, ch = burst(W, H, *colors), fit(cut(os.path.join(src, 'hero.png')), h)
    if ch.width > W - 90:
        ch = fit(ch, round(h * (W - 90) / ch.width))
    stand(bg, ch, (W - ch.width) / 2, H - 120 - ch.height - max(0, (H - 260 - ch.height) / 2), shade, a, b)
    bg.convert('RGB').save(os.path.join(out, who + '_pose.png'), optimize=True)


def sheet(who, src, out):
    small, big = STYLE[who][4:]
    im = lambda n: cut(os.path.join(src, n + '_fil.png'))
    bg = Image.new('RGBA', (1770, 1770), '#5E5E5E')

    def put(im, h, cx, bottom):
        im = fit(im, h)
        bg.alpha_composite(im, (round(cx - im.width / 2), round(bottom - im.height)))
    put(im('face'), small, 480 if who == 'timbre' else 540, 560)
    put(im('dos'), small, 250 if who == 'timbre' else 270, 1080)
    put(im('cote2'), small, 390, 1600)
    st = im('accessoire')
    k = 1 if who == 'timbre' else 1.15
    put(st, round(180 * k), 130, 545)
    put(st, round(340 * k), 720, 1130 if who == 'timbre' else 1230)
    put(im('tq2'), big, 1300, 1290)
    bg.convert('RGB').save(os.path.join(out, who + '_mesh.png'), optimize=True)


if __name__ == '__main__':
    if sys.argv[1] == 'groupe':
        out, paths = sys.argv[2], sys.argv[3:]
        ims = [fit(cut(p), h) for p, h in zip(paths, (1120, 1000))]
        W, H = 2200, 1400
        bg = burst(W, H, '#7C6BF2', '#2B1C78')
        gap = (W - sum(i.width for i in ims)) / (len(ims) + 1)
        x = gap
        for im, (a, b) in zip(ims, ((.20, .98), (.12, .92))):
            stand(bg, im, x, H - 130 - im.height, (16, 8, 60, 170), a, b)
            x += im.width + gap
        bg.convert('RGB').save(out, optimize=True)
    else:
        hero(*sys.argv[1:4])
        sheet(*sys.argv[1:4])
