// Responsive behaviour (the responsive-components skill): the components that sit in several places
// adapt to their own container, not the viewport. Every query names a container that is declared,
// no viewport height is used without dvh, and the 320px rules that the pages rely on are present.
// Run with: npm test (from frontend/).

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const stripComments = (css) => css.replace(/\/\*[\s\S]*?\*\//g, '');
const components = stripComments(readFileSync(join(ROOT, 'css/components.css'), 'utf8'));
const base = stripComments(readFileSync(join(ROOT, 'css/base.css'), 'utf8'));
const all = components + base;

// Components that appear in more than one place: each is its own container.
const CONTAINERS = ['event-card', 'song-row', 'inbox__item', 'panel', 'auth-card', 'code-dialog'];

for (const name of CONTAINERS) {
  test(`.${name} is a named inline-size container`, () => {
    const rule = new RegExp(`\\.${name}\\s*\\{[^}]*container-type:\\s*inline-size[^}]*\\}`);
    assert.match(components, rule);
    assert.match(components, new RegExp(`\\.${name}\\s*\\{[^}]*container-name:\\s*${name}\\b`));
  });

  test(`.${name} changes its layout through a @container query`, () => {
    assert.match(components, new RegExp(`@container ${name} \\(`));
  });
}

test('every @container query names a container that is declared', () => {
  const declared = new Set([...components.matchAll(/container-name:\s*([\w-]+)/g)].map((m) => m[1]));
  for (const m of components.matchAll(/@container\s+([\w-]+)\s*\(/g)) {
    assert.ok(declared.has(m[1]), `@container ${m[1]} has no container-name`);
  }
});

test('no container uses size containment, which would collapse its height', () => {
  assert.doesNotMatch(all, /container-type:\s*size/);
});

test('no viewport height is used without dvh', () => {
  assert.doesNotMatch(all, /\b\d+(\.\d+)?vh\b/);
});

test('the table scrolls sideways inside its wrapper, the page never does', () => {
  assert.match(base, /\.table-scroll\s*\{[^}]*overflow-x:\s*auto/);
});

test('card grids use a min() floor, so one column never exceeds a 320px screen', () => {
  assert.match(base, /repeat\(auto-fit,\s*minmax\(min\(100%,/);
});

test('long text can break anywhere: pseudos, places and URLs do not overflow', () => {
  assert.match(base, /body\s*\{[^}]*overflow-wrap:\s*anywhere/);
});

test('the touch target is 48px', () => {
  assert.match(base, /--touch-min:\s*3rem/);
});

test('text fields are 16px or more, so iOS does not zoom on focus', () => {
  assert.match(components, /\.field input[^{]*\{[^}]*font-size:\s*var\(--body-lg\)/);
});
