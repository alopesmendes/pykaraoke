// The v2 type scale: css/base.css defines the seven roles of design/pykaraoke_design_system_v2_foundations_specs.md
// (§1.3) with the spec's size, line height and weight, at 320px and from 56rem. The older size names
// the stylesheets still use resolve to a role. No stylesheet sets a font size in pixels.
// Run with: npm test (from frontend/).

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const spec = readFileSync(join(ROOT, 'design/pykaraoke_design_system_v2_foundations_specs.md'), 'utf8');
const base = readFileSync(join(ROOT, 'css/base.css'), 'utf8');
const components = readFileSync(join(ROOT, 'css/components.css'), 'utf8');

// §1.3 rows: | **Display** | `28px / 34px` (`1.75rem`) | `36px / 44px` (`2.25rem`) | 700 |
const specRows = [...spec.matchAll(/^\| \*\*(Display|Headline|Title|Body|Label|Caption|Mono)\*\* \| `(\d+)px \/ (\d+)px`[^|]*\| `(\d+)px \/ (\d+)px`[^|]*\| (\d+)/gm)]
  .map((m) => ({
    role: m[1].toLowerCase(),
    mobile: { size: Number(m[2]), leading: Number(m[3]) },
    desktop: { size: Number(m[4]), leading: Number(m[5]) },
    weight: Number(m[6]),
  }));

test('the spec type table has the seven roles', () => {
  assert.deepEqual(specRows.map((r) => r.role), ['display', 'headline', 'title', 'body', 'label', 'caption', 'mono']);
});

// The media block from 56rem, and everything outside it.
const DESKTOP = '@media (min-width: 56rem) {';
function splitDesktop(css) {
  const start = css.indexOf(DESKTOP);
  if (start === -1) return { mobile: css, desktop: '' };
  const end = css.indexOf('\n}\n', start);
  return { mobile: css.slice(0, start) + css.slice(end + 3), desktop: css.slice(start + DESKTOP.length, end) };
}
const { mobile: mobileCss, desktop: desktopCss } = splitDesktop(base);

function props(text) {
  const out = {};
  for (const m of text.matchAll(/(--[a-z0-9-]+)\s*:\s*([^;]+);/gi)) out[m[1]] = m[2].trim();
  return out;
}
const toPx = (value) => {
  if (value.endsWith('rem')) return Number(value.slice(0, -3)) * 16;
  if (value.endsWith('px')) return Number(value.slice(0, -2));
  throw new Error(`unit not handled: ${value}`);
};

// The role's effective values at each width: the desktop override, if any, else the mobile value.
const mobileProps = props(mobileCss);
const desktopProps = { ...mobileProps, ...props(desktopCss) };

for (const row of specRows) {
  test(`${row.role}: size and line height match the spec at 320px and from 56rem`, () => {
    assert.equal(toPx(mobileProps[`--type-${row.role}-size`]), row.mobile.size, 'mobile size');
    assert.equal(toPx(mobileProps[`--type-${row.role}-leading`]), row.mobile.leading, 'mobile line height');
    assert.equal(toPx(desktopProps[`--type-${row.role}-size`]), row.desktop.size, 'desktop size');
    assert.equal(toPx(desktopProps[`--type-${row.role}-leading`]), row.desktop.leading, 'desktop line height');
  });

  test(`${row.role}: weight matches the spec`, () => {
    assert.equal(Number(mobileProps[`--type-${row.role}-weight`]), row.weight);
  });
}

test('the desktop block changes only the roles that differ on desktop', () => {
  const changed = Object.keys(props(desktopCss)).map((k) => k.replace(/^--type-|-(size|leading)$/g, ''));
  const expected = specRows.filter((r) => r.mobile.size !== r.desktop.size).map((r) => r.role);
  assert.deepEqual([...new Set(changed)].sort(), expected.sort());
});

// The older size names the stylesheets use. Each resolves to the role it stands for.
const OLD_NAMES = {
  'display-lg': 'display', 'display-md': 'display',
  'headline-lg': 'headline', 'headline-md': 'headline',
  'headline-sm': 'title', 'title-lg': 'headline', 'title-md': 'title', 'title-sm': 'label',
  'body-lg': 'body', 'body-md': 'body', 'body-sm': 'caption',
  'label-lg': 'label', 'label-md': 'caption', 'label-sm': 'caption', 'mono-sm': 'mono',
};

for (const [old, role] of Object.entries(OLD_NAMES)) {
  test(`--${old} is an alias of the ${role} role`, () => {
    assert.equal(mobileProps[`--${old}`], `var(--type-${role}-size)`);
  });
}

test('every older size name used by a stylesheet is defined', () => {
  const used = new Set();
  for (const css of [components, base]) {
    for (const m of css.matchAll(/var\(--((?:display|headline|title|body|label|caption|mono)-[a-z]+)\)/g)) used.add(m[1]);
  }
  for (const name of used) assert.ok(name in OLD_NAMES, `--${name} is used but has no alias`);
});

test('no stylesheet sets a font size in pixels', () => {
  for (const file of readdirSync(join(ROOT, 'css'))) {
    if (!file.endsWith('.css')) continue;
    const css = readFileSync(join(ROOT, 'css', file), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
    assert.doesNotMatch(css, /font-size:\s*\d+(\.\d+)?px/, `${file} sets a pixel font size`);
  }
});
