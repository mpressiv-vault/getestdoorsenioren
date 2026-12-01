#!/usr/bin/env python3
"""Productbeelden ronde 3: het toestel vult het beeldvak, plus close-up en extra aanzichten.

Alleen fabrieksfoto's, niets verzonnen of geretoucheerd: uitsnijden, schalen en de effen
achtergrond rond het toestel vervangen door de fotokleur van de site (#F7F1EC).

1. Studio: public/img/studio/<id>-{400,800}.webp opnieuw, vierkant, toestel vult 92% (was 82%).
2. Vrij: public/img/vrij/<id>-{w}.webp, strak om het toestel (voor de productpagina).
3. Aanzichten: public/img/aanzicht/<id>-<soort>-{400,800}.webp, verhouding 4:5:
   'scherm' = close-up uit de fabrieksfoto, overige = tweede aanzicht van de fabrikantpagina.
4. Schrijft de lijst naar src/data/beelden.json onder "aanzichten" en "vrij".

Bronnen: ~/outputs/crew/senioren-affiliate/2026-11-04-beeld/{studio,bron,bron/ronde3}.
Herkomst per beeld: design/beeldbronnen-ronde3.md in de nachtrun-map.
"""
import json, os
from PIL import Image, ImageChops, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SRC = os.path.expanduser('~/outputs/crew/senioren-affiliate/2026-11-04-beeld')
OUT = os.path.join(ROOT, 'public', 'img')
BG = (247, 241, 236)
ASPECT = 0.8  # breedte / hoogte van close-up en aanzicht

def plat(im):
    """RGBA of wit/creme naar RGB op de fotokleur: alleen de effen achtergrond aan de randen wordt vervangen."""
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGBA')
        if max(im.size) > 2400:
            im.thumbnail((2400, 2400), Image.LANCZOS)
        bg = Image.new('RGBA', im.size, BG + (255,))
        bg.alpha_composite(im)
        return bg.convert('RGB')
    im = im.convert('RGB')
    if max(im.size) > 2400:  # vullen pixel voor pixel is traag; 2400 px is ruim genoeg voor 800 px uitvoer
        im.thumbnail((2400, 2400), Image.LANCZOS)
    w, h = im.size
    for xy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if sum(abs(a - b) for a, b in zip(im.getpixel(xy), BG)) > 6:
            ImageDraw.floodfill(im, xy, BG, thresh=26)
    return im

def kader(im, drempel=22):
    """Kader van het toestel: alles wat afwijkt van de hoekkleur."""
    rgb = im.convert('RGB')
    ref = Image.new('RGB', rgb.size, rgb.getpixel((2, 2)))
    m = ImageChops.difference(rgb, ref).convert('L').point(lambda v: 255 if v > drempel else 0)
    return m.getbbox()

def schrijf(im, pad, breedtes):
    for w in breedtes:
        h = round(im.height * w / im.width)
        im.resize((w, h), Image.LANCZOS).save(f'{pad}-{w}.webp', 'WEBP', quality=82, method=6)

def vierkant(im, bb, vul):
    x0, y0, x1, y1 = bb
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zijde = max(x1 - x0, y1 - y0) / vul
    doek = Image.new('RGB', (round(zijde), round(zijde)), BG)
    doek.paste(im, (round(zijde / 2 - cx), round(zijde / 2 - cy)))
    return doek

def strak(im, bb, marge=0.035):
    x0, y0, x1, y1 = bb
    m = round(max(x1 - x0, y1 - y0) * marge)
    doek = Image.new('RGB', (x1 - x0 + 2 * m, y1 - y0 + 2 * m), BG)
    doek.paste(im.crop(bb), (m, m))
    return doek

def in_kader(im, aspect=ASPECT, vul=0.9):
    """Heel aanzicht passend in een 4:5-vak, gecentreerd op de fotokleur."""
    bb = kader(im)
    im = im.crop(bb)
    W = max(im.width / vul, im.height * aspect / vul)
    H = W / aspect
    doek = Image.new('RGB', (round(W), round(H)), BG)
    doek.paste(im, (round((W - im.width) / 2), round((H - im.height) / 2)))
    return doek

def uitsnede(im, bb, fx0, fy0, fx1, fy1=None, aspect=ASPECT):
    """Close-up: stuk van het toestel (fracties van het kader), aangevuld tot verhouding 4:5."""
    x0, y0, x1, y1 = bb
    bw, bh = x1 - x0, y1 - y0
    l, t, r = x0 + fx0 * bw, y0 + fy0 * bh, x0 + fx1 * bw
    if fy1 is None:
        b = t + (r - l) / aspect
    else:
        b = y0 + fy1 * bh
        # breedte bijstellen tot 4:5, om het midden
        mid, half = (l + r) / 2, (b - t) * aspect / 2
        l, r = mid - half, mid + half
    return im.crop((round(l), round(t), round(r), round(b)))

# Close-ups: bron (origineel van de fabrikant) en uitsnede als fracties van het toestelkader.
# Standaard per soort; afwijkingen per toestel hieronder.
STANDAARD = {
    'seniorensmartphone': (0.03, 0.10, 0.97),
    'smartphone': (0.03, 0.10, 0.97),
    'toetsentelefoon': (0.02, 0.50, 0.98, 0.99),
    'klaptelefoon': (0.02, 0.58, 0.98, 0.99),
    'huistelefoon': (0.10, 0.25, 0.90, 0.99),
}
CLOSEUP = {
    # Senifone: hogere resolutie uit de startscherm-afbeelding op senifone.nl (alleen het toestel, zonder tekst).
    'senifone-s1': dict(bron='bron/ronde3/senifone-startscherm-grote-knoppen.png', kader=(1955, 720, 3105, 3125), uit=(0.05, 0.10, 0.95)),
    'alecto-cw30': dict(uit=(0.40, 0.06, 1.0, 0.62)),
    'gigaset-e720': dict(uit=(0.25, 0.28, 0.75, 0.74)),
    'fysic-fx-9000': dict(uit=(0.25, 0.30, 0.75, 0.70)),
}
# Na controle van het contactblad: het scherm toont alleen een achtergrondplaatje (Samsung, iPhone, SMART.8)
# of de bron is te klein (Aurora A20: 284 px).
GEEN_CLOSEUP = {'samsung-galaxy-a17', 'samsung-galaxy-a17-5g', 'samsung-galaxy-a18', 'apple-iphone-17e', 'emporia-smart-8', 'doro-aurora-a20'}

