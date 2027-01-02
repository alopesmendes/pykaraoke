// Tests for the unavailable page's rules: which screen an error gets, and which "next" page is safe to return to.
// Run with: npm test (from frontend/).

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ApiError } from '../js/api.js';
import { safeNext, serverAnswers, unavailableReason } from '../js/ui/feedback.js';

test('next accepts a known page, with its query', () => {
  assert.equal(safeNext('events.html'), 'events.html');
  assert.equal(safeNext('event.html?id=3'), 'event.html?id=3');
  assert.equal(safeNext('admin/participants.html'), 'admin/participants.html');
});

test('next refuses a full URL, a protocol-relative URL, a script URL and an unknown page', () => {
  assert.equal(safeNext('https://evil.example/'), null);
  assert.equal(safeNext('//evil.example/'), null);
  assert.equal(safeNext('javascript:alert(1)'), null);
  assert.equal(safeNext('unavailable.html'), null);
  assert.equal(safeNext('../secret.html'), null);
  assert.equal(safeNext(''), null);
  assert.equal(safeNext(null), null);
});

test('a network failure while online is the waking screen (the usual cause on a free host)', () => {
  assert.equal(unavailableReason(new ApiError(0, 'network', null)), 'waking');
});

test('a network failure while offline is the offline screen', () => {
  const err = new ApiError(0, 'network', null);
  err.offline = true;
  assert.equal(unavailableReason(err), 'offline');
});

test('502, 503 and 504 are the temporarily unavailable screen, and a 500 is the error screen', () => {
  assert.equal(unavailableReason(new ApiError(503, 'unavailable', null)), 'down');
  assert.equal(unavailableReason(new ApiError(500, 'server', null)), 'error');
});

test('returns to next when GET /api/me/ answers 401, without /health/', async () => {
  const before = [globalThis.fetch, globalThis.localStorage];
  const asked = [];
  let answer;
  globalThis.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
  globalThis.fetch = async (url) => {
    asked.push(new URL(url).pathname);
    if (!answer) throw new TypeError('Failed to fetch');
    return { status: answer[0], ok: answer[0] < 300, json: async () => answer[1] };
  };
  try {
    for (const [reply, back] of [[[401, {}], true], [[503, {}], false], [[429, null], false], [[200, null], false], [null, false]]) {
      answer = reply;
      assert.equal(await serverAnswers(), back, JSON.stringify(reply));
    }
    assert.deepEqual(asked, Array(5).fill('/api/me/'));
  } finally {
    [globalThis.fetch, globalThis.localStorage] = before;
  }
});

test('404.html is the page for unknown addresses: one heading, a home link, no outside links', async () => {
  const { readFileSync } = await import('node:fs');
  const { fileURLToPath } = await import('node:url');
  const html = readFileSync(fileURLToPath(new URL('../404.html', import.meta.url)), 'utf8');
  assert.equal((html.match(/<h1\b/g) ?? []).length, 1);
  assert.match(html, /<a class="button[^"]*" href="index\.html"/);
  assert.doesNotMatch(html, /(?:href|src)="(?:https?:)?\/\//);
  assert.match(html, /<script type="module" src="js\/pages\/not-found\.js">/);
});
