// Generates css/tokens.css from the seed colour. Run by hand, once per seed change:
//   node frontend/scripts/make-tokens.mjs
// The output is committed. Pages never load this script.
//
// Exit code 1 when a text pair cannot reach WCAG AA even after stepping its tone.

import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import {
  Hct,
  SchemeContent,
  MaterialDynamicColors as M,
  argbFromHex,
  hexFromArgb,
} from '@material/material-color-utilities';

const SEED = '#CAF7F9';
const OUT = fileURLToPath(new URL('../css/tokens.css', import.meta.url));
const AA_BODY = 4.5;

// Every role written to the CSS. Names map to --md-sys-color-<kebab-case>.
const ROLES = [
  'primary', 'onPrimary', 'primaryContainer', 'onPrimaryContainer',
  'secondary', 'onSecondary', 'secondaryContainer', 'onSecondaryContainer',
  'tertiary', 'onTertiary', 'tertiaryContainer', 'onTertiaryContainer',
  'error', 'onError', 'errorContainer', 'onErrorContainer',
  'background', 'onBackground', 'surface', 'onSurface',
  'surfaceVariant', 'onSurfaceVariant', 'outline', 'outlineVariant',
  'surfaceDim', 'surfaceBright', 'surfaceContainerLowest', 'surfaceContainerLow',
  'surfaceContainer', 'surfaceContainerHigh', 'surfaceContainerHighest',
  'inverseSurface', 'inverseOnSurface', 'inversePrimary', 'shadow', 'scrim',
];

// Text on a background that must reach 4.5:1.
const TEXT_PAIRS = [
  ['onPrimary', 'primary'],
  ['onPrimaryContainer', 'primaryContainer'],
  ['onSecondary', 'secondary'],
  ['onSecondaryContainer', 'secondaryContainer'],
  ['onTertiary', 'tertiary'],
  ['onTertiaryContainer', 'tertiaryContainer'],
  ['onError', 'error'],
  ['onErrorContainer', 'errorContainer'],
  ['onBackground', 'background'],
  ['onSurface', 'surface'],
  ['onSurface', 'surfaceContainerLowest'],
  ['onSurface', 'surfaceContainerLow'],
  ['onSurface', 'surfaceContainer'],
  ['onSurface', 'surfaceContainerHigh'],
  ['onSurface', 'surfaceContainerHighest'],
  ['onSurfaceVariant', 'surface'],
  ['onSurfaceVariant', 'surfaceContainer'],
  ['onSurfaceVariant', 'surfaceContainerHigh'],
  ['inverseOnSurface', 'inverseSurface'],
  ['primary', 'surface'],
];

const seedHct = Hct.fromInt(argbFromHex(SEED));
const schemes = {
  light: new SchemeContent(seedHct, false, 0),
  dark: new SchemeContent(seedHct, true, 0),
};

// WCAG 2 relative luminance and contrast ratio, from ARGB.
function luminance(argb) {
  const channel = (c) => {
    const s = c / 255;
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  };
  const r = channel((argb >> 16) & 0xff);
  const g = channel((argb >> 8) & 0xff);
  const b = channel(argb & 0xff);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

// If a foreground fails, step its tone toward darker (lower tone) until it passes.
// Returns the adjusted ARGB and the list of steps taken.
function ensureContrast(fgArgb, bgArgb) {
  let hct = Hct.fromInt(fgArgb);
  let steps = 0;
  let argb = fgArgb;
  while (contrast(argb, bgArgb) < AA_BODY && hct.tone > 0) {
    hct = Hct.from(hct.hue, hct.chroma, hct.tone - 1);
    argb = hct.toInt();
    steps += 1;
  }
  return { argb, steps, passed: contrast(argb, bgArgb) >= AA_BODY };
}

const kebab = (name) => name.replace(/([A-Z])/g, '-$1').toLowerCase();

const values = {};
const report = [];
let failed = false;

// The design system (frontend/design/pykaraoke_design_system.md) lists every colour role for both
// modes. Those values win; the library output is only the fallback for a role the file lacks.
const DESIGN_SYSTEM = fileURLToPath(new URL('../design/pykaraoke_design_system.md', import.meta.url));
const camel = (name) => name.replace(/-([a-z])/g, (_, c) => c.toUpperCase());

function readDesignSystem() {
  const text = readFileSync(DESIGN_SYSTEM, 'utf8');
  const start = text.indexOf('\n  light:\n');
  const mid = text.indexOf('\n  dark:\n');
  if (start < 0 || mid < start) throw new Error('light and dark colour blocks not found in the design system');
  const read = (chunk) => {
    const out = {};
    for (const [, name, hex] of chunk.matchAll(/^ {4}([a-z-]+): "(#[0-9A-Fa-f]{6})"/gm)) {
      out[camel(name)] = argbFromHex(hex);
    }
    return out;
  };
  return { light: read(text.slice(start, mid)), dark: read(text.slice(mid, text.indexOf('\n```', mid))) };
}

const OVERRIDES = readDesignSystem();

for (const [mode, scheme] of Object.entries(schemes)) {
  values[mode] = {};
  for (const role of ROLES) {
    values[mode][role] = OVERRIDES[mode]?.[role] ?? M[role].getArgb(scheme);
  }
  for (const [fgName, bgName] of TEXT_PAIRS) {
    const fg = values[mode][fgName];
    const bg = values[mode][bgName];
    const before = contrast(fg, bg);
    if (before >= AA_BODY) continue;
    const fixed = ensureContrast(fg, bg);
    if (fixed.passed) {
      values[mode][fgName] = fixed.argb;
      report.push(`${mode}: ${fgName} on ${bgName} ${before.toFixed(2)}:1 -> stepped ${fixed.steps} tone(s) to ${contrast(fixed.argb, bg).toFixed(2)}:1`);
    } else {
      failed = true;
      report.push(`${mode}: ${fgName} on ${bgName} ${before.toFixed(2)}:1 -> CANNOT reach ${AA_BODY}:1`);
    }
  }
}

const lines = [];
lines.push('/* Generated by frontend/scripts/make-tokens.mjs from seed ' + SEED + '. Do not edit by hand. */');
lines.push('/* Scheme: Material 3 SchemeContent. Light is the default; data-theme overrides the system setting. */');
lines.push('');
const block = (selector, mode) => {
  const decls = ROLES.map((role) => `  --md-sys-color-${kebab(role)}: ${hexFromArgb(values[mode][role])};`);
  return `${selector} {\n${decls.join('\n')}\n}`;
};
lines.push(block(':root', 'light'));
lines.push('');
lines.push(block(':root[data-theme="light"]', 'light'));
lines.push('');
lines.push('@media (prefers-color-scheme: dark) {');
lines.push(block(':root:not([data-theme="light"])', 'dark').split('\n').map((l) => (l ? '  ' + l : l)).join('\n'));
lines.push('}');
lines.push('');
lines.push(block(':root[data-theme="dark"]', 'dark'));
lines.push('');

writeFileSync(OUT, lines.join('\n'));

console.log(`Wrote ${OUT}`);
for (const line of report.length ? report : ['All text pairs reach 4.5:1 without adjustment.']) {
  console.log(line);
}
if (failed) {
  console.error('Some text pairs cannot reach WCAG AA. Fix the seed or the pair.');
  process.exit(1);
}
