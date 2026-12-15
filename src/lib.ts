import products from './data/products.json';
import partners from './data/partners.json';

export type Product = (typeof products)[number];
// Senifone S1 staat overal bovenaan: in elke productlijst, tabel en overzicht (Michel, 15-12-2026).
export const UITGELICHT = 'senifone-s1';
export const eerst = <T,>(xs: T[], id: (x: T) => string = (x: any) => x) => [...xs].sort((a, b) => +(id(b) === UITGELICHT) - +(id(a) === UITGELICHT));
export const allProducts = eerst(products as Product[], (p) => p.id);
export const byId = (id: string) => allProducts.find((p) => p.id === id);

export const euro = (n?: number | null) =>
  n == null ? 'prijs onbekend' : new Intl.NumberFormat('nl-NL', { style: 'currency', currency: 'EUR', maximumFractionDigits: n % 1 ? 2 : 0 }).format(n);

export const datum = (d: Date | string) =>
  new Intl.DateTimeFormat('nl-NL', { day: 'numeric', month: 'long', year: 'numeric' }).format(new Date(d));

/** Korte datum voor smalle schermen: 30 nov 2026. */
export const datumKort = (d: Date | string) =>
  new Intl.DateTimeFormat('nl-NL', { day: 'numeric', month: 'short', year: 'numeric' }).format(new Date(d)).replace('.', '');

const UTM = 'utm_source=getestdoorsenioren&utm_medium=referral&utm_campaign=vergelijking';

/** Koopknoppen: partnerlink als die er is, anders gewone link met UTM. */
export function koopLinks(p: any): { label: string; url: string; affiliate: boolean; prijs?: number | null }[] {
  return (p.koop ?? []).map((k: any) => {
    const partner = (partners as any)[k.partner] ?? {};
    const tpl: string | undefined = partner.link_template;
    const url = tpl ? tpl.replace('{url}', encodeURIComponent(k.url)) : k.url + (k.url.includes('?') ? '&' : '?') + UTM;
    return { label: partner.naam ?? k.naam ?? k.partner, url, affiliate: Boolean(tpl), prijs: k.prijs ?? null };
  });
}

export const yesNo = (v: any) => (v === true ? 'Ja' : v === false ? 'Nee' : v == null || v === 'onbekend' ? 'Onbekend' : String(v));

/** Koopknoppen gesorteerd op prijs, laagste eerst (zonder prijs achteraan). */
export const koopLinksOpPrijs = (p: any) => koopLinks(p).map((l, i) => ({ l, i })).sort((a, b) => (a.l.prijs ?? Infinity) - (b.l.prijs ?? Infinity) || a.i - b.i).map((x) => x.l);

/** Hulp op afstand: bij null maar een gevulde toelichting niet "Onbekend", maar "Deels" of "Zie toelichting", met de toelichting erbij. */
export function beheer(p: any): { waarde: string; detail?: string } {
  const v = p?.beheer_op_afstand;
  const d: string = (p?.beheer_detail ?? '').trim();
  if (v === true || v === false) return { waarde: yesNo(v) };
  if (!d || /^onbekend\b/i.test(d)) return { waarde: 'Onbekend' };
  const kort = d.replace(/^deels\s*[,:]\s*/i, '');
  const detail = kort.charAt(0).toUpperCase() + kort.slice(1).replace(/\s*$/, '') + (/[.!?]$/.test(kort.trim()) ? '' : '.');
  return { waarde: /^deels\b/i.test(d) ? 'Deels' : 'Zie toelichting', detail };
}

import fs from 'node:fs';
/** Productbeelden: studio (officiële foto op warme achtergrond) en sfeer (AI-beeld op basis van die foto). */
export type BeeldSoort = 'studio' | 'sfeer';
const MATEN: Record<BeeldSoort, [number, number, number]> = { studio: [400, 800, 800], sfeer: [800, 1200, 900] };
export const heeftBeeld = (soort: BeeldSoort, id?: string) => !!id && fs.existsSync(`public/img/${soort}/${id}-${MATEN[soort][0]}.webp`);
export const beeld = (soort: BeeldSoort, id: string) => {
  const [s, l, h] = MATEN[soort];
  const klein = soort === 'sfeer' && fs.existsSync(`public/img/sfeer/${id}-400.webp`) ? `/img/sfeer/${id}-400.webp 400w, ` : '';
  return { src: `/img/${soort}/${id}-${s}.webp`, srcset: `${klein}/img/${soort}/${id}-${s}.webp ${s}w, /img/${soort}/${id}-${l}.webp ${l}w`, width: l, height: h };
};

