#!/usr/bin/env python3
"""TCG Site Generator — cartes/*.md → dist/index.html

Usage:
  python generate.py
  python generate.py cartes/ dist/ --title "Mon Site"
"""

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path
from random import Random

try:
    import yaml
except ImportError:
    sys.exit("PyYAML requis : pip install pyyaml")

try:
    import markdown as _md
    def render_markdown(text: str) -> str:
        return _md.markdown(text, extensions=["fenced_code", "tables"])
except ImportError:
    print("Avertissement : 'markdown' absent, rendu minimal.\n  pip install markdown")
    def render_markdown(text: str) -> str:
        out = []
        for para in re.split(r'\n{2,}', text.strip()):
            if para.strip():
                out.append(f"<p>{html.escape(para).replace(chr(10), '<br>')}</p>")
        return "".join(out)

DEFAULT_PIP = "#7a8470"
RNG_SEED = 42
_esc = html.escape


_BODY_IMG_RE = re.compile(r'(!\[[^\]]*\]\()([^)\s]+)((?:\s+"[^"]*")?\))')


def copy_body_images(body: str, cartes_dir: Path, images_dst: Path) -> str:
    """Copie les images Markdown locales du corps vers dist/images et réécrit leurs chemins."""
    def repl(m):
        ref = m.group(2)
        if re.match(r'^(https?:|data:|/)', ref):
            return m.group(0)
        for base in [cartes_dir, cartes_dir / "images"]:
            src = base / ref
            if src.exists():
                shutil.copy2(src, images_dst / src.name)
                return f"{m.group(1)}images/{src.name}{m.group(3)}"
        print(f"  Avertissement : image du corps introuvable -> {ref}")
        return m.group(0)
    return _BODY_IMG_RE.sub(repl, body)


def parse_card(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)", text, re.DOTALL)
    if m:
        meta = yaml.safe_load(m.group(1)) or {}
        body = m.group(2).strip()
    else:
        meta, body = {}, text.strip()

    tags = meta.get("tag", [])
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",")]
    elif not isinstance(tags, list):
        tags = []

    pip = str(meta.get("pipcolor", DEFAULT_PIP))
    if not pip.startswith("#"):
        pip = "#" + pip

    card_type = meta.get("type", "link")
    # zone defaults: link → board, text → hand, perso → deck
    default_zone = "board" if card_type == "link" else ("hand" if card_type == "text" else "deck")
    zone = meta.get("zone", default_zone)

    return {
        "name":    meta.get("titre", path.stem),
        "subtype": meta.get("sous-titre", ""),
        "tags":    tags,
        "flavor":  meta.get("flavor-text", ""),
        "image":   meta.get("image", ""),
        "pip":     pip,
        "type":    card_type,
        "zone":    zone,
        "href":    meta.get("link", ""),
        "body":    body,
    }


def board_positions(n: int) -> list:
    """Generate per-card rotation and small vertical offset for organic flex layout."""
    if n == 0:
        return []
    rng = Random(RNG_SEED)
    return [
        {
            "rot": round(rng.uniform(-6, 6), 1),
            "my":  round(rng.uniform(-14, 14)),   # px vertical offset within flex row
        }
        for _ in range(n)
    ]


def hand_rotations(n: int) -> list:
    if n == 1:
        return [0.0]
    spread = 20.0
    return [round(-spread / 2 + i * spread / (n - 1), 1) for i in range(n)]


def card_inner_html(card: dict) -> str:
    if card["image"]:
        art = f'<img class="art-img" src="images/{_esc(card["image"])}" alt="{_esc(card["name"])}" loading="lazy">'
    else:
        art = f'<span class="art-label">{_esc(card["subtype"] or card["name"])}</span>'
    tags = "".join(f"<span>{_esc(t)}</span>" for t in card["tags"])
    return (
        f'<div class="w-card-nm"><span>{_esc(card["name"])}</span><span class="gem"></span></div>'
        f'<div class="w-card-type">{_esc(card["subtype"])}</div>'
        f'<div class="w-card-art">{art}</div>'
        f'<div class="w-card-tags">{tags}</div>'
        f'<div class="w-card-flavor">{_esc(card["flavor"])}</div>'
    )


