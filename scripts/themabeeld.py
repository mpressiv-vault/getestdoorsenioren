#!/usr/bin/env python3
"""Eigen themabeeld voor één pagina: maken, omzetten naar webp en koppelen in beelden.json.

Elk sfeer- of themabeeld hoort bij precies één pagina; de build stopt bij een dubbel (beeldEigenaars in src/lib.ts).
Een artikel zonder vrij toestelbeeld (gids, regeling, gemeente) krijgt daarom een eigen themabeeld.

Gebruik:
  python3 scripts/themabeeld.py <slug> "<scène>"          maakt thema-<slug> via Codex' beeldtool en koppelt het
  python3 scripts/themabeeld.py <slug> --png pad.png       zet een bestaand beeld om en koppelt het
  --id <thema-id>   andere id dan thema-<slug>
  --pagina          koppel onder "pagina" (vaste pagina) in plaats van "artikel"

Het beeld komt via Codex op het ChatGPT-abonnement (geen API-kosten, wel Codex-venster). Ruwe PNG's blijven in
~/outputs/crew/senioren-affiliate/beelden-ruw/. Bekijk het beeld voor je het publiceert."""
import argparse, glob, json, os, re, shutil, subprocess, sys, tempfile
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
RUW = os.path.expanduser('~/outputs/crew/senioren-affiliate/beelden-ruw')
STIJL = ("Stijl: redactionele documentairefoto voor een Nederlands consumentenblad, gemaakt met een gewone systeemcamera "
         "(35 mm, rond f/5.6), liggend 4:3. Natuurlijk licht zoals het echt in een Nederlands huis of straat valt, neutrale "
         "kleuren zonder filter of kleurcorrectie-look. Echt en een beetje onvolmaakt: gebruikssporen, een snoer, een krasje, "
         "dingen die net niet recht staan, een gewoon rommelig huishouden. Verboden: gloed, bloom, zachte waas, lichtstralen, "
         "overdreven onscherpe achtergrond, verzadigde of warme filterkleuren, perfecte symmetrie, glanzende plasticachtige "
         "oppervlakken, alles wat er als AI-beeld of render uitziet. Geen mensen, geen handen. Geen tekst, letters, logo's of "
         "merknamen. Het beeld laat zelf zien waar het stuk over gaat. Het moet niet te onderscheiden zijn van een echte foto.")


def maak(beeld_id: str, scene: str) -> str:
    werk = tempfile.mkdtemp(prefix='codex-img-')
    env = {k: v for k, v in os.environ.items() if k not in ('OPENAI_API_KEY', 'OPENAIWHISPRKEY_PERSONALVPS')}
    opdracht = (f"Maak met je ingebouwde beeldgeneratie-tool (gpt-image) precies één beeld en sla het op als "
                f"./{beeld_id}.png in de huidige map. Scène: {scene} {STIJL} Maak geen andere bestanden en stel geen vragen.")
    subprocess.run(['codex', 'exec', '--skip-git-repo-check', '-s', 'workspace-write', '-C', werk, opdracht],
                   env=env, stdin=subprocess.DEVNULL, timeout=900, check=False)
    png = os.path.join(werk, f'{beeld_id}.png')
    if not os.path.exists(png):
        sys.exit(f'Geen beeld gemaakt voor {beeld_id}; zie de uitvoer van codex hierboven.')
    os.makedirs(RUW, exist_ok=True)
    doel = os.path.join(RUW, f'{beeld_id}.png')
    shutil.copy(png, doel)
    return doel


def omzetten(beeld_id: str, png: str) -> None:
    im = Image.open(png).convert('RGB')
    # Bijsnijden naar 4:3, vanuit het midden.
    w, h = im.size
    if abs(w / h - 4 / 3) > 0.01:
        nw, nh = (round(h * 4 / 3), h) if w / h > 4 / 3 else (w, round(w * 3 / 4))
        im = im.crop(((w - nw) // 2, (h - nh) // 2, (w - nw) // 2 + nw, (h - nh) // 2 + nh))
    for b in (400, 800, 1200):
        im.resize((b, b * 3 // 4), Image.LANCZOS).save(os.path.join(ROOT, f'public/img/thema/{beeld_id}-{b}.webp'), 'WEBP', quality=80, method=6)


def eigenaar(beeld_id: str, slug: str, sectie: str):
    """Pagina die dit beeld al heeft (koppeling in beelden.json, hero van een artikel of beeld van een onderwerp), of None."""
    d = json.load(open(os.path.join(ROOT, 'src/data/beelden.json'), encoding='utf-8'))
    for s in ('artikel', 'pagina'):
        for k, v in d.get(s, {}).items():
            if v == beeld_id and not (s == sectie and k == slug):
                return f'{s} {k}'
    for h in json.load(open(os.path.join(ROOT, 'src/data/hubs.json'), encoding='utf-8')):
        if h.get('beeld') == beeld_id:
            return f"onderwerp {h['key']}"
    for md in glob.glob(os.path.join(ROOT, 'src/content/artikelen/*.md')):
        k = os.path.basename(md)[:-3]
        if k != slug and re.search(rf'^hero:\s*"?{re.escape(beeld_id)}"?\s*$', open(md, encoding='utf-8').read().split('---')[1], re.M):
            return f'artikel {k} (hero)'
    return None


def koppel(slug: str, beeld_id: str, sectie: str) -> None:
    pad = os.path.join(ROOT, 'src/data/beelden.json')
    d = json.load(open(pad, encoding='utf-8'))
    d.setdefault(sectie, {})[slug] = beeld_id
    with open(pad, 'w', encoding='utf-8') as f:
        json.dump(d, f, indent=2, ensure_ascii=False)
        f.write('\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('slug')
    ap.add_argument('scene', nargs='?')
    ap.add_argument('--png')
    ap.add_argument('--id')
    ap.add_argument('--pagina', action='store_true')
    a = ap.parse_intermixed_args()
    beeld_id = a.id or f'thema-{a.slug}'
    if os.path.exists(os.path.join(ROOT, f'public/img/thema/{beeld_id}-800.webp')) and not a.png:
        sys.exit(f'{beeld_id} bestaat al. Kies een andere --id.')
    if not a.png and not a.scene:
        sys.exit('Geef een scène of --png.')
    al = eigenaar(beeld_id, a.slug, 'pagina' if a.pagina else 'artikel')
    if al:
        sys.exit(f'{beeld_id} hoort al bij {al}. Elk beeld hoort bij één pagina; kies een andere --id.')
    png = a.png or maak(beeld_id, a.scene)
    omzetten(beeld_id, png)
    koppel(a.slug, beeld_id, 'pagina' if a.pagina else 'artikel')
    print(f'{beeld_id}: public/img/thema/{beeld_id}-{{400,800,1200}}.webp, gekoppeld aan {a.slug}. Bron: {png}')
