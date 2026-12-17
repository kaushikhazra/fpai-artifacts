// Renders deck.json as quest cards. Everything is SVG and CSS; no images.

const esc = s => String(s ?? "").replace(/[&<>"']/g, c =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const INK = "#3a2410";

// ---------- Tag icons: one medallion, a different glyph per kind of news ----------
const GLYPHS = {
  rune:    `<path d="M40 27 L48 46 L30 34 H50 L32 46 Z"/><path d="M40 24 V54" stroke-width="1.2" opacity=".8"/>`,
  shield:  `<path d="M40 25 L52 29 V39 C52 47 46 52 40 55 C34 52 28 47 28 39 V29 Z"/><path d="M40 30 V50 M32 38 H48"/>`,
  crown:   `<path d="M28 47 L30 31 L36 39 L40 28 L44 39 L50 31 L52 47 Z"/><path d="M28 51 H52"/>`,
  anvil:   `<path d="M26 33 H50 C50 36 53 37 56 37 C53 40 49 41 46 42 V45 H50 V50 H31 V45 H35 V42 C30 41 27 38 26 33 Z"/>`,
  chain:   `<ellipse cx="34" cy="39" rx="9" ry="5.5" transform="rotate(-35 34 39)"/><ellipse cx="46" cy="39" rx="9" ry="5.5" transform="rotate(-35 46 39)"/>`,
  tome:    `<path d="M40 30 C35 27 30 27 26 28 V50 C30 49 35 49 40 52 C45 49 50 49 54 50 V28 C50 27 45 27 40 30 Z"/><path d="M40 30 V52 M30 34 H36 M30 39 H36 M44 34 H50 M44 39 H50" stroke-width="1"/>`,
  gear:    `<circle cx="40" cy="39" r="11" stroke-width="5" stroke-dasharray="3.6 3.3"/><circle cx="40" cy="39" r="8"/><circle cx="40" cy="39" r="2.5"/>`,
  flask:   `<path d="M36 26 H44 M37.5 26 V35 L29 50 C28 52 29 53 31 53 H49 C51 53 52 52 51 50 L42.5 35 V26"/><path d="M32 45 H48" stroke-width="1"/>`,
  compass: `<circle cx="40" cy="39" r="14" stroke-width="1"/><path d="M40 24 L44 39 L40 54 L36 39 Z M26 39 L40 35 L54 39 L40 43 Z"/>`,
  scroll:  `<path d="M31 27 H50 C53 27 53 32 50 32 H47 V49 C47 53 43 53 43 49 V46 H28 C25 46 25 51 28 51 H43"/><path d="M31 27 C28 27 28 32 31 32 V46 M35 34 H43 M35 38 H43 M35 42 H41" stroke-width="1"/>`,
  horseshoe: `<path d="M31 52 V40 C31 30 35 26 40 26 C45 26 49 30 49 40 V52"/><path d="M28 52 H34 M46 52 H52" stroke-width="2"/><circle cx="33.5" cy="34" r=".9"/><circle cx="46.5" cy="34" r=".9"/><circle cx="32" cy="42" r=".9"/><circle cx="48" cy="42" r=".9"/>`,
  swords:  `<path d="M28 27 L49 48 M52 27 L31 48"/><path d="M45 46 L49 42 M35 46 L31 42 M48 49 L52 53 M32 49 L28 53" stroke-width="2.2"/>`,
};
const TAGS = {
  "rune":    ["rune", "Arcane Rune"],
  "shield":  ["shield", "Warden's Shield"],
  "seal":    ["crown", "Royal Seal"],
  "anvil":   ["anvil", "Forge Anvil"],
  "chain":   ["chain", "Harness Chain"],
  "tome":    ["tome", "Memory Tome"],
  "gear":    ["gear", "Clockwork Gear"],
  "flask":   ["flask", "Alchemist's Flask"],
  "compass": ["compass", "Wayfinder"],
  "scroll":  ["scroll", "Lore Scroll"],
  "horseshoe": ["horseshoe", "Stable & Armory"],
  "swords":  ["swords", "Raid Call"],
};

function medallion(glyph, size = 74) {
  return `<svg viewBox="0 0 80 80" width="${size}" height="${size}" aria-hidden="true">
    <path d="M40 2 L46 12 L57 7 L58 19 L70 18 L66 29 L78 34 L68 41 L76 51 L64 54 L66 66 L54 63 L50 75 L40 67 L30 75 L26 63 L14 66 L16 54 L4 51 L12 41 L2 34 L14 29 L10 18 L22 19 L23 7 L34 12 Z"
          fill="var(--mid)" stroke="rgba(30,22,14,.7)" stroke-width="1.2"/>
    <circle cx="40" cy="39" r="25" fill="#4a3f35" stroke="rgba(30,22,14,.8)" stroke-width="1.4"/>
    <circle cx="40" cy="39" r="24" fill="var(--hi)" opacity=".18"/>
    <circle cx="40" cy="39" r="20" fill="none" stroke="var(--hi)" stroke-width=".8" opacity=".7"/>
    <g stroke="#d9c9a6" stroke-width="1.7" fill="none" stroke-linecap="round" stroke-linejoin="round">${GLYPHS[glyph]}</g>
  </svg>`;
}

function tagHTML(tag) {
  const [glyph, name] = TAGS[tag] || TAGS.compass;
  return `<div class="tag" title="${esc(name)}">${medallion(glyph)}<span class="tag-name">${esc(name)}</span></div>`;
}

// ---------- Infographic: drawn from the story's own facts ----------
// figure.type: bars | stat | compare | flow | ledger | cast | layers | exchange | timeline
// Everything is laid out in a 340 x 168 box, inked on the parchment.

const W = 340, H = 168, FAINT = "#6b4a26";

function wrap(text, max = 14, lines = 2) {
  const words = String(text ?? "").split(/\s+/).filter(Boolean), out = [""];
  for (const w of words) {
    const cur = out[out.length - 1];
    if ((cur + " " + w).trim().length > max && cur) out.push(w); else out[out.length - 1] = (cur + " " + w).trim();
  }
  if (out.length > lines) { out.length = lines; out[lines - 1] = out[lines - 1].replace(/\W*$/, "") + "…"; }
  return out;
}
const wrapLabel = (label, max = 14) => wrap(label, max, 2);

// multi-line centred (or left/right) text
function tspans(x, y, lines, size, attrs = "", lh = 1.2, anchor = "middle") {
  return `<text x="${x}" y="${y}" font-size="${size}" text-anchor="${anchor}" ${attrs}>${
    lines.map((l, i) => `<tspan x="${x}" dy="${i ? size * lh : 0}">${esc(l)}</tspan>`).join("")}</text>`;
}

function fmt(v, unit) {
  const n = Number(v);
  const s = Number.isInteger(n) ? String(n) : String(+n.toFixed(2));
  if (!unit) return s;
  return unit.length <= 2 || unit === "pts" ? s + unit : s + " " + unit;
}

function heading(t) {
  return `<text x="170" y="17" text-anchor="middle" font-size="11.5" letter-spacing="1.6" font-variant="small-caps">${esc(t)}</text>
    <path d="M110 23 H230" stroke="#5a3a1a" stroke-width="1"/><path d="M165 23 l5 -3 l5 3 l-5 3 z" fill="#5a3a1a"/>`;
}
const note = t => t ? tspans(170, 160, [t], 9, 'font-style="italic" fill="#5a3a1a"') : "";

function defsFor(n) {
  return `<defs>
    <pattern id="hatch-${n}" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="5" height="5" fill="var(--mid)" opacity=".22"/><line x1="0" y1="0" x2="0" y2="5" stroke="var(--lo)" stroke-width="1.6"/>
    </pattern>
    <pattern id="hatch-dim-${n}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
      <line x1="0" y1="0" x2="0" y2="6" stroke="${FAINT}" stroke-width="1"/>
    </pattern>
    <marker id="arr-${n}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10 z" fill="${INK}"/>
    </marker>
  </defs>`;
}
// an inked box: rough-cornered rectangle
function box(x, y, w, h, hero = false, n = 0) {
  const plain = `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="2" fill="rgba(255,248,225,.35)" stroke="${INK}" stroke-width="1.1"/>`;
  if (!hero) return plain;
  // the hero box: rarity hatching, washed back so the lettering on it stays readable
  return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="2" fill="url(#hatch-${n})"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="2" fill="rgba(240,228,198,.62)" stroke="${INK}" stroke-width="1.5"/>`;
}
const arrow = (x1, y1, x2, y2, n, dash = false) =>
  `<path d="M${x1} ${y1} L${x2} ${y2}" stroke="${INK}" stroke-width="1.1" ${dash ? 'stroke-dasharray="3 2"' : ""} marker-end="url(#arr-${n})"/>`;

const DRAW = {
  bars(f, n) {
    const bars = f.bars.slice(0, 4), max = Math.max(...bars.map(b => +b.value));
    const base = f.note ? 122 : 134, h = base - 46, slot = 280 / bars.length, w = Math.min(52, slot - 18);
    return heading(f.title) + `<path d="M26 ${base} H314" stroke="${INK}" stroke-width="1.6"/>` + bars.map((b, i) => {
      const v = +b.value, bh = Math.max(2, (v / max) * h), x = 30 + slot * i + (slot - w) / 2, y = base - bh, cx = x + w / 2, hero = v === max;
      return `<rect x="${x}" y="${y}" width="${w}" height="${bh}" fill="url(#${hero ? "hatch" : "hatch-dim"}-${n})" stroke="${INK}" stroke-width="${hero ? 1.6 : 1.2}"/>
        <text x="${cx}" y="${y - 4}" text-anchor="middle" font-size="${hero ? 14 : 12}" ${hero ? 'font-weight="bold" fill="var(--lo)"' : ""}>${esc(fmt(v, f.unit))}</text>
        ${tspans(cx, base + 11, wrapLabel(b.label, 15), 9, hero ? 'font-weight="bold"' : "", 1.1)}`;
    }).join("") + note(f.note);
  },

  stat(f) {
    const big = String(f.stat), size = big.length <= 6 ? 52 : big.length <= 10 ? 38 : 26;
    return heading(f.title || "The Tally") +
      `<text x="170" y="${92 + size / 4}" text-anchor="middle" font-size="${size}" font-weight="bold" fill="var(--lo)">${esc(big)}</text>
       <path d="M90 122 H250" stroke="#5a3a1a" stroke-width=".8" stroke-dasharray="2 3"/>` +
      tspans(170, 138, [f.label || ""], 12, 'font-style="italic"') + note(f.note);
  },

  // before -> after, or this vs that: two plates and the change between them
  compare(f, n) {
    const plate = (x, side, hero) => box(x, 34, 116, 92, hero, n) +
      `<text x="${x + 58}" y="${80}" text-anchor="middle" font-size="${String(side.value).length > 6 ? 22 : 30}" font-weight="bold" ${hero ? 'fill="var(--lo)"' : ""}>${esc(side.value)}</text>` +
      tspans(x + 58, 99, wrap(side.label, 22, 3), 9.5, hero ? 'font-weight="bold"' : "", 1.15) +
      (side.sub ? tspans(x + 58, 52, [side.sub], 8.5, 'font-style="italic"') : "");
    return heading(f.title) + plate(18, f.left, false) + plate(206, f.right, true) +
      arrow(140, 80, 200, 80, n) +
      tspans(170, 70, wrap(f.change, 10, 2), 11, 'font-weight="bold" fill="#7d4a3a"', 1.1) + note(f.note);
  },

  // how it works: 2-5 steps left to right, arrows between
  flow(f, n) {
    const steps = f.steps.slice(0, 5), k = steps.length, gap = 12, w = (300 - gap * (k - 1)) / k, y = 40, h = f.result ? 70 : 84;
    return heading(f.title) + steps.map((s, i) => {
      const x = 20 + i * (w + gap), last = i === k - 1;
      return box(x, y, w, h, last, n) + tspans(x + w / 2, y + h / 2 - wrap(s, Math.max(9, Math.floor(w / 5)), 5).length * 4.8 + 7, wrap(s, Math.max(9, Math.floor(w / 5)), 5), 9, last ? 'font-weight="bold"' : "", 1.15) +
        (last ? "" : arrow(x + w + 1, y + h / 2, x + w + gap - 1, y + h / 2, n));
    }).join("") + (f.result ? tspans(170, 132, wrap(f.result, 58, 2), 10, 'font-style="italic" fill="var(--lo)" font-weight="bold"', 1.2) : "") + note(f.note);
  },

  // a short ledger of facts with dotted leaders
  ledger(f) {
    const rows = f.rows.slice(0, 5), top = 40, step = Math.min(22, 108 / rows.length);
    return heading(f.title) + rows.map(([k, v], i) => {
      const y = top + i * step + 8;
      return `<text x="26" y="${y}" font-size="10.5">${esc(k)}</text>
        <path d="M${30 + k.length * 5.4} ${y - 2} H${300 - String(v).length * 5.6}" stroke="${FAINT}" stroke-width=".8" stroke-dasharray="1 3"/>
        <text x="314" y="${y}" font-size="10.5" text-anchor="end" font-weight="bold">${esc(v)}</text>`;
    }).join("") + note(f.note);
  },

  // who is involved: the centre and the parties around it
  cast(f, n) {
    const around = f.around.slice(0, 5), cx = 170, cy = 88;
    const spots = [[60, 52], [280, 52], [60, 126], [280, 126], [170, 146]];
    return heading(f.title) + around.map((a, i) => {
      const [x, y] = spots[i];
      return `<path d="M${cx} ${cy} L${x} ${y}" stroke="${FAINT}" stroke-width=".9" stroke-dasharray="3 2"/>
        <rect x="${x - 56}" y="${y - 15}" width="112" height="30" rx="2" fill="#e8dbb8" stroke="${INK}" stroke-width=".9"/>
        <text x="${x}" y="${y - 4}" text-anchor="middle" font-size="7.5" letter-spacing="1" fill="#6b4a26">${esc(String(a.role).toUpperCase())}</text>
        ${tspans(x, y + 8, wrap(a.name, 24, 1), 9.5, 'font-weight="bold"')}`;
    }).join("") +
      `<ellipse cx="${cx}" cy="${cy}" rx="52" ry="22" fill="url(#hatch-${n})" stroke="${INK}" stroke-width="1.5"/>
       <ellipse cx="${cx}" cy="${cy}" rx="52" ry="22" fill="rgba(240,228,198,.75)"/>` +
      tspans(cx, cy - (wrap(f.center, 18, 2).length - 1) * 5 + 3, wrap(f.center, 18, 2), 10.5, 'font-weight="bold" fill="var(--lo)"', 1.1);
  },

  // stacked planes or layers, with what passes between them
  layers(f, n) {
    const ls = f.layers.slice(0, 3), k = ls.length, h = 30, gap = (112 - k * h) / Math.max(1, k - 1);
    return heading(f.title) + ls.map((l, i) => {
      const y = 32 + i * (h + gap);
      return box(30, y, 280, h, i === k - 1, n) +
        `<text x="40" y="${y + 13}" font-size="10" font-weight="bold" font-variant="small-caps">${esc(l.title)}</text>` +
        tspans(40, y + 24, wrap(l.text, 56, 1), 9, "", 1.1, "start") +
        (i < k - 1 ? arrow(170, y + h + 1, 170, y + h + gap - 1, n) +
          (f.between && f.between[i] ? `<text x="178" y="${y + h + gap / 2 + 3}" font-size="9" font-style="italic" fill="#7d4a3a">${esc(f.between[i])}</text>` : "") : "");
    }).join("") + note(f.note);
  },

  // two places and what moves between them
  exchange(f, n) {
    const side = (x, s, hero) => box(x, 36, 112, 88, hero, n) +
      tspans(x + 56, 52, wrap(s.title, 18, 2), 10, 'font-weight="bold" font-variant="small-caps"', 1.1) +
      tspans(x + 56, 80, s.lines.flatMap(l => wrap(l, 20, 2)).slice(0, 4), 9, "", 1.2);
    return heading(f.title) + side(16, f.left, false) + side(212, f.right, true) +
      arrow(132, 66, 208, 66, n) + arrow(208, 96, 132, 96, n, true) +
      tspans(170, 60, [f.top], 9, 'font-style="italic"') + tspans(170, 110, [f.bottom], 9, 'font-style="italic"') +
      note(f.note);
  },

  // dated events on a line
  timeline(f, n) {
    const ev = f.events.slice(0, 4), k = ev.length, x0 = k > 2 ? 62 : 90, x1 = W - x0, y = 72;
    return heading(f.title) + `<path d="M${x0 - 14} ${y} H${x1 + 14}" stroke="${INK}" stroke-width="1.4" marker-end="url(#arr-${n})"/>` +
      ev.map((e, i) => {
        const x = k === 1 ? 170 : x0 + (x1 - x0) * i / (k - 1), last = i === k - 1;
        return `<circle cx="${x}" cy="${y}" r="${last ? 6 : 4.5}" fill="${last ? "var(--mid)" : "#e8dbb8"}" stroke="${INK}" stroke-width="1.2"/>
          <text x="${x}" y="${y - 14}" text-anchor="middle" font-size="12" font-weight="bold" ${last ? 'fill="var(--lo)"' : ""}>${esc(e.date)}</text>
          ${tspans(x, y + 20, wrap(e.text, k > 2 ? 15 : 20, 4), 9, "", 1.2)}`;
      }).join("") + note(f.note);
  },
};

function figureSVG(card) {
  const f = card.figure, n = card.number;
  const type = f && (f.type || (Array.isArray(f.bars) && f.bars.length >= 2 ? "bars" : f.stat ? "stat" : null));
  if (type && DRAW[type]) {
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(f.title || "")}">${defsFor(n)}${DRAW[type](f, n)}</svg>`;
  }
  // no figure: the tag's glyph, large, with the story's area
  const [glyph] = TAGS[card.tag] || TAGS.compass;
  return `<svg viewBox="0 0 ${W} ${H}" aria-hidden="true">${heading(card.area || "A Tale Without Numbers")}
      <g transform="translate(130 36)">${medallion(glyph, 80).replace(/^<svg[^>]*>|<\/svg>$/g, "")}</g></svg>`;
}

// ---------- A whole card ----------
function niceDate(iso) {
  const d = new Date(iso + "T00:00:00");
  return isNaN(d) ? esc(iso) : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

function cardHTML(card) {
  const pct = Math.round(card.score * 100);
  const pips = Array.from({ length: 5 }, (_, i) => `<i class="${i < Math.round(pct / 20) ? "on" : ""}"></i>`).join("");
  const src = card.source || {};
  return `<article class="card" data-rarity="${esc(card.rarity)}" id="card-${card.number}">
    <div class="card-number" aria-label="Card ${card.number}">No. <b>${card.number}</b></div>
    <div class="channel"><div class="inner-frame"><div class="face"><div class="content">
      <div class="infographic">${figureSVG(card)}</div>
      <h1 class="title">${esc(card.headline)}</h1>
      <svg class="rule" viewBox="0 0 200 12" preserveAspectRatio="none" aria-hidden="true">
        <path d="M0 6 H84 M116 6 H200" stroke="#5a3a1a" stroke-width="1"/>
        <path d="M100 1 L106 6 L100 11 L94 6 Z" fill="var(--mid)" stroke="${INK}" stroke-width=".8"/>
        <circle cx="88" cy="6" r="1.6" fill="#5a3a1a"/><circle cx="112" cy="6" r="1.6" fill="#5a3a1a"/>
      </svg>
      <p class="description">${esc(card.description)}</p>
      <div class="source">
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M21 3 C14 4 8 9 6 16 L5 19 L8 18 C15 16 20 10 21 3 Z" fill="#efe2bf" stroke="${INK}" stroke-width="1.1"/>
          <path d="M21 3 L5 19" stroke="${INK}" stroke-width=".9"/><path d="M5 19 L3 21" stroke="${INK}" stroke-width="1.4" stroke-linecap="round"/>
        </svg>
        <span>Scribed by <a href="${esc(src.url)}" target="_blank" rel="noopener">${esc(src.name)}</a> &middot; ${niceDate(src.date)}</span>
      </div>
      <div class="footer">
        ${tagHTML(card.tag)}
        <div class="similarity" title="How close this story is to your taste">
          <span class="label">Affinity</span>
          <span class="value">${pct}<small>%</small></span>
          <div class="pips">${pips}</div>
        </div>
      </div>
    </div></div></div></div>
  </article>`;
}

function appsCardHTML(apps) {
  const items = apps.map(a => `<li><b>${esc(a.name)}</b> <span>(${esc(a.maker)})</span><br>${esc(a.line)}
      <a href="${esc(a.url)}" target="_blank" rel="noopener">${esc(a.source_name)}, ${niceDate(a.date)}</a></li>`).join("");
  return `<article class="card info" data-rarity="common">
    <div class="card-number" aria-label="Notice">Notice</div>
    <div class="channel"><div class="inner-frame"><div class="face"><div class="content">
      <div class="kicker">Posted on the guild board</div>
      <h1 class="title">What the Guilds Are Building</h1>
      <svg class="rule" viewBox="0 0 200 12" preserveAspectRatio="none" aria-hidden="true">
        <path d="M0 6 H84 M116 6 H200" stroke="#5a3a1a" stroke-width="1"/>
        <path d="M100 1 L106 6 L100 11 L94 6 Z" fill="var(--mid)" stroke="${INK}" stroke-width=".8"/>
      </svg>
      <ol>${items}</ol>
    </div></div></div></div>
  </article>`;
}

fetch("deck.json", { cache: "no-store" })
  .then(r => r.json())
  .then(deck => {
    const cards = [...deck.cards].sort((a, b) => a.number - b.number);
    document.getElementById("dated").textContent =
      deck.date ? `${cards.length} cards, gathered ${niceDate(deck.date)}` : `${cards.length} cards`;
    let html = cards.map(cardHTML).join("");
    if (deck.info && deck.info.apps && deck.info.apps.length) html += appsCardHTML(deck.info.apps);
    document.getElementById("deck").innerHTML = html;
  })
  .catch(e => {
    document.getElementById("deck").innerHTML = `<p class="error">Could not read deck.json: ${esc(e.message)}</p>`;
  });