def render_board(cards: list, modal_offset: int = 0) -> str:
    positions = board_positions(len(cards))
    parts = []
    modal_i = modal_offset
    for i, c in enumerate(cards):
        p = positions[i]
        shimmer = " shimmer"
        style = f'--rot:{p["rot"]}deg;--my:{int(p["my"])}px;--pip:{c["pip"]}'
        if c["href"]:
            parts.append(f'<a class="w-card{shimmer}" href="{_esc(c["href"])}" target="_blank" rel="noopener" style="{style}">{card_inner_html(c)}</a>')
        else:
            parts.append(f'<div class="w-card{shimmer}" style="{style}" data-modal="{modal_i}">{card_inner_html(c)}</div>')
            modal_i += 1
    return "\n".join(parts)


def render_hand(cards: list, modal_offset: int = 0) -> str:
    rots = hand_rotations(len(cards))
    parts = []
    for i, c in enumerate(cards):
        shimmer = " shimmer"
        style = f'--pip:{c["pip"]};--rot:{rots[i]}deg'
        parts.append(f'<div class="w-card{shimmer}" style="{style}" data-modal="{modal_offset + i}">{card_inner_html(c)}</div>')
    return "\n".join(parts)


def render_deck(perso, modal_index=None) -> str:
    personal = ""
    if perso:
        shimmer = " shimmer" if perso["pip"].lower() != DEFAULT_PIP.lower() else ""
        style = f'--pip:{perso["pip"]}'
        # La carte perso ouvre une modale seulement si son .md contient un texte sous le frontmatter
        modal = f' data-modal="{modal_index}"' if modal_index is not None else ""
        personal = f'<div class="w-card{shimmer} personal-card" style="{style}"{modal}>{card_inner_html(perso)}</div>'
    return (
        '<div class="deck-layer back"></div>\n'
        '<div class="deck-layer back"></div>\n'
        '<div class="deck-layer back"></div>\n'
        f'{personal}\n'
        '<div class="deck-layer front front-1"></div>\n'
        '<div class="deck-layer front front-2"></div>'
    )



