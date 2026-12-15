// Every stylesheet and script an HTML page names must exist, resolved from that page's folder.
// Catches a page in admin/ that points at js/ instead of ../js/. Run with: npm test (from frontend/).

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const pages = [
  ...readdirSync(ROOT).filter((f) => f.endsWith('.html')),
  ...readdirSync(join(ROOT, 'admin')).filter((f) => f.endsWith('.html')).map((f) => `admin/${f}`),
];

for (const page of pages) {
  test(`${page}: every stylesheet and script exists`, () => {
    const html = readFileSync(join(ROOT, page), 'utf8');
    const refs = [...html.matchAll(/<(?:link rel="stylesheet" href|script[^>]* src)="([^"]+)"/g)].map((m) => m[1]);
    assert.ok(refs.some((r) => r.endsWith('.js')), `${page} should load a script`);
    for (const ref of refs) {
      const file = join(ROOT, dirname(page), ref);
      assert.ok(existsSync(file), `${page} points at ${ref}, which does not exist`);
    }
  });
}
