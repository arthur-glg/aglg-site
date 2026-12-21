# Handoff: TCG Personal Link Site

## Overview
A personal link-in-bio site styled as a **Trading Card Game (TCG)** board. Projects are represented as collectible cards scattered on a game board, works-in-progress sit as a "hand" of cards fanned at the bottom (cropped at the art frame edge for immersion), and the owner's identity card peeks out of a deck pile on the right. Includes light/dark mode toggle and foil shimmer animation on rare/mythic cards.

---

## About the Design Files
The files in this bundle (`TCG Link Site.html`, `tweaks-panel.jsx`) are **design references created as HTML prototypes** — they show the intended look, feel, and interactions. Your task is to **recreate this design in your target codebase** (React, Next.js, Vue, etc.) using its established patterns and libraries. Do not ship the prototype HTML directly.

## Fidelity
**High-fidelity.** Colors, typography, spacing, animations, hover states, and interactions are all finalized. Implement pixel-for-pixel using the tokens listed below.

---

## Layout Overview

The page is a **full-viewport, no-scroll** layout (`height: 100dvh; overflow: hidden`) split into two vertical sections:

```
┌─────────────────────────────────────────────┐
│  BOARD (flex: 1, fills remaining height)    │
│  scattered project cards + deck pile right  │
├─────────────────────────────────────────────┤
│  HAND (fixed height, cropped at art edge)   │
│  fan of 3 WIP cards, bottom clipped         │
└─────────────────────────────────────────────┘
```

---

## Responsive Card Sizing

All card dimensions and derived sizes use two CSS custom properties:

```css
--card-h: clamp(150px, 26vh, 270px);   /* scales with viewport height */
--card-w: calc(var(--card-h) * 190 / 270);  /* maintains 190:270 aspect ratio */
```

This means cards are **270×190px at 1080p+**, shrinking proportionally on smaller screens. All internal card spacing, font sizes, and layout values use `clamp()` tied to `vh` units so everything scales harmoniously.

---

## Screens / Views

### 1. Board Area (`.board-wrap`)
- `flex: 1 1 auto; min-height: 0` — fills all space above the hand
- Contains `.board` (max-width 1050px, `position: relative`) and `.deck-pile` (absolute, right side)
- `.board` has `margin-right: calc(var(--card-w) + 80px)` to leave room for the deck pile

**Card positions on board (percent of board container):**
| Card | left | top | rotate | z-index |
|------|------|-----|--------|---------|
| grimoire.dev | 14% | 30% | -5deg | 4 |
| Pixel Foundry | 44% | 26% | 4deg | 5 |
| Ritual Notebook | 73% | 31% | -3deg | 6 |
| Lab.exe | 33% | 78% | 5deg | 3 |

### 2. Deck Pile (`.deck-pile`)
- `position: absolute; right: 32px; top: 50%; transform: translateY(-50%) rotate(-2deg)`
- Size: `var(--card-w) × var(--card-h)`
- Stack of 5 card-back layers with slight CSS transform offsets
- **Card back:** teal/mint gradient + horizontal line repeat + centered `✦` glyph (`font-size: calc(var(--card-w) * 72 / 190)`) + inner frame border
- **Personal card** peeks left: `top: calc(var(--card-h)*40/270); left: calc(var(--card-w)*-100/190); rotate(-14deg)`
- On hover: slides to `left: calc(var(--card-w)*-160/190); top: calc(var(--card-h)*20/270); rotate(-4deg)`, `transition: 0.25s ease-out`
- Two "front" deck layers sit on top to visually pin the personal card

### 3. Hand Fan (`.hand-wrap` + `.hand`)
- `position: relative; z-index: 20` — stacks above board so hovered cards rise freely
- `height: calc(var(--card-h) * 0.68 + clamp(10px, 1.5vh, 24px))` — shows only top 68% of cards
- **Cropping technique:** `clip-path: inset(-600px -600px 0 -600px)` — hard clips the bottom edge while allowing overflow in all other directions (hover cards can rise above without being clipped)
- Border-top: `1.5px solid var(--ink-faint)` with a gradient shimmer overlay (`::before` pseudo)
- Cards inside use `align-items: flex-start` so the top is anchored and the bottom bleeds off

**Hand card fan rotations:**
```css
.hand .w-card:nth-child(1) { transform: rotate(-10deg); }
.hand .w-card:nth-child(2) { transform: rotate(0deg); }
.hand .w-card:nth-child(3) { transform: rotate(10deg); }
```
- `transform-origin: center 115%` (pivot from below the card)
- `margin: 0 calc(var(--card-w) * -26 / 190)` (overlap)

---

## The Card Component (`.w-card`)

**Size:** `var(--card-w) × var(--card-h)`

**Structure (top → bottom):**
1. `.w-card-nm` — name (left) + rarity diamond gem (right)
2. `.w-card-type` — subtype line
3. `.w-card-art` — illustration placeholder (`flex: 1`)
4. `.w-card-tags` — tag pills
5. `.w-card-flavor` — italic flavor text

**Base styles:**
```css
background: linear-gradient(180deg, var(--bg-2), var(--bg-1));
border: 1.5px solid var(--ink-faint);
border-radius: 4px;
padding: clamp(6px, 1vh, 10px);
box-shadow:
  0 10px 24px rgba(0,0,0,0.55), 0 2px 0 rgba(0,0,0,0.5),
  inset 0 0 0 3px var(--bg-1), inset 0 0 0 4px var(--ink-faint),
  inset 0 0 40px rgba(0,0,0,0.55);
```