CSS = """  @font-face {
    font-family:"Pirata One";font-style:normal;font-weight:400;font-display:swap;
    src:url("fonts/pirata-one-400.woff2") format("woff2");
  }
  @font-face {
    font-family:"Jacquard 12";font-style:normal;font-weight:400;font-display:swap;
    src:url("fonts/jacquard12-400.woff2") format("woff2");
  }
  @font-face {
    font-family:"VT323";font-style:normal;font-weight:400;font-display:swap;
    src:url("fonts/vt323-400.woff2") format("woff2");
  }
  @font-face {
    font-family:"Press Start 2P";font-style:normal;font-weight:400;font-display:swap;
    src:url("fonts/pressstart2p-400.woff2") format("woff2");
  }
  @font-face {
    font-family:"Crimson Pro";font-style:normal;font-weight:400;font-display:swap;
    src:url("fonts/crimsonpro-400.woff2") format("woff2");
  }
  @font-face {
    font-family:"Crimson Pro";font-style:italic;font-weight:400;font-display:swap;
    src:url("fonts/crimsonpro-400-italic.woff2") format("woff2");
  }
  :root {
    --bg-0:#07110f;--bg-1:#112326;--bg-2:#1a3236;
    --ink:#e2e5d0;--ink-2:#b9c0a4;--ink-soft:#7a8470;--ink-faint:#46564d;
    --fnt-title:"Pirata One","Jacquard 12",serif;
    --fnt-flavor:"VT323",ui-monospace,monospace;
    --fnt-pixel:"Press Start 2P",ui-monospace,monospace;
    --fnt-body:"VT323",ui-monospace,monospace;
    --card-h:clamp(150px,26vh,270px);
    --card-w:calc(var(--card-h)*190/270);
    --fnt-prose:"Crimson Pro",Georgia,serif;
  }
  body.light {
    --bg-0:#f0ede4;--bg-1:#e8e4d8;--bg-2:#ddd8c8;
    --ink:#1c2418;--ink-2:#3a3d2e;--ink-soft:#6b7060;--ink-faint:#b8b5a4;
  }
  body.light {
    background:
      radial-gradient(ellipse at 20% 15%,oklch(0.80 0.06 280/0.35),transparent 55%),
      radial-gradient(ellipse at 85% 25%,oklch(0.82 0.05 200/0.30),transparent 55%),
      radial-gradient(ellipse at 50% 100%,oklch(0.82 0.05 150/0.30),transparent 60%),
      linear-gradient(180deg,#dde8e2 0%,#e4e0d4 55%,#dcd7c8 100%);
  }
  body.light .w-card {
    box-shadow:0 6px 18px rgba(0,0,0,.14),0 2px 0 rgba(0,0,0,.08),
      inset 0 0 0 3px var(--bg-1),inset 0 0 0 4px var(--ink-faint),inset 0 0 30px rgba(0,0,0,.04);
  }
  body.light .w-card-art {
    background:radial-gradient(ellipse at center,oklch(0.82 0.04 260),oklch(0.72 0.03 200) 75%);
  }
  body.light .hand-wrap{border-top-color:var(--ink-faint);}
  body.light .hand-wrap::before {
    background:linear-gradient(90deg,transparent 0,var(--ink-faint) 20%,var(--ink-soft) 50%,var(--ink-faint) 80%,transparent 100%);
  }
  .mode-toggle {
    position:fixed;top:20px;right:20px;z-index:100;background:var(--bg-2);
    border:1.5px solid var(--ink-faint);border-radius:999px;padding:8px 16px 8px 12px;
    display:flex;align-items:center;gap:10px;cursor:pointer;color:var(--ink);
    font-family:var(--fnt-pixel);font-size:8px;letter-spacing:.08em;
    box-shadow:0 4px 12px rgba(0,0,0,.3);
    transition:background .25s,border-color .25s,box-shadow .25s;user-select:none;
  }
  .mode-toggle:hover{box-shadow:0 6px 18px rgba(0,0,0,.35);}
  .mode-toggle .orb {
    width:28px;height:16px;border-radius:999px;background:var(--ink-faint);
    position:relative;transition:background .25s;flex-shrink:0;
  }
  .mode-toggle .orb::after {
    content:"";position:absolute;top:2px;left:2px;width:12px;height:12px;
    border-radius:50%;background:var(--ink);transition:transform .25s,background .25s;
  }
  body.light .mode-toggle .orb{background:oklch(0.60 0.12 180);}
  body.light .mode-toggle .orb::after{transform:translateX(12px);background:#fff;}
  html,body {
    margin:0;padding:0;background:var(--bg-0);color:var(--ink);height:100dvh;overflow:hidden;
    transition:background .35s,color .25s;font-family:var(--fnt-body);
  }
  body {
    display:flex;flex-direction:column;
    padding:clamp(16px,2.5vh,40px) clamp(14px,2vw,28px);
    gap:clamp(10px,1.5vh,24px);box-sizing:border-box;
    background:
      radial-gradient(ellipse at 20% 15%,oklch(0.36 0.08 190/0.30),transparent 55%),
      radial-gradient(ellipse at 85% 25%,oklch(0.40 0.09 200/0.30),transparent 55%),
      radial-gradient(ellipse at 50% 100%,oklch(0.38 0.09 150/0.30),transparent 60%),
      repeating-radial-gradient(circle at 50% 50%,rgba(255,255,255,.010) 0 2px,transparent 2px 4px),
      linear-gradient(180deg,#0b1616 0%,#080f14 55%,#060a10 100%);
  }
  .w-card {
    position:relative;background:linear-gradient(180deg,var(--bg-2),var(--bg-1));
    border:1.5px solid var(--ink-faint);border-radius:4px;
    box-shadow:0 10px 24px rgba(0,0,0,.55),0 2px 0 rgba(0,0,0,.5),
      inset 0 0 0 3px var(--bg-1),inset 0 0 0 4px var(--ink-faint),inset 0 0 40px rgba(0,0,0,.55);
    padding:clamp(6px,1vh,10px);display:flex;flex-direction:column;
    color:var(--ink);width:var(--card-w);height:var(--card-h);flex-shrink:0;
    text-decoration:none;font-family:var(--fnt-body);
    transition:transform .2s ease-out,box-shadow .2s;cursor:pointer;
  }
  .w-card-nm {
    font-family:var(--fnt-title);font-size:clamp(13px,2.2vh,22px);font-weight:400;
    line-height:1;letter-spacing:.01em;color:var(--ink);
    display:flex;justify-content:space-between;align-items:flex-start;gap:6px;
    min-height:1em;margin-bottom:clamp(3px,.6vh,6px);
    text-shadow:0 1px 3px rgba(0,0,0,.25),0 0 10px rgba(255,220,140,.1);
  }
  .gem {
    width:clamp(7px,1vh,11px);height:clamp(7px,1vh,11px);
    border:1.2px solid var(--pip);transform:rotate(45deg);
    margin-top:clamp(3px,.5vh,5px);flex-shrink:0;
    background:var(--pip);box-shadow:inset 0 0 3px rgba(0,0,0,.8);
  }
  .w-card-type {
    font-family:var(--fnt-pixel);font-size:clamp(5.5px,.7vh,7px);
    letter-spacing:.04em;color:var(--ink-soft);
    border-bottom:1px solid var(--ink-faint);
    padding:2px 0 clamp(3px,.6vh,6px);margin-bottom:clamp(3px,.6vh,6px);
    text-transform:uppercase;line-height:1.3;
  }
  .w-card-art {
    flex:1 1 auto;
    background:radial-gradient(ellipse at center,oklch(0.25 0.07 260) 0%,#08100f 75%);
    border:1.2px solid var(--ink-faint);border-radius:2px;
    position:relative;overflow:hidden;display:flex;align-items:center;justify-content:center;
  }
  .w-card-art::before {
    content:"";position:absolute;inset:0;
    background-image:
      linear-gradient(135deg,oklch(0.78 0.12 150/0.08) 0 2px,transparent 2px 6px),
      repeating-linear-gradient(0deg,rgba(255,255,255,.025) 0 1px,transparent 1px 3px),
      repeating-linear-gradient(90deg,rgba(0,0,0,.2) 0 1px,transparent 1px 3px);
  }
  .w-card-art::after {
    content:"";position:absolute;top:6px;left:6px;right:6px;bottom:6px;
    border:1px dashed var(--ink-faint);opacity:.5;
  }
  .art-label {
    position:relative;z-index:1;font-family:var(--fnt-pixel);font-size:clamp(5.5px,.7vh,7px);
    color:var(--ink-2);background:rgba(0,0,0,.65);padding:3px 6px;
    border:1px solid var(--ink-faint);letter-spacing:.06em;text-transform:uppercase;
  }
  .art-img {
    position:absolute;inset:0;width:100%;height:100%;object-fit:cover;border-radius:2px;z-index:1;
  }
  .w-card-tags {
    display:flex;gap:3px;flex-wrap:wrap;
    margin-top:clamp(3px,.6vh,6px);min-height:clamp(8px,1.4vh,14px);
  }
  .w-card-tags span {
    font-family:var(--fnt-pixel);font-size:clamp(4px,.65vh,6.5px);
    padding:3px 5px;border:1px solid var(--ink-faint);border-radius:2px;
    background:rgba(0,0,0,.4);color:var(--ink-2);letter-spacing:.04em;text-transform:uppercase;
  }
  .w-card-flavor {
    font-family:var(--fnt-flavor);font-size:clamp(10px,1.4vh,14px);
    line-height:1.1;color:var(--ink-soft);
    margin-top:clamp(3px,.6vh,6px);padding-top:4px;
    border-top:1px solid var(--ink-faint);font-style:italic;
  }
  .board-wrap {
    position:relative;flex:1 1 auto;min-height:0;display:flex;
    flex-direction:row;align-items:center;padding:10px 32px 10px 10px;gap:32px;
  }
  .board {
    flex:1 1 auto;min-width:0;align-self:stretch;
    display:flex;flex-wrap:wrap;align-items:center;align-content:center;
    justify-content:center;gap:clamp(14px,2.5vw,40px);
    padding:clamp(12px,2vh,28px);
  }
  .board .w-card {
    flex-shrink:0;
    transform:rotate(var(--rot,0deg));
    margin-top:var(--my,0px);
    transition:transform .2s ease-out,box-shadow .2s;
  }
  .board .w-card:hover,.hand .w-card:hover {
    box-shadow:0 0 0 2px oklch(0.55 0.14 155/0.80) !important;
  }
  .board .w-card:hover {
    transform:rotate(0) scale(1.08) translateY(-8px);z-index:50;
  }
  .deck-pile {
    position:relative;flex-shrink:0;align-self:center;
    transform:rotate(-2deg);width:var(--card-w);height:var(--card-h);
    margin-left:calc(var(--card-w) * 0.7);
    --p-left:0.3;--p-top:-0.07;--p-rot:-15;
  }
  /* Dos des cartes : cercles concentriques fins + rond central plein.
     Sombre : fond de carte, traits crème. Clair : couleurs inversées. */
  .deck-layer {
    position:absolute;inset:0;width:var(--card-w);height:var(--card-h);border-radius:4px;
    --back-line:#E5E1D4;
    --ring-gap:calc(var(--card-w)*0.062);
    --dot-r:calc(var(--card-w)*0.045);
    background:linear-gradient(180deg,var(--bg-2),var(--bg-1));
    border:1.5px solid var(--ink-faint);
    box-shadow:0 4px 10px rgba(0,0,0,.5),
      inset 0 0 0 3px var(--bg-1),inset 0 0 0 4px var(--ink-faint);
  }
  body.light .deck-layer {
    --back-line:#13293D;
    background:#E5E1D4;
    box-shadow:0 2px 6px rgba(0,0,0,.18),
      inset 0 0 0 3px #E5E1D4,inset 0 0 0 4px var(--ink-faint);
  }
  /* Cercles fins, troués autour du rond central, de plus en plus transparents vers les bords */
  .deck-layer::before {
    content:"";position:absolute;inset:12px;border-radius:2px;
    --ring-fade:radial-gradient(circle at 50% 50%,
      transparent 0 calc(var(--card-w)*0.10),
      #000 calc(var(--card-w)*0.10),rgba(0,0,0,.12) calc(var(--card-w)*0.76));
    background:repeating-radial-gradient(circle at 50% 50%,
      transparent 0 calc(var(--ring-gap) - 1px),
      var(--back-line) calc(var(--ring-gap) - 1px) var(--ring-gap));
    -webkit-mask:var(--ring-fade);mask:var(--ring-fade);
  }
  /* Cadre intérieur + rond central plein */
  .deck-layer::after {
    content:"";position:absolute;inset:12px;border-radius:2px;
    border:1px solid var(--back-line);
    background:radial-gradient(circle at 50% 50%,
      var(--back-line) 0 var(--dot-r),transparent calc(var(--dot-r) + 0.6px));
  }
  .deck-pile .deck-layer.back:nth-of-type(1){transform:translate(0,0) rotate(.5deg);}
  .deck-pile .deck-layer.back:nth-of-type(2){transform:translate(3px,3px) rotate(-1.2deg);}
  .deck-pile .deck-layer.back:nth-of-type(3){transform:translate(6px,6px) rotate(1.4deg);}
  .deck-pile .deck-layer.front-1{transform:translate(9px,9px) rotate(-.8deg);z-index:20;}
  .deck-pile .deck-layer.front-2{transform:translate(12px,12px) rotate(.6deg);z-index:21;}
  .deck-pile .personal-card {
    position:absolute;top:calc(var(--card-h)*var(--p-top));left:calc(var(--card-w)*var(--p-left)*-1);
    transform:rotate(calc(var(--p-rot)*1deg));z-index:15;
    transition:transform .25s ease-out,box-shadow .2s;
  }
  .deck-pile .personal-card:hover {
    transform:rotate(calc(var(--p-rot)*1deg + 10deg)) scale(1.06) translateY(-6px);
    box-shadow:0 0 0 2px oklch(0.55 0.14 155/0.80) !important;z-index:60;
  }
  .deck-label {
    position:absolute;bottom:-28px;right:0;font-family:var(--fnt-pixel);font-size:8px;
    color:var(--ink-soft);letter-spacing:.12em;text-transform:uppercase;text-align:right;line-height:1.4;
  }
  .deck-label b{color:var(--ink-2);font-weight:400;}
  .hand-wrap {
    position:relative;z-index:20;padding-top:clamp(10px,1.5vh,24px);
    border-top:1.5px solid var(--ink-faint);flex-shrink:0;
    height:calc(var(--card-h)*0.68 + clamp(10px,1.5vh,24px));
    clip-path:inset(-600px -600px 0 -600px);
  }
  .hand-wrap::before {
    content:"";position:absolute;top:-1.5px;left:0;right:0;height:1.5px;
    background:linear-gradient(90deg,transparent 0,var(--ink-faint) 20%,var(--ink-soft) 50%,var(--ink-faint) 80%,transparent 100%);
  }
  .hand {
    display:flex;justify-content:center;align-items:flex-start;perspective:1000px;height:100%;
  }
  /* Labels de zones, de part et d'autre de la ligne qui sépare le plateau de la main */
  .zone-label {
    position:absolute;left:4px;margin:0;display:flex;align-items:center;gap:10px;
    font-family:var(--fnt-pixel);font-size:9px;letter-spacing:.14em;line-height:1;
    text-transform:uppercase;color:var(--ink-soft);white-space:nowrap;pointer-events:none;
  }
  .zone-label::before {
    content:"";width:8px;height:6px;flex-shrink:0;background:currentColor;
    clip-path:polygon(50% 0,100% 100%,0 100%);
  }
  .zone-label--board{bottom:6px;}
  .zone-label--hand{top:14px;}
  .zone-label--hand::before{clip-path:polygon(0 0,100% 0,50% 100%);}
  .hand .w-card {
    margin:0 calc(var(--card-w)*-26/190);
    transform:rotate(var(--rot,0deg));
  }
  .hand .w-card:hover {
    transform:rotate(0) scale(1.08) translateY(-8px);
    z-index:50;
  }
  .modal-overlay {
    position:fixed;inset:0;background:rgba(7,17,15,.15);backdrop-filter:blur(24px);
    z-index:200;display:flex;align-items:center;justify-content:center;
    opacity:0;pointer-events:none;transition:opacity .2s;
  }
  .modal-overlay.open{opacity:1;pointer-events:auto;}
  .modal-box {
    background:var(--bg-1);border:1.5px solid var(--ink-faint);border-radius:4px;
    max-width:min(700px,90vw);max-height:80vh;overflow-y:auto;padding:28px 32px;
    box-shadow:0 20px 48px rgba(0,0,0,.7),inset 0 0 0 3px var(--bg-0),inset 0 0 0 4px var(--ink-faint);
    position:relative;
  }
  .modal-close {
    position:absolute;top:12px;right:12px;background:none;border:1px solid var(--ink-faint);
    color:var(--ink-soft);font-family:var(--fnt-pixel);font-size:7px;
    padding:6px 10px;cursor:pointer;letter-spacing:.1em;transition:border-color .2s,color .2s;
  }
  .modal-close:hover{border-color:var(--ink-soft);color:var(--ink);}
  .modal-title{font-family:var(--fnt-title);font-size:clamp(20px,3vh,32px);color:var(--ink);margin:0 0 8px;}
  .modal-flavor {
    font-family:var(--fnt-flavor);font-size:clamp(12px,1.6vh,16px);color:var(--ink-soft);
    font-style:italic;border-bottom:1px solid var(--ink-faint);padding-bottom:12px;margin-bottom:16px;
  }
  .modal-content {
    font-family:var(--fnt-prose);font-size:clamp(15px,1.9vh,19px);color:var(--ink-2);line-height:1.7;
  }
  .modal-content h1,.modal-content h2,.modal-content h3 {
    font-family:var(--fnt-title);color:var(--ink);font-weight:400;
  }
  .modal-content code {
    font-family:var(--fnt-pixel);font-size:.8em;background:var(--bg-2);
    border:1px solid var(--ink-faint);border-radius:2px;padding:2px 6px;
  }
  .modal-content pre {
    font-family:var(--fnt-pixel);font-size:.8em;background:var(--bg-2);
    border:1px solid var(--ink-faint);border-radius:2px;padding:12px 16px;overflow-x:auto;
  }
  .modal-content pre code{background:none;border:none;padding:0;}
  .modal-content a{color:oklch(0.78 0.12 95);}
  .modal-content ul,.modal-content ol{padding-left:20px;}
  .modal-content hr{border:none;border-top:1px solid var(--ink-faint);}
  .modal-content blockquote {
    font-family:var(--fnt-flavor);font-size:1.15em;font-style:italic;color:var(--ink-soft);
    line-height:1.3;margin:16px 0;padding:4px 16px;
    border-left:4px solid oklch(0.78 0.12 95);background:var(--bg-2);
  }
  .modal-content blockquote p{margin:6px 0;}
  .modal-content img{display:block;max-width:100%;height:auto;margin:12px auto;}
  @keyframes shimmer-flash {
    0%  {opacity:0;background-position:-200% 0;}
    15% {opacity:1;}
    85% {opacity:1;}
    100%{opacity:0;background-position:200% 0;}
  }
  .w-card.shimmer::before {
    content:"";position:absolute;inset:0;border-radius:inherit;
    background:linear-gradient(115deg,
      transparent 28%,
      oklch(0.88 0.14 155/0.50) 44%,
      oklch(0.92 0.10 175/0.30) 50%,
      oklch(0.88 0.14 155/0) 62%,
      transparent 72%);
    background-size:300% 100%;pointer-events:none;mix-blend-mode:screen;opacity:0;
  }
  .w-card.flash::before {
    animation:shimmer-flash 3s ease-in-out forwards;
  }
  @media(max-width:900px) {
    :root{--card-w:clamp(120px,calc((100vw - 64px)/2),190px);--card-h:calc(var(--card-w)*270/190);}
    html,body{height:auto;overflow-y:auto;}
    body{padding:20px 16px;gap:16px;}
    .board-wrap{flex-direction:column;align-items:center;padding:0;gap:20px;}
    .board{gap:12px;padding:8px;}
    .board .w-card{margin-top:0 !important;}
    .board .w-card:hover{transform:scale(1.05) translateY(-5px) !important;}
    .deck-pile{align-self:center;margin-left:calc(var(--card-w)*0.4);}
    .hand-wrap{height:auto;clip-path:none;overflow:visible;padding-top:16px;}
    .hand{flex-wrap:wrap;align-items:flex-start;gap:12px;height:auto;min-height:unset;}
    .hand .w-card{transform:none !important;margin:0 !important;}
    .hand .w-card:hover{transform:scale(1.05) translateY(-5px) !important;margin:0 !important;}
    .zone-label{position:static;align-self:flex-start;white-space:normal;}
    .zone-label--board{margin-top:24px;}
    .zone-label--hand{margin-bottom:14px;}
  }
  @media(max-width:500px) {
    :root{--card-w:clamp(150px,calc(100vw - 32px),260px);--card-h:calc(var(--card-w)*270/190);}
    .hand{justify-content:center;}
  }"""


