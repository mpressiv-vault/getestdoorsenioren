#!/usr/bin/env python3
"""Kaartbeeld voor vs-artikelen: de fabrieksfoto's van de twee toestellen naast elkaar, zoals in de kop van de pagina.
Zo krijgt elk vs-artikel een eigen beeld zonder een sfeerbeeld van een ander artikel te lenen.
Doel: public/img/thema/vs-<slug>-{400,800,1200}.webp. Koppeling in src/data/beelden.json."""
import glob, json, os, re
from PIL import Image
ROOT = os.path.join(os.path.dirname(__file__), '..')
VRIJ = json.load(open(os.path.join(ROOT, 'src/data/beelden.json')))['vrij']
ACHTERGROND = (245, 241, 238)

def toestellen(md):
    fm = open(md, encoding='utf-8').read().split('---')[1]
    if not re.search(r'^type:\s*"?vs"?', fm, re.M):
        return None
    blok = re.search(r'^products:\s*\[(.*?)\]', fm, re.M | re.S) or re.search(r'^products:\s*\n((?:\s+-.*\n)+)', fm, re.M)
    return re.findall(r'"?([a-z0-9-]+)"?', blok.group(1).replace('-', '-'))[:2] if blok else None

def foto(pid):
    v = VRIJ.get(pid)
    if v:
        return Image.open(os.path.join(ROOT, 'public' + v['srcset'][-1].split(' ')[0])).convert('RGB')
    return Image.open(os.path.join(ROOT, f'public/img/studio/{pid}-800.webp')).convert('RGB')

for md in sorted(glob.glob(os.path.join(ROOT, 'src/content/artikelen/*.md'))):
    ids = toestellen(md)
    if not ids or len(ids) < 2:
        continue
    slug = os.path.basename(md)[:-3]
    doek = Image.new('RGB', (1200, 900), ACHTERGROND)
    for i, pid in enumerate(ids):
        im = foto(pid)
        schaal = min(720 / im.height, 440 / im.width)
        im = im.resize((round(im.width * schaal), round(im.height * schaal)), Image.LANCZOS)
        x = (300 if i == 0 else 900) - im.width // 2
        doek.paste(im, (x, (900 - im.height) // 2))
    for w in (400, 800, 1200):
        doek.resize((w, w * 3 // 4), Image.LANCZOS).save(os.path.join(ROOT, f'public/img/thema/vs-{slug}-{w}.webp'), 'WEBP', quality=82, method=6)
    print(slug, ids)
