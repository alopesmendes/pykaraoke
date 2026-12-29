// The v2 components (design spec section 2): every component is styled in css/components.css,
// with its states, on the v2 tokens. No Material colour name, no raw shadow, no millisecond
// literal in the component rules. Run with: npm test (from frontend/).

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const read = (path) => readFileSync(join(ROOT, path), 'utf8');
const stripComments = (css) => css.replace(/\/\*[\s\S]*?\*\//g, '');
const components = stripComments(read('css/components.css'));
const base = stripComments(read('css/base.css'));
const tokens = read('css/tokens.css');

// The spec's §2 components, by the class that styles them.
const SPEC_COMPONENTS = [
  'button', 'tool', // 1 buttons, round icon button
  'site-header', 'site-nav', 'back-link', 'page-head', // 2 navigation
  'chip', 'segmented', 'switch', 'stepper', 'choice', 'select', // 3 selection
  'chip-status', 'tag', 'pill', // 4 status and labels
  'card', 'panel', 'stat', 'empty-state', 'event-card', // 5 cards and panels
  'song-row', 'inbox__item', 'list-row-actions', // 6 lists and rows
  'table-scroll', 'pager', // 7 tables and paging
  'field', 'password-field', 'checklist', // 8 fields
  'note', 'toast', 'progress', 'spinner', // 9 feedback
  'code-dialog', 'dialog-actions', // 10 dialogs
  'facts', 'counter', // 11 data
  'auth-card', // 12 public auth card
];

for (const name of SPEC_COMPONENTS) {
  test(`component .${name} is styled`, () => {
    assert.match(components + base, new RegExp(`\\.${name}(?![\\w-])`), `no rule for .${name}`);
  });
}

test('no Material colour name remains in the stylesheets', () => {
  for (const css of [components, base, tokens]) {
    assert.doesNotMatch(css, /--md-sys-/);
  }
});

test('every shadow uses an elevation token', () => {
  const shadows = [...components.matchAll(/box-shadow:\s*([^;]+);/g)].map((m) => m[1]);
  assert.ok(shadows.length > 0);
  for (const s of shadows) assert.match(s, /^var\(--elevation-[12]\)$/, `raw shadow: ${s}`);
});

test('component durations come from tokens, never a millisecond literal', () => {
  assert.doesNotMatch(components, /\b\d+ms\b/);
});

test('the focus ring is the v2 focus colour, in both themes', () => {
  assert.match(base, /:focus-visible\s*\{[^}]*outline:\s*2px solid var\(--color-focus-ring\)/);
});

test('buttons have hover, pressed, disabled and busy states', () => {
  assert.match(components, /\.button:hover/);
  assert.match(components, /\.button:active:not\(:disabled\)\s*\{[^}]*scale\(0\.98\)/);
  assert.match(components, /\.button:disabled[^{]*\{[^}]*opacity:\s*0\.45/);
  assert.match(components, /\.button\[aria-busy="true"\]/);
});

test('selection controls expose their state in the markup, not colour alone', () => {
  assert.match(components, /\.chip\[aria-pressed="true"\]/);
  assert.match(components, /\.switch\[aria-checked="true"\]/);
  assert.match(components, /\.choice input:checked/);
});

test('the spinner stops turning under reduced motion', () => {
  assert.match(components, /@media \(prefers-reduced-motion: reduce\)\s*\{[^}]*\.spinner\s*\{[^}]*animation:\s*none/);
});