def build_html(link_cards: list, text_cards: list, perso, title: str) -> str:
    board_text_cards = [c for c in link_cards if not c["href"]]
    all_modal_cards = board_text_cards + text_cards
    perso_modal = None
    if perso and perso["body"]:
        perso_modal = len(all_modal_cards)
        all_modal_cards.append(perso)
    modal_data = json.dumps([
        {
            "name": c["name"],
            "flavor": c["flavor"],
            "bodyHtml": render_markdown(c["body"]) if c["body"] else "",
        }
        for c in all_modal_cards
    ], ensure_ascii=False)
    board_modal_offset = 0

    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_esc(title)} — TCG</title>
<style>
{CSS}
</style>
</head>
<body>

<button class="mode-toggle" id="modeToggle" aria-label="Basculer mode clair/sombre">
  <span class="orb"></span>
  <span id="modeLabel">LIGHT</span>
</button>

<div class="board-wrap">
  <section class="board">
{render_board(link_cards, board_modal_offset)}
  </section>
  <aside class="deck-pile">
{render_deck(perso, perso_modal)}
  </aside>
  <p class="zone-label zone-label--board">In play · live projects</p>
</div>

<section class="hand-wrap">
  <p class="zone-label zone-label--hand">In hand · work in progress</p>
  <div class="hand">
{render_hand(text_cards, len(board_text_cards))}
  </div>