/* ---------- Productsoorten naast telefoons (soorten.json) ---------- */
import soortenData from './data/soorten.json';
export type Veld = { veld: string; label: string; eenheid?: string; soort: 'getal' | 'ja-nee' | 'tekst' };
export type Soort = { enkel: string; meervoud: string; groep: string; hub: string; cluster: string; prijs_per?: string; velden: Veld[]; checks: { veld: string; label: string; nee?: string }[] };
export const soorten = Object.fromEntries(Object.entries(soortenData).filter(([k]) => !k.startsWith('_'))) as Record<string, Soort>;
/** Soort van een product, of null voor een telefoon. */
export const soortVan = (p: any): Soort | null => (p?.soort && soorten[p.soort]) || null;
export const telefoons = allProducts.filter((p: any) => !soortVan(p));
const getal = (n: number) => String(n).replace('.', ',');
/** Waarde van een veld zoals de lezer hem ziet. */
export function veldWaarde(p: any, v: Veld): string {
  const x = p?.[v.veld];
  if (x == null || x === '' || x === 'onbekend') return 'Onbekend';
  if (v.soort === 'ja-nee') return yesNo(x);
  if (v.soort === 'getal' && typeof x === 'number') return v.eenheid ? `${getal(x)} ${v.eenheid}` : getal(x);
  return String(x);
}
/** Prijs met eenheid: "€ 24,95 per maand" bij een dienst. */
export const prijsTekst = (p: any, n?: number | null) => { const per = p?.prijs?.per ?? soortVan(p)?.prijs_per; const e = euro(n); return per && per !== 'eenmalig' && n != null ? `${e} per ${per}` : e; };
/** Woord voor een product in lijsten: toestellen, of de soort. */
export const meervoud = (ps: any[]) => { const s = ps.map(soortVan); return s.length && s.every((x) => x && x === s[0]) ? s[0]!.meervoud : 'toestellen'; };

/* ---------- Hubs (categorieën) ---------- */
import hubsData from './data/hubs.json';
import beeldenData from './data/beelden.json';
export type Hub = { key: string; label: string; nav?: string; titel: string; pillar: string | null; intro: string; beeld: string; menu?: { label: string; href: string }[] };
export const hubs = hubsData as Hub[];
const onbekendeHub = (key: string): Hub => ({ key, label: key.charAt(0).toUpperCase() + key.slice(1), titel: key.charAt(0).toUpperCase() + key.slice(1), pillar: null, intro: '', beeld: '' });
export const hubVan = (key?: string): Hub => hubs.find((h) => h.key === (key ?? 'telefoons')) ?? onbekendeHub(key ?? 'telefoons');
/** URL van de hub: de pillar als die er is, anders de overzichtspagina /<key>/. */
export const hubUrl = (h: Hub) => `/${h.pillar ?? h.key}/`;
/** Hubs met minstens één gepubliceerd artikel, in de volgorde van het register (onbekende hubs achteraan). */
export function actieveHubs(artikelen: any[]): Hub[] {
  const keys = new Set(artikelen.map((e) => e.data.hub));
  const bekend = hubs.filter((h) => keys.has(h.key));
  const extra = [...keys].filter((k) => !hubs.some((h) => h.key === k)).map(onbekendeHub);
  return [...bekend, ...extra];
}

