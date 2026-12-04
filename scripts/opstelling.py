#!/usr/bin/env python3
"""Hoofdbeeld voor een telefoonartikel: de toestellen uit het artikel naast elkaar, vrijstaand op een effen kleurvlak.

Zoals Which? en AndroidPlanet het keuzeveld tonen: de lezer ziet meteen waaruit hij kiest. Gemaakt uit de
fabrieksfoto's (public/img/vrij), dus echt en zonder AI. Elk artikel vergelijkt een andere set, dus elk beeld is uniek.

Gebruik: python3 scripts/opstelling.py <slug> [--n 5] [--kleur '#dfe8f1'] [--koppel]
Doel: public/img/thema/opstelling-<slug>-{400,800,1200}.webp. Met --koppel ook in src/data/beelden.json."""
import argparse, hashlib, json, os, re
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
VRIJ = json.load(open(os.path.join(ROOT, 'src/data/beelden.json'), encoding='utf-8'))['vrij']
# Rustige, effen kleurvlakken (geen verloop, geen gloed). Keuze vast per slug.
KLEUREN = ['#dfe7ee', '#e6ecdf', '#efe6da', '#e3e0ec', '#dcebe8', '#f0e3e1', '#e9e6d6']
W, H = 1600, 1200


def toestellen(slug: str, n: int) -> list:
    fm = open(os.path.join(ROOT, f'src/content/artikelen/{slug}.md'), encoding='utf-8').read().split('---')[1]
    picks = re.findall(r'^\s+product:\s*"?([a-z0-9-]+)"?', fm, re.M)
    blok = re.search(r'^products:\s*\[(.*?)\]', fm, re.M | re.S)
    prods = re.findall(r'"([a-z0-9-]+)"', blok.group(1)) if blok else []
    ids = list(dict.fromkeys(picks + prods))
    return [i for i in ids if i in VRIJ][:n]


def vrijstaand(pid: str) -> Image.Image:
    """Fabrieksfoto zonder achtergrond: vul de lichte achtergrond vanaf de randen op en maak die doorzichtig."""
    im = Image.open(os.path.join(ROOT, 'public' + VRIJ[pid]['srcset'][-1].split(' ')[0])).convert('RGB')
    w, h = im.size
    vlak = Image.new('RGB', (w + 2, h + 2), (245, 241, 238))
    vlak.paste(im, (1, 1))
    ImageDraw.floodfill(vlak, (0, 0), (255, 0, 255), thresh=22)
    # Onder het toestel zit in de fabrieksfoto vaak een lichte sokkel of spiegeling: die ook weg, alleen in de onderste strook.
    px = vlak.load()
    for y in range(int(h * 0.9), h + 2):
        for x in range(w + 2):
            r, g, b_ = px[x, y]
            if (r, g, b_) != (255, 0, 255) and min(r, g, b_) > 190 and max(r, g, b_) - min(r, g, b_) < 24:
                px[x, y] = (255, 0, 255)
    px = vlak.load()
    masker = Image.new('L', (w, h), 255)
    mp = masker.load()
    for y in range(h):
        for x in range(w):
            if px[x + 1, y + 1] == (255, 0, 255):
                mp[x, y] = 0
    masker = masker.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    uit = im.convert('RGBA')
    uit.putalpha(masker)
    return uit.crop(uit.getbbox())


def maak(slug: str, n: int, kleur: str | None) -> str:
    ids = toestellen(slug, n)
    if len(ids) < 2:
        raise SystemExit(f'{slug}: minder dan twee toestellen met fabrieksfoto')
    kleur = kleur or KLEUREN[int(hashlib.md5(slug.encode()).hexdigest(), 16) % len(KLEUREN)]
    doek = Image.new('RGBA', (W, H), kleur)
    stukken = [vrijstaand(i) for i in ids]
    hoogte = int(H * (0.74 if len(ids) <= 3 else 0.66))
    stukken = [s.resize((max(1, round(s.width * hoogte / s.height)), hoogte), Image.LANCZOS) for s in stukken]
    # Iets gekanteld, om en om, zoals toestellen die op tafel tegen elkaar aan staan.
    hoeken = [-5, 3, -2, 4, -4, 2][:len(stukken)]
    stukken = [s.rotate(a, resample=Image.BICUBIC, expand=True) for s, a in zip(stukken, hoeken)]
    totaal = sum(s.width for s in stukken)
    ruimte = W * 0.86
    stap = min(1.0, ruimte / totaal)  # overlap als het niet past
    x = (W - min(totaal, ruimte)) / 2
    basis = int(H * 0.88)
    for s in stukken:
        # Contactschaduw: een smalle, zachte ellips onder het toestel.
        sch = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sch).ellipse((x + s.width * 0.12, basis - 14, x + s.width * 0.88, basis + 16), fill=(40, 35, 30, 70))
        doek.alpha_composite(sch.filter(ImageFilter.GaussianBlur(14)))
        doek.alpha_composite(s, (int(x), basis - s.height))
        x += s.width * stap
    doek = doek.convert('RGB')
    beeld_id = f'opstelling-{slug}'
    for b in (400, 800, 1200):
        doek.resize((b, b * 3 // 4), Image.LANCZOS).save(os.path.join(ROOT, f'public/img/thema/{beeld_id}-{b}.webp'), 'WEBP', quality=84, method=6)
    return beeld_id


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('slug')
    ap.add_argument('--n', type=int, default=5)
    ap.add_argument('--kleur')
    ap.add_argument('--koppel', action='store_true')
    a = ap.parse_args()
    beeld_id = maak(a.slug, a.n, a.kleur)
    if a.koppel:
        pad = os.path.join(ROOT, 'src/data/beelden.json')
        d = json.load(open(pad, encoding='utf-8'))
        d['artikel'][a.slug] = beeld_id
        with open(pad, 'w', encoding='utf-8') as f:
            json.dump(d, f, indent=2, ensure_ascii=False)
            f.write('\n')
    print(f'{beeld_id}: {", ".join(toestellen(a.slug, a.n))}')