</section>

<div class="modal-overlay" id="modalOverlay">
  <div class="modal-box">
    <button class="modal-close" id="modalClose">FERMER ✕</button>
    <h2 class="modal-title" id="modalTitle"></h2>
    <p class="modal-flavor" id="modalFlavor"></p>
    <div class="modal-content" id="modalContent"></div>
  </div>
</div>

<script>
const toggle = document.getElementById('modeToggle');
const label  = document.getElementById('modeLabel');
let light = localStorage.getItem('tcg-mode') === 'light';
function applyMode() {{
  document.body.classList.toggle('light', light);
  label.textContent = light ? 'DARK' : 'LIGHT';
  localStorage.setItem('tcg-mode', light ? 'light' : 'dark');
}}
applyMode();
toggle.addEventListener('click', () => {{ light = !light; applyMode(); }});

const MODAL_DATA = {modal_data};
const overlay      = document.getElementById('modalOverlay');
const modalTitle   = document.getElementById('modalTitle');
const modalFlavor  = document.getElementById('modalFlavor');
const modalContent = document.getElementById('modalContent');

function openModal(idx) {{
  const d = MODAL_DATA[idx];
  if (!d) return;
  modalTitle.textContent = d.name;
  modalFlavor.textContent = d.flavor;
  modalFlavor.style.display = d.flavor ? '' : 'none';
  modalContent.innerHTML = d.bodyHtml;
  overlay.classList.add('open');
}}
document.querySelectorAll('[data-modal]').forEach(el => {{
  el.addEventListener('click', () => openModal(+el.dataset.modal));
}});
overlay.addEventListener('click', e => {{ if (e.target === overlay) overlay.classList.remove('open'); }});
document.getElementById('modalClose').addEventListener('click', () => overlay.classList.remove('open'));
document.addEventListener('keydown', e => {{ if (e.key === 'Escape') overlay.classList.remove('open'); }});