/* ---------- Kaartbeeld per artikel ---------- */
export const heeftThema = (id?: string) => !!id && fs.existsSync(`public/img/thema/${id}-800.webp`);
export const themaBeeld = (id: string) => ({ src: `/img/thema/${id}-800.webp`, srcset: `/img/thema/${id}-400.webp 400w, /img/thema/${id}-800.webp 800w, /img/thema/${id}-1200.webp 1200w`, width: 1200, height: 900 });
export type KaartBeeld = { src: string; srcset: string; width: number; height: number; soort: 'sfeer' | 'studio' | 'thema'; alt: string; caption: string };
/** Beeld bij een product-id of thema-id: sfeer > studio > thema. */
export function beeldVoor(id?: string): KaartBeeld | null {
  if (!id) return null;
  const p = byId(id);
  if (heeftBeeld('sfeer', id)) return { ...beeld('sfeer', id), soort: 'sfeer', alt: `${p?.naam ?? id}, sfeerbeeld (met AI gemaakt)`, caption: `${p?.naam ?? id}. Sfeerbeeld, met AI gemaakt op basis van de fabrieksfoto.` };
  if (heeftBeeld('studio', id)) return { ...beeld('studio', id), soort: 'studio', alt: `${p?.naam ?? id}, productfoto`, caption: `${p?.naam ?? id}, fabrieksfoto.` };
  if (heeftThema(id) && id.startsWith('vs-')) return { ...themaBeeld(id), soort: 'thema', alt: '', caption: "Fabrieksfoto's van beide toestellen." };
  if (heeftThema(id) && id.startsWith('opstelling-')) return { ...themaBeeld(id), soort: 'thema', alt: '', caption: "Fabrieksfoto's van de toestellen in dit artikel." };
  if (heeftThema(id) && id.startsWith('foto-')) return { ...themaBeeld(id), soort: 'thema', alt: '', caption: 'Met AI gemaakt.' };
  if (heeftThema(id)) return { ...themaBeeld(id), soort: 'thema', alt: '', caption: 'Sfeerbeeld, met AI gemaakt.' };
  return null;
}

/* ---------- Eén beeld, één pagina ----------
   Elk sfeer- of themabeeld hoort bij precies één pagina: een artikel, een onderwerp of een vaste pagina.
   Kaarten tonen het beeld van de pagina waar ze naartoe linken. Fabrieksfoto's (studio, vrij, aanzicht)
   vallen erbuiten: die tonen het toestel zelf in tabellen en keuzelijsten. */
const vastPerArtikel: Record<string, string> = (beeldenData as any).artikel ?? {};
const vastPerPagina: Record<string, string> = (beeldenData as any).pagina ?? {};
/** Hoofdbeeld van een artikel: vaste koppeling in beelden.json, anders hero, anders eerste keuze of toestel. Geen terugval op het beeld van het onderwerp: zo kregen negen artikelen hetzelfde traplift-beeld. */
export function artikelBeeld(e: any): KaartBeeld | null {
  const d = e.data;
  for (const k of [vastPerArtikel[e.id], d.hero, ...(d.picks ?? []).map((p: any) => p.product), ...(d.products ?? [])]) {
    const b = beeldVoor(k);
    if (b) return b;
  }
  return null;
}
/** Beeld van een vaste pagina (over-ons, zo-vergelijken-wij), vastgelegd in beelden.json onder "pagina". */
export const paginaBeeld = (slug: string) => beeldVoor(vastPerPagina[slug]);
/** Wie bezit welk beeld: src -> URL van de pagina. Stopt de build bij een dubbel of een artikel zonder eigen beeld. */
export function beeldEigenaars(artikelen: any[]): Map<string, string> {
  const eigenaar = new Map<string, string>();
  const fouten: string[] = [];
  const claim = (src: string, url: string) => {
    const al = eigenaar.get(src);
    if (al && al !== url) fouten.push(`${src} staat op ${al} en op ${url}`);
    else eigenaar.set(src, url);
  };
  for (const e of artikelen) {
    const b = artikelBeeld(e);
    if (b) claim(b.src, `/${e.id}/`);
    else fouten.push(`/${e.id}/ heeft geen eigen beeld`);
  }
  for (const h of actieveHubs(artikelen)) {
    const b = beeldVoor(h.beeld);
    if (b) claim(b.src, hubUrl(h));
    else fouten.push(`onderwerp ${h.key} heeft geen beeld in hubs.json`);
  }
  for (const slug of Object.keys(vastPerPagina)) {
    const b = paginaBeeld(slug);
    if (b) claim(b.src, `/${slug}/`);
    else fouten.push(`/${slug}/: beeld ${vastPerPagina[slug]} bestaat niet`);
  }
  if (fouten.length) throw new Error(`Beelden niet uniek. Elk beeld hoort bij één pagina. Kies een toestel waarvan het sfeerbeeld nog vrij is, of maak een eigen beeld: python3 scripts/themabeeld.py <slug> \"<scène>\"\n- ${fouten.join('\n- ')}`);
  return eigenaar;
}

