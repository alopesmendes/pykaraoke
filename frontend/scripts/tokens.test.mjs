// The v2 design tokens: css/tokens.css matches the colour table, the contrast table, the spacing,
// radius, elevation and motion values of design/pykaraoke_design_system_v2_foundations_specs.md.
// No hex value may appear in base.css or components.css. Run with: npm test (from frontend/).

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const read = (path) => readFileSync(join(ROOT, path), 'utf8');
const spec = read('design/pykaraoke_design_system_v2_foundations_specs.md');
const tokens = read('css/tokens.css');
const stripComments = (css) => css.replace(/\/\*[\s\S]*?\*\//g, '');

// The body of the first rule whose selector is exactly `selector`.
function block(css, selector) {
  const start = css.indexOf(`${selector} {`);
  assert.notEqual(start, -1, `tokens.css has no ${selector} block`);
  return css.slice(start, css.indexOf('}', start));
}

// name -> value (lower case) for every custom property in a block.
function props(text) {
  const out = {};
  for (const m of text.matchAll(/(--[a-z0-9-]+)\s*:\s*([^;]+);/gi)) out[m[1]] = m[2].trim().toLowerCase();
  return out;
}

const light = props(block(tokens, ':root'));
const dark = props(block(tokens, ':root[data-theme="dark"]'));

// The colour table: | **Role** | `--color-x` | `#light` | `#dark` | usage |
const colourRows = [...spec.matchAll(/^\| \*\*[^*]+\*\* \| `(--color-[a-z-]+)` \| `(#[0-9a-f]{6})` \| `(#[0-9a-f]{6})` \|/gim)]
  .map((m) => ({ name: m[1], light: m[2].toLowerCase(), dark: m[3].toLowerCase() }));

test('the spec colour table has all 37 roles', () => {
  assert.equal(colourRows.length, 37);
});

test('tokens.css light values match the spec colour table', () => {
  for (const row of colourRows) assert.equal(light[row.name], row.light, `light ${row.name}`);
});

test('tokens.css dark values match the spec colour table', () => {
  for (const row of colourRows) assert.equal(dark[row.name], row.dark, `dark ${row.name}`);
});

test('the dark values also apply when the system asks for dark and no theme is set', () => {
  const m = tokens.match(/@media \(prefers-color-scheme: dark\) \{([\s\S]*?)\n\}\n/);
  assert.ok(m, 'tokens.css has a prefers-color-scheme: dark block');
  const system = props(m[1]);
  for (const row of colourRows) assert.equal(system[row.name], row.dark, `system dark ${row.name}`);
});

test('the focus ring colour is defined in both themes', () => {
  assert.ok(light['--color-focus-ring'], 'light --color-focus-ring');
  assert.ok(dark['--color-focus-ring'], 'dark --color-focus-ring');
});

// ---- WCAG contrast: every pair of the spec's §1.2 table ----

const luminance = (hex) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((c) =>
    c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const ratio = (a, b) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};

const contrastRows = [...spec.matchAll(/^\| `([a-z-]+)` \/ `([a-z-]+)`[^|]*\| \*\*([\d.]+):1\*\* \| \*\*([\d.]+):1\*\* \| (>= [\d.]+):1/gm)];

test('the spec contrast table lists the pairs', () => {
  assert.ok(contrastRows.length >= 19, `found ${contrastRows.length}`);
});

for (const [, fg, bg, , , need] of contrastRows) {
  test(`contrast ${fg} / ${bg} meets the required ratio in both themes`, () => {
    const min = Number(need.replace('>= ', ''));
    for (const [theme, vars] of [['light', light], ['dark', dark]]) {
      const got = ratio(vars[`--color-${fg}`], vars[`--color-${bg}`]);
      assert.ok(got >= min, `${theme}: ${fg} / ${bg} is ${got.toFixed(2)}:1, needs ${min}:1`);
    }
  });
}

// ---- Spacing, radius, elevation, motion (§1.4) ----

const spacingPx = { 1: 4, 2: 8, 3: 12, 4: 16, 5: 20, 6: 24, 8: 32, 10: 40, 12: 48, 16: 64 };
test('spacing tokens are the 4px scale, --space-n = n × 4px for the listed steps', () => {
  for (const [n, px] of Object.entries(spacingPx)) {
    assert.equal(light[`--space-${n}`], `${px}px`, `--space-${n}`);
  }
});

const radiusPx = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, full: 9999 };
test('radius tokens match the spec', () => {
  for (const [name, px] of Object.entries(radiusPx)) {
    assert.equal(light[`--radius-${name}`], `${px}px`, `--radius-${name}`);
  }
});

test('elevation tokens exist for levels 1 and 2 in both themes', () => {
  for (const vars of [light, dark]) {
    assert.ok(vars['--elevation-1'], '--elevation-1');
    assert.ok(vars['--elevation-2'], '--elevation-2');
  }
});

test('motion tokens match the spec: 150ms, 240ms, 360ms, one easing curve', () => {
  assert.equal(light['--duration-fast'], '150ms');
  assert.equal(light['--duration-normal'], '240ms');
  assert.equal(light['--duration-slow'], '360ms');
  assert.equal(light['--ease-standard'], 'cubic-bezier(0.2, 0, 0, 1)');
});

test('reduced motion collapses every duration to 1ms', () => {
  const m = tokens.match(/@media \(prefers-reduced-motion: reduce\) \{([\s\S]*?)\n\}\n/);
  assert.ok(m, 'tokens.css has a prefers-reduced-motion block');
  const reduced = props(m[1]);
  for (const name of ['--duration-fast', '--duration-normal', '--duration-slow']) {
    assert.equal(reduced[name], '1ms', name);
  }
});

// ---- Rules for the rest of the stylesheet ----

test('no hex value appears in base.css or components.css', () => {
  for (const file of ['css/base.css', 'css/components.css']) {
    const hits = stripComments(read(file)).match(/#[0-9a-fA-F]{3,8}\b/g) ?? [];
    assert.deepEqual(hits, [], `${file} has hex values`);
  }
});

test('every Material colour name still used by the stylesheets is defined in tokens.css', () => {
  const used = new Set();
  for (const file of ['css/base.css', 'css/components.css']) {
    for (const m of stripComments(read(file)).matchAll(/--md-sys-color-[a-z-]+/g)) used.add(m[0]);
  }
  for (const name of used) assert.ok(light[name], `${name} is used but not defined`);
});

test('the generator is retired', () => {
  assert.equal(existsSync(join(ROOT, 'scripts/make-tokens.mjs')), false);
});