(function() {{
  const pool = () => [...document.querySelectorAll('.w-card.shimmer')];
  function flash() {{
    const cards = pool();
    if (!cards.length) return;
    const card = cards[Math.floor(Math.random() * cards.length)];
    card.classList.remove('flash');
    void card.offsetWidth;
    card.classList.add('flash');
    card.addEventListener('animationend', () => card.classList.remove('flash'), {{ once: true }});
  }}
  function schedule() {{
    setTimeout(() => {{ flash(); schedule(); }}, 4000 + Math.random() * 6000);
  }}
  flash();
  schedule();
}})();

</script>
</body>
</html>"""


def main():
    parser = argparse.ArgumentParser(description="TCG Site Generator")
    parser.add_argument("cartes", nargs="?", default="cartes")
    parser.add_argument("output",  nargs="?", default="dist")
    parser.add_argument("--title", default="Archive")
    args = parser.parse_args()

    cartes_dir = Path(args.cartes)
    dist_dir   = Path(args.output)

    if not cartes_dir.exists():
        sys.exit(f"Dossier introuvable : {cartes_dir}")

    link_cards, text_cards, perso = [], [], None
    for md_file in sorted(cartes_dir.glob("*.md")):
        card = parse_card(md_file)
        if card["zone"] == "deck":
            if perso is None:
                perso = card
        elif card["zone"] == "hand":
            text_cards.append(card)
        else:
            link_cards.append(card)

    total = len(link_cards) + len(text_cards) + (1 if perso else 0)
    print(f"Cartes parsées : {total}  ({len(link_cards)} link, {len(text_cards)} text, {1 if perso else 0} perso)")

    dist_dir.mkdir(parents=True, exist_ok=True)
    images_dst = dist_dir / "images"
    images_dst.mkdir(exist_ok=True)

    fonts_src = Path(__file__).resolve().parent.parent / "design-system" / "assets" / "fonts"
    fonts_dst = dist_dir / "fonts"
    if fonts_src.exists():
        fonts_dst.mkdir(exist_ok=True)
        for font_file in fonts_src.glob("*.woff2"):
            shutil.copy2(font_file, fonts_dst / font_file.name)
    else:
        print(f"  Avertissement : dossier de polices introuvable → {fonts_src}")

    all_cards = link_cards + text_cards + ([perso] if perso else [])
    for card in all_cards:
        if card["image"]:
            for base in [cartes_dir, cartes_dir / "images"]:
                src = base / card["image"]
                if src.exists():
                    shutil.copy2(src, images_dst / src.name)
                    break
            else:
                print(f"  Avertissement : image introuvable -> {card['image']}")
        if card["body"]:
            card["body"] = copy_body_images(card["body"], cartes_dir, images_dst)

    html_out = build_html(link_cards, text_cards, perso, args.title)
    out_file = dist_dir / "index.html"
    out_file.write_text(html_out, encoding="utf-8")
    print(f"Généré : {out_file}")


if __name__ == "__main__":
    main()