/* ---------- Labels ---------- */
export const typeLabel: Record<string, string> = { pillar: 'Overzicht', vergelijking: 'Koopadvies', product: 'Toestel', vs: 'Vergelijking', gids: 'Gids', pagina: 'Pagina' };
export const leestijd = (e: any) => Math.max(2, Math.round((e.body ?? '').split(/\s+/).length / 200));
export const iso = (d: Date) => d.toISOString().slice(0, 10);
const KORT: Record<string, string> = { seniorensmartphone: 'Seniorensmartphone', smartphone: 'Smartphone', klaptelefoon: 'Klaptelefoon', toetsentelefoon: 'Toetsentelefoon', huistelefoon: 'Huistelefoon' };
/** Korte soortnaam voor kaarten. */
export const kortType = (p: any) => KORT[p?.type] ?? p?.type_label ?? p?.type ?? '';

/* ---------- Aanzichten per toestel (scripts/aanzichten.py) ---------- */
export type Aanzicht = { soort: string; src: string; srcset: string; width: number; height: number; label: string; bijschrift: string; alt: string; vorm: 'vrij' | 'scherm' | 'achter' | 'sfeer' };
const LABEL: Record<string, string> = { scherm: 'Scherm van dichtbij', achter: 'Ander aanzicht' };
/** Beelden voor de galerij op de productpagina: fabrieksfoto strak om het toestel, close-up, tweede aanzicht, sfeerbeeld. Ontbreekt iets, dan slaat hij het over.
 *  Het sfeerbeeld alleen als geen artikel het als eigen beeld gebruikt (zie beeldEigenaars). */
export function aanzichten(p: any, eigenaars?: Map<string, string>): Aanzicht[] {
  const id = p.id;
  const naam = p.naam ?? id;
  const uit: Aanzicht[] = [];
  const vrij = (beeldenData as any).vrij?.[id];
  if (vrij && fs.existsSync(`public${vrij.srcset[0].split(' ')[0]}`)) {
    uit.push({ soort: 'vrij', vorm: 'vrij', src: vrij.srcset[vrij.srcset.length - 1].split(' ')[0], srcset: vrij.srcset.join(', '), width: vrij.w, height: vrij.h, label: 'Fabrieksfoto', bijschrift: 'Fabrieksfoto.', alt: `${naam}, fabrieksfoto van de voorkant` });
  } else if (heeftBeeld('studio', id)) {
    const b = beeld('studio', id);
    uit.push({ soort: 'studio', vorm: 'vrij', ...b, label: 'Fabrieksfoto', bijschrift: 'Fabrieksfoto.', alt: `${naam}, fabrieksfoto van de voorkant` });
  }
  for (const a of ((beeldenData as any).aanzichten?.[id] ?? []) as any[]) {
    const eerste = a.srcset[0].split(' ')[0];
    if (!fs.existsSync(`public${eerste}`)) continue;
    const toetsen = /^Toetsen/.test(a.bijschrift);
    const label = a.soort === 'scherm' ? (toetsen ? 'Toetsen van dichtbij' : LABEL.scherm) : (a.label ?? (/^Achter/.test(a.bijschrift) ? 'Achterkant' : LABEL.achter));
    uit.push({ soort: a.soort, vorm: a.soort === 'scherm' ? 'scherm' : 'achter', src: a.srcset[a.srcset.length - 1].split(' ')[0], srcset: a.srcset.join(', '), width: a.w, height: a.h, label, bijschrift: a.bijschrift, alt: `${naam}, ${label.toLowerCase()} (${a.bijschrift.replace(/\.$/, '').toLowerCase()})` });
  }
  if (heeftBeeld('sfeer', id) && !eigenaars?.has(beeld('sfeer', id).src)) {
    const b = beeld('sfeer', id);
    uit.push({ soort: 'sfeer', vorm: 'sfeer', ...b, label: 'Sfeerbeeld', bijschrift: 'Sfeerbeeld, met AI gemaakt op basis van de fabrieksfoto.', alt: `${naam}, sfeerbeeld (met AI gemaakt)` });
  }
  return uit.slice(0, 4);
}

