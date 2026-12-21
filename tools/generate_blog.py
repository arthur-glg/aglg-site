#!/usr/bin/env python3
"""
generate_blog.py — Générateur de blog Traversées
Usage : python tools/generate_blog.py blog/articles blog
Dépendances : pip install pyyaml markdown
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML manquant — pip install pyyaml")
try:
    import markdown as mdlib
except ImportError:
    sys.exit("markdown manquant — pip install markdown")


# ── Mois français → numéro ────────────────────────────────────────────────────
MOIS = {
    'jan': 1, 'janv': 1,
    'fév': 2, 'fev': 2, 'fevr': 2,
    'mar': 3, 'mars': 3,
    'avr': 4,
    'mai': 5,
    'juin': 6,
    'juil': 7, 'juill': 7,
    'aoû': 8, 'aout': 8, 'août': 8,
    'sep': 9, 'sept': 9,
    'oct': 10,
    'nov': 11,
    'déc': 12, 'dec': 12,
}


def parse_date(s: str) -> tuple:
    """Retourne (année, mois) pour tri chronologique."""
    s = re.sub(r'\.+', ' ', s.strip().lower()).strip()
    parts = s.split()
    if len(parts) >= 2:
        m = MOIS.get(parts[0], 0)
        try:
            y = int(parts[-1])
        except ValueError:
            y = 0
        return (y, m)
    return (0, 0)


# ── Couleur ───────────────────────────────────────────────────────────────────
def _lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_c: str) -> float:
    h = hex_c.lstrip('#')
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def is_dark(hex_c: str) -> bool:
    """True si la couleur est sombre → texte clair requis."""
    return luminance(hex_c) < 0.35


# ── Parsing markdown ──────────────────────────────────────────────────────────
def load_article(path: Path) -> tuple:
    text = path.read_text(encoding='utf-8')
    if text.startswith('---'):
        parts = text.split('---', 2)
        meta = (yaml.safe_load(parts[1]) or {}) if len(parts) >= 3 else {}
        body = parts[2].strip() if len(parts) >= 3 else ''
    else:
        meta, body = {}, text.strip()
    return meta, body


def md_to_html(body: str) -> str:
    conv = mdlib.Markdown(extensions=['tables', 'fenced_code'])
    return conv.convert(body)


# ── Copie d'assets ────────────────────────────────────────────────────────────
def copy_asset(rel: str, src_dir: Path, out_images: Path) -> str:
    if not rel:
        return ''
    src = src_dir / rel
    if not src.exists():
        print(f"  /!\\ Asset introuvable : {src}")
        return ''
    out_images.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, out_images / src.name)
    return f"images/{src.name}"


# ── Chargement et tri des articles ────────────────────────────────────────────
def load_all(articles_dir: Path, out_images: Path) -> list:
    articles = []
    for f in sorted(articles_dir.glob('*.md')):
        meta, body = load_article(f)
        if not meta.get('title'):
            print(f"  /!\\ Ignore (sans titre) : {f.name}")
            continue
        title_color = str(meta.get('title-color', '#5a9ab0'))
        articles.append({
            'id':         0,
            'title':      str(meta.get('title', '')),
            'subtitle':   str(meta.get('subtitle', '')),
            'date':       str(meta.get('date', '')),
            'cat':        str(meta.get('cat', '')),
            'excerpt':    str(meta.get('excerpt', '')),
            'tags':       [str(t) for t in meta.get('tags', [])],
            'background': copy_asset(str(meta.get('background', '')), articles_dir, out_images),
            'charm':      copy_asset(str(meta.get('charm', '')), articles_dir, out_images),
            'titleColor': title_color,
            'tagColor':   str(meta.get('tag-color', '')),
            'dark':       is_dark(title_color),
            'body':       md_to_html(body),
            '_sort':      parse_date(str(meta.get('date', ''))),
        })
    articles.sort(key=lambda a: a['_sort'], reverse=True)
    for i, a in enumerate(articles, 1):
        a['id'] = i
        del a['_sort']
    return articles


# ── Construction du HTML ──────────────────────────────────────────────────────
def build_html(articles: list) -> str:
    layers = [{k: v for k, v in a.items() if k != 'body'} for a in articles]
    content = {str(a['id']): a['body'] for a in articles}
    return (HTML_TEMPLATE
            .replace('/*LAYERS*/ []', json.dumps(layers, ensure_ascii=False))
            .replace('/*CONTENT*/ {}', json.dumps(content, ensure_ascii=False)))


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    p = argparse.ArgumentParser(description='Générateur de blog Traversées')
    p.add_argument('articles', help='Dossier des articles .md (ex: blog/articles)')
    p.add_argument('output',   help='Dossier de sortie (ex: blog)')
    args = p.parse_args()

    articles_dir = Path(args.articles)
    output_dir   = Path(args.output)
    out_images   = output_dir / 'images'

    if not articles_dir.is_dir():
        sys.exit(f"Dossier introuvable : {articles_dir}")

    articles = load_all(articles_dir, out_images)
    if not articles:
        sys.exit("Aucun article trouvé dans " + str(articles_dir))

    print(f"Articles parsés : {len(articles)}")
    output_dir.mkdir(parents=True, exist_ok=True)
    out_file = output_dir / 'index.html'
    out_file.write_text(build_html(articles), encoding='utf-8')
    print(f"Généré : {out_file}")


# ═══════════════════════════════════════════════════════════════════════════════
# TEMPLATE HTML
# ═══════════════════════════════════════════════════════════════════════════════
HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Traversées</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Pirata+One&family=VT323&family=Press+Start+2P&family=Crimson+Pro:ital,wght@0,400;0,600;1,400&display=swap" rel="stylesheet">
<style>
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
html,body,#app{height:100%}
:root{
  --bg-0:#f0ede4;--bg-1:#e8e4d8;--bg-2:#ddd8c8;
  --ink:#1c2418;--ink-2:#3a3d2e;--ink-soft:#6b7060;--ink-faint:#b8b5a4;
  --teal:#2d7a8a;
  --fnt-title:"Pirata One",serif;
  --fnt-flav:"VT323",monospace;
  --fnt-px:"Press Start 2P",monospace;
  --fnt-prose:"Crimson Pro",Georgia,serif;
  --hh:60px;
}
body{background:var(--bg-0);color:var(--ink);font-family:var(--fnt-prose);overflow:hidden}
.app{height:100vh;display:flex;flex-direction:column;background:var(--bg-0);color:var(--ink)}

/* ── Header ── */
.hdr{height:var(--hh);display:flex;align-items:center;padding:0 26px;gap:16px;border-bottom:1px solid var(--ink-faint);flex-shrink:0;background:var(--bg-0);z-index:60;position:relative}
.hdr-name{font-family:var(--fnt-title);font-size:28px;color:var(--ink);cursor:pointer;user-select:none;letter-spacing:.02em}
.hdr-r{margin-left:auto;display:flex;gap:10px;align-items:center}
.nbtn{font-family:var(--fnt-px);font-size:6px;color:var(--ink-soft);background:none;border:1px solid var(--ink-faint);padding:5px 9px;cursor:pointer;border-radius:2px;letter-spacing:.07em;transition:color .15s,border-color .15s,background .15s;line-height:1;text-decoration:none;display:inline-flex;align-items:center}
.nbtn:hover,.nbtn.on{color:var(--ink);border-color:var(--teal);background:rgba(45,122,138,.08)}

/* ── Scroll ── */
.scroll{flex:1;overflow-y:auto;overflow-x:hidden;position:relative}
.scroll::-webkit-scrollbar{width:4px}
.scroll::-webkit-scrollbar-thumb{background:var(--ink-faint);border-radius:2px}

/* ── Blob list ── */
.blob-list{padding:56px 32px 120px;display:flex;flex-direction:column;align-items:center;position:relative}

/* ── Blob card ── */
.bc{position:relative;overflow:hidden;cursor:pointer;border-radius:3px;width:100%}
.bc-svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible;transition:filter .55s ease}
.bc-img-wrap{position:absolute;inset:0;transition:filter .55s ease}
.bc:hover .bc-svg,.bc:hover .bc-img-wrap{filter:brightness(1.06) saturate(1.05)}
.bc-glow{position:absolute;inset:0;z-index:7;pointer-events:none;transition:opacity 1.4s ease;opacity:0;background:radial-gradient(ellipse at 50% 50%,rgba(255,255,255,.13) 0%,rgba(255,255,255,.04) 50%,transparent 72%)}
.bc:hover .bc-glow{opacity:1}
.bc-portal{position:absolute;inset:0;z-index:8;pointer-events:none;overflow:hidden}
.bc-ring{position:absolute;top:50%;left:50%;border-radius:50%;border:1px solid rgba(255,255,255,.22);width:100px;height:42px;opacity:0;transform:translate(-50%,-50%) scale(.15)}
.bc:hover .bc-ring:nth-child(1){animation:ondule 5.5s ease-out 0s infinite}
.bc:hover .bc-ring:nth-child(2){animation:ondule 5.5s ease-out 1.85s infinite}
.bc:hover .bc-ring:nth-child(3){animation:ondule 5.5s ease-out 3.7s infinite}
@keyframes ondule{0%{opacity:0;transform:translate(-50%,-50%) scale(.15)}10%{opacity:.16}100%{opacity:0;transform:translate(-50%,-50%) scale(3.8)}}
.bc-cnt{position:absolute;inset:0;z-index:10;display:flex;align-items:center;justify-content:center;padding:22px 14px}
.bc-inner{display:flex;align-items:center;gap:18px;width:72%;min-width:0}
.bc-txt{flex:1;min-width:0;display:flex;flex-direction:column;gap:6px;justify-content:center}
.bc-meta{display:flex;align-items:center;gap:7px;flex-wrap:wrap}
.bc-cat{font-family:var(--fnt-px);font-size:5px;letter-spacing:.07em;border:1px solid currentColor;padding:2px 4px;border-radius:1px;line-height:1.3;opacity:.85}
.bc-date{font-family:var(--fnt-px);font-size:4.5px;opacity:.62;letter-spacing:.04em}
.bc-title{font-family:var(--fnt-title);font-size:clamp(14px,1.6vw,20px);line-height:1.1;letter-spacing:.01em}
.bc-exc{font-family:var(--fnt-prose);font-size:12.5px;line-height:1.52;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;opacity:.84}
.bc-tags{display:flex;gap:4px;flex-wrap:wrap;margin-top:2px}
.bc-tag{font-family:var(--fnt-px);font-size:5px;letter-spacing:.07em;border:1px solid currentColor;padding:2px 4px;border-radius:1px;line-height:1.3;opacity:.72}
.bc-illus{position:absolute;right:calc(7% - 26px);top:50%;transform:translateY(-50%);width:88px;z-index:11;opacity:1}
.bc-illus-fr{aspect-ratio:4/5;width:100%;display:flex;align-items:center;justify-content:center;overflow:hidden;padding:4px}
.bc-illus-fr img{width:100%;height:100%;object-fit:contain;opacity:1}

/* ── Plan page ── */
.plan-view{min-height:100%;display:flex;flex-direction:column}
.plan-topbar{display:flex;align-items:center;gap:10px;padding:10px 26px;background:rgba(240,237,228,.92);backdrop-filter:blur(14px);border-bottom:1px solid var(--ink-faint);flex-shrink:0}
.backbtn{font-family:var(--fnt-px);font-size:6px;color:var(--ink-soft);background:none;border:1px solid var(--ink-faint);padding:5px 9px;cursor:pointer;border-radius:2px;letter-spacing:.07em;transition:color .15s,border-color .15s}
.backbtn:hover{color:var(--ink);border-color:var(--teal)}
.plan-hero{position:relative;height:340px;overflow:hidden;flex-shrink:0}
.plan-hbg{position:absolute;inset:0;z-index:0}
.plan-himg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:center;z-index:0}
.plan-htint{position:absolute;inset:0;z-index:3;pointer-events:none}
.plan-hvign{position:absolute;inset:0;background:radial-gradient(ellipse at 65% 55%,transparent 28%,rgba(240,237,228,.48) 100%);z-index:12;pointer-events:none}
.plan-hfade{position:absolute;bottom:0;left:0;right:0;height:150px;z-index:14;pointer-events:none;background:linear-gradient(to bottom,transparent,var(--bg-0))}
.plan-hnum{position:absolute;top:14px;right:18px;z-index:20;font-family:var(--fnt-px);font-size:5px;letter-spacing:.09em;opacity:.38}
.plan-hcont{position:relative;z-index:15;height:100%;display:flex;align-items:flex-end;padding:28px 44px 38px;gap:28px}
.plan-cat{font-family:var(--fnt-px);font-size:5.5px;letter-spacing:.1em;border:1px solid currentColor;display:inline-block;padding:2px 6px;border-radius:1px;margin-bottom:10px;opacity:.85}
.plan-title{font-family:var(--fnt-title);font-size:clamp(26px,3.8vw,42px);line-height:1.05;margin-bottom:7px}
.plan-sub{font-family:var(--fnt-prose);font-size:clamp(13px,1.7vw,17px);font-style:italic;opacity:.74;margin-bottom:10px}
.plan-meta{font-family:var(--fnt-px);font-size:5px;letter-spacing:.07em;opacity:.58;display:flex;gap:12px;align-items:center}
.plan-illus{width:138px;flex-shrink:0;align-self:center}
.plan-illus-fr{aspect-ratio:4/5;display:flex;align-items:center;justify-content:center;overflow:hidden;padding:6px}
.plan-illus-fr img{width:100%;height:100%;object-fit:contain}
.plan-body{flex:1;max-width:660px;margin:0 auto;padding:50px 24px 80px;width:100%}

/* ── Contenu article (généré depuis markdown) ── */
.plan-body p{font-family:var(--fnt-prose);font-size:17px;line-height:1.74;color:var(--ink-2);margin-bottom:14px;text-wrap:pretty}
.plan-body h2{font-family:var(--fnt-title);font-size:20px;color:var(--ink);margin:32px 0 12px;letter-spacing:.02em}
.plan-body h3{font-family:var(--fnt-title);font-size:16px;color:var(--ink);margin:24px 0 8px;letter-spacing:.01em}
.plan-body blockquote{font-family:var(--fnt-flav);font-size:18px;font-style:italic;color:var(--ink-2);border-left:2px solid var(--article-color,var(--teal));padding:4px 16px;margin-bottom:32px;line-height:1.5}
.plan-body blockquote p{margin-bottom:0;font-family:inherit;font-size:inherit;color:inherit;line-height:inherit}
.plan-body ul,.plan-body ol{font-family:var(--fnt-prose);font-size:17px;color:var(--ink-2);margin:0 0 14px 1.6em;line-height:1.74}
.plan-body li{margin-bottom:4px}
.plan-body code{font-family:ui-monospace,monospace;font-size:13.5px;background:var(--bg-1);padding:1px 5px;border-radius:2px}
.plan-body pre{background:var(--bg-1);border:1px solid var(--ink-faint);border-radius:2px;padding:14px 16px;overflow-x:auto;margin-bottom:16px}
.plan-body pre code{background:none;padding:0;font-size:13px}
.plan-body hr{border:none;border-top:1px solid var(--ink-faint);margin:36px 0 20px}
.plan-body hr+p{font-family:var(--fnt-flav);font-size:14px;font-style:italic;color:var(--ink-soft);line-height:1.5;margin-top:0}
.plan-body a{color:var(--article-color,var(--teal));text-underline-offset:3px}
.plan-nav{display:flex;justify-content:space-between;padding:22px 0 0;margin-top:24px;border-top:1px solid var(--ink-faint)}
.plan-nav-btn{font-family:var(--fnt-px);font-size:5.5px;color:var(--ink-soft);background:none;border:1px solid var(--ink-faint);padding:6px 10px;cursor:pointer;border-radius:2px;letter-spacing:.07em;transition:color .15s,border-color .15s;max-width:45%;text-align:left;line-height:1.5}
.plan-nav-btn.right{text-align:right}
.plan-nav-btn:hover{color:var(--ink);border-color:var(--teal)}

@media(max-width:640px){
  :root{--hh:50px}
  .bc-illus,.plan-illus{display:none}
  .plan-body{padding:26px 14px 60px}
  .blob-list{padding:36px 14px 80px}
  .bc-inner{width:88%}
  .plan-hcont{padding:20px 20px 32px}
}
</style>
</head>
<body>
<div class="app" id="app">
  <header class="hdr">
    <div class="hdr-name" id="hdr-name">Traversées</div>
    <div class="hdr-r">
      <a class="nbtn" href="../index.html"><svg width="8" height="10" viewBox="0 0 14 16" fill="none" stroke="currentColor" style="display:inline-block;vertical-align:middle;margin-right:5px"><rect x="0.75" y="0.75" width="12.5" height="14.5" rx="1.5" stroke-width="1"/><path d="M7,3.5 Q8.5,6.5 11,8 Q8.5,9.5 7,12.5 Q5.5,9.5 3,8 Q5.5,6.5 7,3.5 Z" stroke-width="0.9"/></svg>PORTAIL</a>
    </div>
  </header>
  <div class="scroll" id="scroll"></div>
</div>
<script>
// ═══════════════════════════════════════════════
// DONNÉES (injectées par generate_blog.py)
// ═══════════════════════════════════════════════
const LAYERS  = /*LAYERS*/ [];
const CONTENT = /*CONTENT*/ {};

// ═══════════════════════════════════════════════
// MOTEUR BLOB — perimeter-based
// ═══════════════════════════════════════════════
const VW = 600, VH = 100;
const RX1 = 6, RX2 = 594, RY1 = 8, RY2 = 92;

// complexity → [NH, NV, DY, DX]
const CMAP = [[5,2,8,10],[7,3,12,16],[9,4,17,22],[12,5,22,28],[16,7,27,36]];

// Paramètres fixes (calés sur le rendu final du prototype)
const NH = 5, NV = 2, DY = 8, DX = 10;
const TENSION = 0.05;  // roundness=1 → 0.28 - 1*0.23
const BLOB_DUR = '20s';  // speed=0.5, baseDur=10 → 10/0.5=20s

function mkRng(seed) {
  let s = (seed >>> 0) | 1;
  return () => { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return (s >>> 0) / 0xFFFFFFFF; };
}

function blobPts(rng) {
  const p = [];
  for (let i = 0; i < NH; i++) {
    const t = i / (NH - 1);
    p.push({ x: RX1 + t*(RX2-RX1), y: RY1 + (rng()-0.5)*2*DY });
  }
  for (let i = 1; i <= NV; i++) {
    const t = i / (NV + 1);
    p.push({ x: RX2 + (rng()-0.5)*2*DX, y: RY1 + t*(RY2-RY1) });
  }
  for (let i = 0; i < NH; i++) {
    const t = i / (NH - 1);
    p.push({ x: RX2 - t*(RX2-RX1), y: RY2 + (rng()-0.5)*2*DY });
  }
  for (let i = 1; i <= NV; i++) {
    const t = i / (NV + 1);
    p.push({ x: RX1 + (rng()-0.5)*2*DX, y: RY2 - t*(RY2-RY1) });
  }
  return p;
}

function catmullPath(pts) {
  const n = pts.length;
  const P = i => pts[((i%n)+n)%n];
  let d = `M${P(0).x.toFixed(2)},${P(0).y.toFixed(2)}`;
  for (let i = 0; i < n; i++) {
    const p0=P(i-1), p1=P(i), p2=P(i+1), p3=P(i+2);
    d += ` C${(p1.x+(p2.x-p0.x)*TENSION).toFixed(2)},${(p1.y+(p2.y-p0.y)*TENSION).toFixed(2)} ` +
         `${(p2.x-(p3.x-p1.x)*TENSION).toFixed(2)},${(p2.y-(p3.y-p1.y)*TENSION).toFixed(2)} ` +
         `${p2.x.toFixed(2)},${p2.y.toFixed(2)}`;
  }
  return d + 'Z';
}

function blobKF(seed) {
  return [0, 53, 107, 179].map(ph => {
    const rng = mkRng(seed * 37 + ph * 23);
    return catmullPath(blobPts(rng));
  });
}

// ── Normalise les coords d'un path SVG en fractions 0‑1 (pour objectBoundingBox)
function normalizePath(d) {
  return d.replace(/-?[\\d.]+,-?[\\d.]+/g, m => {
    const [x, y] = m.split(',').map(Number);
    return `${(x/VW).toFixed(5)},${(y/VH).toFixed(5)}`;
  });
}

// ── SVG blob : masque image ou couleur de repli ──────────────────────────────
function hexToRgba(hex, a) {
  const h = hex.replace('#','');
  const r = parseInt(h.slice(0,2),16), g = parseInt(h.slice(2,4),16), b = parseInt(h.slice(4,6),16);
  return `rgba(${r},${g},${b},${a})`;
}

function blobSVG(seed, bgSrc, mainColor, cssClass) {
  const paths = blobKF(seed);
  const vals  = [...paths, paths[0]].join(';');
  const kt    = '0;0.25;0.5;0.75;1';
  const ks    = '0.45 0 0.55 1;0.45 0 0.55 1;0.45 0 0.55 1;0.45 0 0.55 1';
  const aAttr = `attributeName="d" values="${vals}" dur="${BLOB_DUR}" repeatCount="indefinite" calcMode="spline" keyTimes="${kt}" keySplines="${ks}"`;
  const shimmer = `<path fill="none" stroke="rgba(255,255,255,0.14)" stroke-width="1.5"><animate ${aAttr}/></path>`;

  if (bgSrc) {
    const clipId = `bci${seed}`;
    const normVals = [...paths, paths[0]].map(normalizePath).join(';');
    const normAAttr = `attributeName="d" values="${normVals}" dur="${BLOB_DUR}" repeatCount="indefinite" calcMode="spline" keyTimes="${kt}" keySplines="${ks}"`;
    const clipSvg = `<svg style="position:absolute;width:0;height:0;overflow:hidden" xmlns="http://www.w3.org/2000/svg">` +
      `<defs><clipPath id="${clipId}" clipPathUnits="objectBoundingBox"><path><animate ${normAAttr}/></path></clipPath></defs>` +
      `</svg>`;
    const imgDiv = `<div class="bc-img-wrap" style="clip-path:url(#${clipId});background:url('${bgSrc}') center/cover no-repeat"></div>`;
    const shimSvg = `<svg class="${cssClass}" viewBox="0 0 ${VW} ${VH}" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">` +
      shimmer + `</svg>`;
    return clipSvg + imgDiv + shimSvg;
  } else {
    return `<svg class="${cssClass}" viewBox="0 0 ${VW} ${VH}" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">` +
      `<path fill="${mainColor}" opacity="0.90"><animate ${aAttr}/></path>` +
      shimmer + `</svg>`;
  }
}

// ═══════════════════════════════════════════════
// LAYOUT DES CARTES
// ═══════════════════════════════════════════════
// [marginLeft%, baseWidth%, baseHeight, marginBottom]
const BASE_ROWS = [
  [3, 86, 294, 52], [9, 80, 312, 34], [1, 91, 282, 70],
  [7, 83, 302, 46], [4, 88, 288, 60], [11,78, 320, 40], [2, 87, 296, 62],
];
const BH = 0.6, BW = 0.75;  // facteurs hauteur/largeur

// ═══════════════════════════════════════════════
// LIGNE-RIVIÈRE
// ═══════════════════════════════════════════════
const RIVER = { ampPx:27, freqN:Math.max(1, LAYERS.length), noiseS:0, cx:0.5, sw:1.6 };

function buildRiverPath(W, H, yOffset) {
  yOffset = yOffset || 0;
  const rn = n => ((Math.sin(n*127.1+311.7)*43758.5453)%1+1)%1;
  const pts = [];
  for (let y = 0; y <= H; y += 14) {
    const t = y / Math.max(H, 1);
    const x = W * RIVER.cx
      + RIVER.ampPx * Math.sin(t * RIVER.freqN * Math.PI * 2)
      + (rn(Math.round(y/14)*7+11) - 0.5) * RIVER.noiseS;
    pts.push({ x: Math.max(8, Math.min(W-8, x)), y: y + yOffset });
  }
  if (pts.length < 2) return '';
  const n = pts.length;
  let d = `M${pts[0].x.toFixed(1)},${pts[0].y.toFixed(1)}`;
  for (let i = 0; i < n-1; i++) {
    const p0=pts[Math.max(i-1,0)], p1=pts[i], p2=pts[i+1], p3=pts[Math.min(i+2,n-1)];
    const cp1x=p1.x+(p2.x-p0.x)/6, cp1y=p1.y+(p2.y-p0.y)/6;
    const cp2x=p2.x-(p3.x-p1.x)/6, cp2y=p2.y-(p3.y-p1.y)/6;
    d += ` C${cp1x.toFixed(1)},${cp1y.toFixed(1)} ${cp2x.toFixed(1)},${cp2y.toFixed(1)} ${p2.x.toFixed(1)},${p2.y.toFixed(1)}`;
  }
  return d;
}

function updateRiver(container) {
  const svg = container.querySelector('.river-svg');
  if (!svg) return;
  const W = container.offsetWidth, H = container.scrollHeight;
  const yStart = 40, yEnd = H;
  const d = buildRiverPath(W, yEnd - yStart, yStart);
  svg.setAttribute('width', W);
  svg.setAttribute('height', H);
  const col = 'var(--ink-faint)';
  const sw = RIVER.sw;
  // récupérer les coordonnées du premier et dernier point pour les dots
  const firstX = W * RIVER.cx;
  const pts = [];
  for (let y = 0; y <= yEnd - yStart; y += 14) {
    const t = y / Math.max(yEnd - yStart, 1);
    pts.push({ x: W * RIVER.cx + RIVER.ampPx * Math.sin(t * RIVER.freqN * Math.PI * 2), y: y + yStart });
  }
  const p0 = pts[0], pN = pts[pts.length - 1];
  const dot = (x, y) => `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(sw * 1.6).toFixed(1)}" fill="${col}" opacity="0.62"/>`;
  svg.innerHTML =
    `<path d="${d}" fill="none" stroke="${col}" stroke-width="${sw*5}" stroke-linecap="round" stroke-linejoin="round" opacity="0.09"/>` +
    `<path d="${d}" fill="none" stroke="${col}" stroke-width="${sw*0.9}" stroke-linecap="round" stroke-linejoin="round" opacity="0.62"/>` +
    dot(p0.x, p0.y) + dot(pN.x, pN.y);
}

// ═══════════════════════════════════════════════
// RENDU — LISTE
// ═══════════════════════════════════════════════
function charmHtml(src, w, h) {
  if (src) return `<img src="${src}" style="max-width:100%;max-height:100%;object-fit:contain" alt="">`;
  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" fill="none"><rect x="2" y="2" width="${w-4}" height="${h-4}" rx="1" stroke="currentColor" stroke-width="0.7" opacity="0.28"/></svg>`;
}

function renderList() {
  const rows = LAYERS.map((l, i) => {
    const [ml, bw, bh, mb] = BASE_ROWS[i % BASE_ROWS.length];
    const h   = Math.round(bh * BH);
    const w   = Math.min(bw * BW, 98).toFixed(1);
    const tc  = l.dark ? 'rgba(208,232,220,.96)' : 'rgba(6,20,12,.92)';
    const tc2 = l.dark ? 'rgba(138,192,166,.74)' : 'rgba(12,38,24,.66)';
    const titleC = l.titleColor;
    const tagC   = l.tagColor || tc2;
    const tags = l.tags.map(t => `<span class="bc-tag">${t}</span>`).join('');
    return `<div style="width:${w}%;margin-left:${ml}%;margin-bottom:${mb}px;position:relative;z-index:1" data-id="${l.id}">
      <div class="bc" style="height:${h}px">
        ${blobSVG(l.id*53+7, l.background, titleC, 'bc-svg')}
        <div class="bc-glow"></div>
        <div class="bc-portal"><div class="bc-ring"></div><div class="bc-ring"></div><div class="bc-ring"></div></div>
        <div class="bc-cnt">
          <div class="bc-inner" style="color:${tc}">
            <div class="bc-txt">
              <div class="bc-meta" style="color:${tagC}">
                <span class="bc-cat" style="color:${tagC};border-color:${tagC}">${l.cat.toUpperCase()}</span>
                <span class="bc-date">${l.date}</span>
              </div>
              <div class="bc-title" style="color:${titleC}">${l.title}</div>
              <div class="bc-exc" style="color:${tagC}">${l.excerpt}</div>
              <div class="bc-tags" style="color:${tagC}">${tags}</div>
            </div>
          </div>
        </div>
        <div class="bc-illus">
          <div class="bc-illus-fr" style="color:${tagC}">${charmHtml(l.charm, 38, 47)}</div>
        </div>
      </div>
    </div>`;
  }).join('');

  return `<div class="blob-list" id="blob-list">
    <svg class="river-svg" style="position:absolute;top:0;left:0;pointer-events:none;z-index:0;overflow:visible" aria-hidden="true"></svg>
    <div style="position:absolute;top:10px;left:${RIVER.cx*100}%;transform:translateX(-50%);font-family:var(--fnt-px);font-size:4.5px;color:var(--ink-faint);opacity:.5;letter-spacing:.07em;line-height:2;text-align:center;white-space:nowrap;pointer-events:none;z-index:2">
      Arpentez les dimensions à travers<br>l'espace et le temps
    </div>
    ${rows}
  </div>`;
}

// ═══════════════════════════════════════════════
// RENDU — ARTICLE
// ═══════════════════════════════════════════════
function renderPlan(layer) {
  const tc  = layer.dark ? 'rgba(208,232,220,.96)' : 'rgba(6,20,12,.92)';
  const tc2 = layer.dark ? 'rgba(138,192,166,.74)' : 'rgba(12,38,24,.66)';
  const titleC = layer.titleColor;
  const tagC   = layer.tagColor || tc2;
  const idx  = LAYERS.findIndex(l => l.id === layer.id);
  const prev = LAYERS[idx - 1], next = LAYERS[idx + 1];

  // Hero background
  let heroBg;
  if (layer.background) {
    heroBg = `<img class="plan-himg" src="${layer.background}" alt="">` +
             `<div class="plan-htint" style="background:${hexToRgba(titleC, 0.22)}"></div>`;
  } else {
    heroBg = `<div class="plan-hbg" style="background:${titleC}"></div>`;
  }

  // Article body
  const body = CONTENT[String(layer.id)] ||
    `<blockquote>« Chaque plan attend son explorateur. »</blockquote>
     <p>Le texte de cet article occupera cet espace.</p>`;

  const prevBtn = prev ? `<button class="plan-nav-btn" data-nav="${prev.id}">← ${prev.title.slice(0,40)}</button>` : '<span></span>';
  const nextBtn = next ? `<button class="plan-nav-btn right" data-nav="${next.id}">${next.title.slice(0,40)} →</button>` : '<span></span>';

  const heroTags = layer.tags.map(t => `<span style="font-family:var(--fnt-px);font-size:5px;letter-spacing:.04em;color:${tagC};border:1px solid ${tagC};padding:2px 5px;border-radius:1px;opacity:.72">${t}</span>`).join('');
  return `<div class="plan-view" style="--article-color:${titleC}">
    <div class="plan-topbar">
      <button class="backbtn" id="back-btn">← RETOUR</button>
    </div>
    <div class="plan-hero">
      ${heroBg}
      <div class="plan-hvign"></div>
      <div class="plan-hfade"></div>
      <div class="plan-hcont" style="color:${tc}">
        <div style="flex:1">
          <div class="plan-cat" style="color:${tagC};border-color:${tagC}">${layer.cat.toUpperCase()}</div>
          <div class="plan-title" style="color:${titleC}">${layer.title}</div>
          <div class="plan-sub" style="color:${tagC}">${layer.subtitle}</div>
          <div class="plan-meta" style="color:${tagC}">
            <span>${layer.date}</span>
          </div>
          <div style="display:flex;gap:5px;flex-wrap:wrap;margin-top:8px">${heroTags}</div>
        </div>
        <div class="plan-illus">
          <div class="plan-illus-fr" style="color:${tagC}">${charmHtml(layer.charm, 74, 92)}</div>
        </div>
      </div>
    </div>
    <div class="plan-body">
      ${body}
      <div class="plan-nav">${prevBtn}${nextBtn}</div>
    </div>
  </div>`;
}

// ═══════════════════════════════════════════════
// NAVIGATION
// ═══════════════════════════════════════════════
const scroll = document.getElementById('scroll');
let resizeTimer;

function showList() {
  scroll.innerHTML = renderList();
  scroll.scrollTop = 0;
  const list = document.getElementById('blob-list');
  setTimeout(() => updateRiver(list), 80);
  window.addEventListener('resize', onResize);
  scroll.querySelectorAll('[data-id]').forEach(el =>
    el.addEventListener('click', () => {
      const l = LAYERS.find(x => x.id === +el.dataset.id);
      if (l) showPlan(l);
    })
  );
}

function showPlan(layer) {
  window.removeEventListener('resize', onResize);
  scroll.innerHTML = renderPlan(layer);
  scroll.scrollTop = 0;
  document.getElementById('back-btn').addEventListener('click', showList);
  scroll.querySelectorAll('[data-nav]').forEach(el =>
    el.addEventListener('click', () => {
      const l = LAYERS.find(x => x.id === +el.dataset.nav);
      if (l) showPlan(l);
    })
  );
}

function onResize() {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => {
    const list = document.getElementById('blob-list');
    if (list) updateRiver(list);
  }, 120);
}

document.getElementById('hdr-name').addEventListener('click', showList);

showList();
</script>
</body>
</html>
"""


if __name__ == '__main__':
    main()