**Rarity variants:**
| Rarity | Gem color | Frame glow |
|--------|-----------|------------|
| common | `#7a8470` | none |
| rare | `oklch(0.78 0.12 95)` gold | `oklch(0.52 0.13 155)` green |
| mythic | `oklch(0.68 0.18 20)` ember | `oklch(0.50 0.15 155)` green |

Rare/mythic cards get a colored `border-color`, a glowing `box-shadow`, and a foil shimmer `::before` overlay (`mix-blend-mode: screen`).

**Typography inside card:**
| Element | Font | Size |
|---------|------|------|
| Name | Pirata One | `clamp(13px, 2.2vh, 22px)` |
| Type line | Press Start 2P | `clamp(5.5px, 0.7vh, 7px)` |
| Art label | Press Start 2P | `clamp(5.5px, 0.7vh, 7px)` |
| Tags | Press Start 2P | `clamp(4px, 0.65vh, 6.5px)` |
| Flavor | VT323 | `clamp(10px, 1.4vh, 14px)` |

---

## Interactions & Behavior

| Interaction | Behavior |
|-------------|----------|
| Board card hover | Lifts, unrotates, `scale(1.08) translateY(-8px)`, green `0 0 0 2px` outline, `z-index: 50` |
| Hand card hover | `translateY(calc(var(--card-h)*-44/270)) scale(1.1)`, rises above hand-wrap (z-index 20 ensures it clears board) |
| Personal card hover | Slides further left out of deck, less rotation |
| Mode toggle | Toggles `body.light` class; persisted in `localStorage('tcg-mode')` |
| Foil shimmer | JS `setInterval` — picks random rare/mythic card, adds `.flash` class, removes on `animationend`. Default: every 6s |
| Card click | `href` opens in new tab |

---

## Design Tokens

### Colors
```css
/* Dark mode */
--bg-0: #07110f;    --bg-1: #0d1a1c;    --bg-2: #142528;
--ink: #e2e5d0;     --ink-2: #b9c0a4;   --ink-soft: #7a8470;   --ink-faint: #3a463f;
--gold: oklch(0.78 0.12 95);    /* rare gem */
--ember: oklch(0.68 0.18 20);   /* mythic gem */

/* Light mode overrides */
--bg-0: #f0ede4;    --bg-1: #e8e4d8;    --bg-2: #ddd8c8;
--ink: #1c2418;     --ink-2: #3a3d2e;   --ink-soft: #6b7060;   --ink-faint: #b8b5a4;
--gold: oklch(0.55 0.12 85);    --ember: oklch(0.52 0.18 28);
```

### Fonts (Google Fonts)
```
Pirata One     → card names
VT323          → flavor text, body
Press Start 2P → type lines, tags, UI labels
Jacquard 12    → fallback for card names
```

### Body background (dark)
```css
radial-gradient(ellipse at 20% 15%, oklch(0.35 0.10 280 / 0.35), transparent 55%),
radial-gradient(ellipse at 85% 25%, oklch(0.40 0.09 200 / 0.30), transparent 55%),
radial-gradient(ellipse at 50% 100%, oklch(0.38 0.09 150 / 0.30), transparent 60%),
repeating-radial-gradient(circle at 50% 50%, rgba(255,255,255,0.010) 0 2px, transparent 2px 4px),
linear-gradient(180deg, #0b1616 0%, #080f14 55%, #060a10 100%)
```

---

## Data Model

```js
// Board cards (linked projects)
{ name, href, type, rarity: "common"|"rare"|"mythic", tags: string[], flavor, art }

// Hand cards (WIP projects) — same shape, no href
{ name, type, rarity, tags, flavor, art }

// Personal card (identity) — in deck pile
{ name, type, rarity, tags, flavor, art }
```

---

## Foil Shimmer Implementation
```js
// Add .flash class to a random rare/mythic card on interval
const card = randomRareCard();
card.classList.remove('flash');
void card.offsetWidth; // force reflow to restart animation
card.classList.add('flash');
card.addEventListener('animationend', () => card.classList.remove('flash'), { once: true });
```
CSS animation: `shimmer-flash` — sweeps a `linear-gradient` overlay at `mix-blend-mode: screen` across the card in 1.8s.

---

## Implementation Notes for Claude Code
1. **Card component first** — atomic unit; accept `rarity`, `name`, `type`, `tags`, `flavor`, `art`, `href` props.
2. **Responsive sizing** — use the `--card-h / --card-w` CSS variable pattern; all spacing/font values clamp against `vh`.
3. **Board** — `position: relative` container, absolute children with `--x`, `--y`, `--rot` CSS vars.
4. **Hand crop trick** — `clip-path: inset(-600px -600px 0 -600px)` on the hand container + `z-index: 20` so hovered cards rise above the board without being clipped.
5. **Deck pile** — pure CSS layering; 5 `div`s with staggered `transform: translate() rotate()`.
6. **Foil shimmer** — `::before` pseudo at `mix-blend-mode: screen`, `opacity: 0` by default, animated via `.flash` class added by JS interval.
7. **Light/dark** — toggle `body.light` class, persist in `localStorage`.

---

## Files in This Package
| File | Purpose |
|------|---------|
| `TCG Link Site.html` | Full design reference — open in any browser |
| `tweaks-panel.jsx` | Tweaks panel (React/Babel, design-time exploration only) |
| `README.md` | This document |