/* ---------- Leesbare bronnamen ---------- */
// Bronlabels in products.json bevatten veldnamen ("bol.com (prijzen_gezien, verkrijgbaar_bij)"). Op de site staan gewone woorden.
const VELD: Record<string, string> = {
  prijzen_gezien: 'winkelprijzen', laagste_prijs: 'laagste prijs', adviesprijs_eur: 'adviesprijs', verkrijgbaar_bij: 'verkrijgbaarheid',
  schermgrootte: 'schermgrootte', os: 'besturingssysteem', sos_knop: 'SOS-knop', sos_detail: 'werking van de SOS-knop', hac: 'geschikt voor hoortoestel',
  max_volume_db: 'volume', beheer_op_afstand: 'hulp op afstand', valdetectie: 'valdetectie', oplaadschaal: 'oplaadschaal',
  bijzonderheden: 'overige kenmerken', garantie: 'garantie', whatsapp: 'WhatsApp', netwerk: 'netwerk', camera: 'camera',
  batterij_mah: 'accu', onzeker: 'wat we niet konden controleren', scherm_inch: 'schermgrootte',
};
const BRON: Record<string, string> = {
  'bol.com': 'bol', 'mediamarkt.nl': 'MediaMarkt', 'coolblue.nl': 'Coolblue', 'belsimpel.nl': 'Belsimpel',
  'doro.com': 'Doro', 'emporia.eu': 'Emporia', 'emporiamobile.com': 'Emporia', 'reseller.emporia.at': 'Emporia', 'apple.com': 'Apple',
  'support.apple.com': 'Apple Support', 'samsung.com': 'Samsung', 'senifone.nl': 'Senifone', 'manual.senifone.com': 'Handleiding Senifone',
  'hmd.com': 'HMD', 'nl.shop.hmd.com': 'HMD-winkel', 'gigaset.com': 'Gigaset', 'alectohome.nl': 'Alecto', 'fysic.nl': 'Fysic', 'faq.whatsapp.com': 'WhatsApp, veelgestelde vragen',
};
const WINKEL = new Set(['bol.com', 'mediamarkt.nl', 'coolblue.nl', 'belsimpel.nl']);
const opsom = (xs: string[]) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} en ${xs[xs.length - 1]}`);
export function bronLabel(label: string): string {
  const m = label.match(/^([a-z0-9.-]+\.(?:com|nl|eu|at))(.*)$/i);
  const vervang = (s: string) => s.replace(/\b[a-z]+(?:_[a-z]+)+\b|\b(?:os|hac|onzeker|garantie|bijzonderheden|whatsapp|oplaadschaal|valdetectie|netwerk|camera|schermgrootte)\b/g, (w) => VELD[w] ?? w.replace(/_/g, ' '));
  if (!m) return vervang(label);
  const [, dom, rest] = m;
  const naam = BRON[dom.toLowerCase()] ?? dom;
  const haakjes = rest.match(/^\s*\(([^()]*)\)\s*$/);
  if (haakjes) {
    const velden = [...new Set(haakjes[1].split(',').map((x) => x.trim()).map((x) => VELD[x] ?? vervang(x)))];
    if (WINKEL.has(dom.toLowerCase())) {
      const prijs = velden.filter((v) => /prijs/.test(v));
      const overig = velden.filter((v) => !/prijs/.test(v));
      if (!prijs.length) { const t = opsom(overig); return `${t.charAt(0).toUpperCase()}${t.slice(1)} bij ${naam}`; }
      return `Winkelprijs bij ${naam}${overig.length ? `, met ${opsom(overig)}` : ''}`;
    }
    return `${naam}: ${opsom(velden)}`;
  }
  return naam + vervang(rest);
}
