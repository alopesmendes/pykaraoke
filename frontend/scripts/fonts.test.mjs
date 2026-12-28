// The v2 fonts are self-hosted: every face in base.css is a .woff2 under frontend/fonts/, the
// licence files are there, and no stylesheet, page or script asks a font host for anything.
// Run with: npm test (from frontend/).

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const FONTS = join(ROOT, 'fonts');
const base = readFileSync(join(ROOT, 'css/base.css'), 'utf8');

// The faces the spec needs (§1.3). Latin and Latin Extended cover French accents; Japanese uses
// the system fallbacks of the spec. IBM Plex Sans is one variable file per subset (weight axis
// 100 to 700), declared with a weight range, not one file per weight.
const families = [
  { family: 'Plus Jakarta Sans', slug: 'plus-jakarta-sans', weight: '700', file: 'plus-jakarta-sans-700-{s}.woff2' },
  { family: 'IBM Plex Sans', slug: 'ibm-plex-sans', weight: '400 600', file: 'ibm-plex-sans-{s}.woff2' },
  { family: 'IBM Plex Mono', slug: 'ibm-plex-mono', weight: '500', file: 'ibm-plex-mono-500-{s}.woff2' },
];
const subsets = ['latin', 'latin-ext'];
const faces = families.flatMap((f) =>
  subsets.map((s) => ({ ...f, subset: s, file: f.file.replace('{s}', s) })));

test('the spec needs 3 families in 2 subsets, 6 files', () => {
  assert.equal(faces.length, 6);
});

for (const face of faces) {
  test(`${face.file} is present and is a WOFF2 file`, () => {
    const path = join(FONTS, face.file);
    assert.ok(existsSync(path), `${face.file} is missing`);
    assert.ok(statSync(path).size > 1000, `${face.file} is too small`);
    const magic = readFileSync(path).subarray(0, 4).toString('latin1');
    assert.equal(magic, 'wOF2');
  });
}

for (const f of families) {
  test(`the ${f.family} licence file is present and is the SIL Open Font License`, () => {
    const path = join(FONTS, `LICENSE-${f.slug}.txt`);
    assert.ok(existsSync(path), `LICENSE-${f.slug}.txt is missing`);
    const text = readFileSync(path, 'utf8');
    assert.match(text, /SIL OPEN FONT LICENSE Version 1\.1/i);
  });
}

test('base.css declares every face, pointing at its file in frontend/fonts/', () => {
  for (const face of faces) {
    const rule = new RegExp(
      `@font-face\\s*\\{[^}]*font-family:\\s*"${face.family}"[^}]*font-weight:\\s*${face.weight}[^}]*` +
      `url\\("\\.\\./fonts/${face.file}"\\)`,
    );
    assert.match(base, rule, `no @font-face for ${face.family} ${face.weight} ${face.subset}`);
  }
});

test('base.css defines the display, body and mono font roles with the spec fallbacks', () => {
  const japanese = '"Hiragino Sans", "Hiragino Kaku Gothic ProN", "Yu Gothic", "Meiryo", sans-serif';
  assert.match(base, new RegExp(`--font-display:\\s*"Plus Jakarta Sans",\\s*${japanese.replace(/[()]/g, '\\$&')}`));
  assert.match(base, new RegExp(`--font-body:\\s*"IBM Plex Sans",\\s*${japanese.replace(/[()]/g, '\\$&')}`));
  assert.match(base, /--font-mono:\s*"IBM Plex Mono"/);
});

// Every face url in the stylesheet must resolve to a file.
test('every font url in base.css resolves to a file', () => {
  for (const [, url] of base.matchAll(/url\("([^"]+\.woff2)"\)/g)) {
    assert.ok(existsSync(join(ROOT, 'css', url)), `${url} does not exist`);
  }
});

// No page, stylesheet or script may call a font or CDN host. The design exports are not
// deployed and are excluded.
const EXTERNAL = /fonts\.googleapis\.com|fonts\.gstatic\.com|use\.typekit\.net|cdn\.jsdelivr\.net|unpkg\.com|cdnjs\.cloudflare\.com/;

function walk(dir, out = []) {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (['node_modules', 'design', 'fonts', 'scripts'].includes(name)) continue;
    if (statSync(path).isDirectory()) walk(path, out);
    else if (/\.(html|css|js|mjs)$/.test(name)) out.push(path);
  }
  return out;
}

test('no page, stylesheet or script refers to an external font or CDN host', () => {
  const hits = walk(ROOT)
    .filter((p) => EXTERNAL.test(readFileSync(p, 'utf8')))
    .map((p) => relative(ROOT, p));
  assert.deepEqual(hits, []);
});
