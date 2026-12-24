import test from 'node:test';
import assert from 'node:assert/strict';
import { previewEnabled } from '../js/config.js';
import { previewResponse } from '../js/dev/preview.js';

const store = () => {
  const data = new Map();
  return { getItem: (k) => data.get(k) ?? null, setItem: (k, v) => data.set(k, v), removeItem: (k) => data.delete(k) };
};

test('preview is off unless asked for', () => {
  assert.equal(previewEnabled({ hostname: 'localhost', search: '', storage: store() }), false);
});

test('?preview=1 turns it on and the tab remembers it; ?preview=0 turns it off', () => {
  const storage = store();
  assert.equal(previewEnabled({ hostname: 'localhost', search: '?preview=1', storage }), true);
  assert.equal(previewEnabled({ hostname: 'localhost', search: '', storage }), true);
  assert.equal(previewEnabled({ hostname: 'localhost', search: '?preview=0', storage }), false);
  assert.equal(previewEnabled({ hostname: 'localhost', search: '', storage }), false);
});

test('preview can never be on at a deployed host', () => {
  const storage = store();
  assert.equal(previewEnabled({ hostname: 'pykaraoke-web-dev.onrender.com', search: '?preview=1', storage }), false);
  assert.equal(storage.getItem('pykaraoke.preview'), null);
});

test('sample answers: staff profile, a page of users, a detail, and 404 for the rest', async () => {
  assert.equal((await previewResponse('/api/me/').json()).is_staff, true);
  const page = await previewResponse('/api/admin/participants/?page=3&page_size=20&search=user').json();
  assert.equal(page.count, 45);
  assert.equal(page.results.length, 5);
  const found = await previewResponse('/api/admin/participants/?search=user44').json();
  assert.equal(found.count, 1);
  const detail = await previewResponse(`/api/admin/participants/${found.results[0].id}/`).json();
  assert.equal(detail.events.length, 3);
  assert.equal(previewResponse('/api/admin/participants/nope/').status, 404);
  assert.equal(previewResponse('/api/events/').status, 404);
  assert.equal(previewResponse('/api/admin/participants/x/bans/', 'POST').status, 200);
});

test('on verify.html the caller is not verified, and everywhere else they are', async () => {
  assert.equal((await previewResponse('/api/me/', 'GET', '/verify.html').json()).is_verified, false);
  assert.equal((await previewResponse('/api/me/', 'GET', '/events.html').json()).is_verified, true);
  assert.equal((await previewResponse('/api/me/', 'GET', '/admin/participants.html').json()).is_verified, true);
});

test('sample answers for the verification routes', async () => {
  const status = await previewResponse('/api/me/verification/').json();
  assert.deepEqual(status, { channels: ['email'], expires_at: null, resend_at: null, resends_left: 3 });

  const sent = previewResponse('/api/me/verification/', 'POST');
  assert.equal(sent.status, 202);
  const body = await sent.json();
  assert.ok(Date.parse(body.expires_at) > Date.now());
  assert.ok(Date.parse(body.resend_at) > Date.now());
  assert.equal(body.resends_left, 3);

  const confirmed = previewResponse('/api/me/verification/confirm/', 'POST');
  assert.equal(confirmed.status, 204);
  assert.equal(await confirmed.text(), '');
});