# Tweede aanzichten van de productpagina van de fabrikant (zie beeldbronnen-ronde3.md).
EXTRA = {
    'doro-aurora-a30': [dict(soort='achter', bron='bron/ronde3/doro-aurora-a30-image-graphite.jpg', bijschrift='Achter- en voorkant, met de SOS-knop achterop. Fabrieksfoto.')],
    'emporia-smart-8': [dict(soort='achter', bron='bron/ronde3/emporia8-rear.png', bijschrift='Achterkant met de rode noodknop. Fabrieksfoto.')],
    'samsung-galaxy-a18': [dict(soort='achter', bron='bron/ronde3/samsung-galaxy-a18-voor-achter.png', bijschrift='Achter- en voorkant. Fabrieksfoto.')],
    'apple-iphone-17e': [dict(soort='achter', bron='bron/ronde3/apple-colors__b1yu552rgbte.jpg', bijschrift='Achterkant en zijknoppen, in drie kleuren. Fabrieksfoto.', vul=0.98)],
}

def main():
    producten = json.load(open(os.path.join(ROOT, 'src', 'data', 'products.json')))
    for d in ('vrij', 'aanzicht'):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)
    data = {'vrij': {}, 'aanzichten': {}}
    for p in producten:
        pid, soort = p['id'], p.get('type')
        studio_f = os.path.join(SRC, 'studio', f'{pid}.jpg')
        if not os.path.exists(studio_f):
            continue
        st = Image.open(studio_f).convert('RGB')
        bb = kader(st)
        schrijf(vierkant(st, bb, 0.92), os.path.join(OUT, 'studio', pid), (400, 800))
        v = strak(st, bb)
        breed = (round(v.width * 520 / v.height), round(v.width * 1040 / v.height)) if v.height >= 1040 else (round(v.width * 520 / v.height), v.width)
        schrijf(v, os.path.join(OUT, 'vrij', pid), breed)
        data['vrij'][pid] = {'w': breed[-1], 'h': round(v.height * breed[-1] / v.width), 'srcset': [f'/img/vrij/{pid}-{w}.webp {w}w' for w in breed]}

        lijst = []
        if pid not in GEEN_CLOSEUP:
            c = CLOSEUP.get(pid, {})
            if c.get('bron'):
                bron = plat(Image.open(os.path.join(SRC, c['bron'])).crop(c['kader']))
                kb = (0, 0, bron.width, bron.height)
            else:
                kandidaten = [f for f in os.listdir(os.path.join(SRC, 'bron')) if os.path.splitext(f)[0] == pid]
                bron = plat(Image.open(os.path.join(SRC, 'bron', kandidaten[0])))
                kb = kader(bron)
            fr = c.get('uit') or STANDAARD.get(soort)
            cu = uitsnede(bron, kb, *fr)
            maten = [w for w in (400, 800) if w <= cu.width] or [cu.width]
            schrijf(cu, os.path.join(OUT, 'aanzicht', f'{pid}-scherm'), maten)
            lijst.append({'soort': 'scherm', 'w': maten[-1], 'h': round(cu.height * maten[-1] / cu.width), 'bronbreedte': cu.width,
                          'srcset': [f'/img/aanzicht/{pid}-scherm-{w}.webp {w}w' for w in maten],
                          'bijschrift': 'Toetsen van dichtbij. Uitsnede uit de fabrieksfoto.' if soort in ('toetsentelefoon', 'klaptelefoon', 'huistelefoon') else 'Scherm van dichtbij. Uitsnede uit de fabrieksfoto.'})
        for x in EXTRA.get(pid, []):
            im = in_kader(plat(Image.open(os.path.join(SRC, x['bron']))), vul=x.get('vul', 0.9))
            maten = [w for w in (400, 800) if w <= im.width] or [im.width]
            schrijf(im, os.path.join(OUT, 'aanzicht', f"{pid}-{x['soort']}"), maten)
            lijst.append({'soort': x['soort'], 'w': maten[-1], 'h': round(im.height * maten[-1] / im.width), 'bronbreedte': im.width,
                          'srcset': [f"/img/aanzicht/{pid}-{x['soort']}-{w}.webp {w}w" for w in maten], 'bijschrift': x['bijschrift']})
        if lijst:
            data['aanzichten'][pid] = lijst
    pad = os.path.join(ROOT, 'src', 'data', 'beelden.json')
    beelden = json.load(open(pad))
    beelden['_aanzichten'] = 'Gemaakt door scripts/aanzichten.py: vrij = strak om het toestel; aanzichten = close-up en extra fabrieksfoto per toestel.'
    beelden.update(data)
    json.dump(beelden, open(pad, 'w'), ensure_ascii=False, indent=2)
    print(f"vrij {len(data['vrij'])}, toestellen met aanzichten {len(data['aanzichten'])}, beelden {sum(len(v) for v in data['aanzichten'].values())}")

if __name__ == '__main__':
    main()
