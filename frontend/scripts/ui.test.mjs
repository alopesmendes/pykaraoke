// Tests for js/i18n.js, js/ui.js (pure helpers) and js/session.js. Run with: npm test (from frontend/).
// DOM-only helpers (toast, dialog, nav) are checked in the browser, not here.

import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';

const i18n = await import('../js/i18n.js');
const ui = await import('../js/ui.js');
const session = await import('../js/session.js');

beforeEach(() => {
  const store = new Map();
  globalThis.localStorage = {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
  };
});

test('t() returns the message for the current language', () => {
  i18n.setMessages('fr', { 'nav.events': 'Soirées' });
  i18n.setMessages('ja', { 'nav.events': 'イベント' });
  assert.equal(i18n.t('nav.events'), 'Soirées');
});

test('t() falls back to French, then to the key itself', () => {
  i18n.setMessages('fr', { 'only.fr': 'Seulement FR' });
  assert.equal(i18n.t('only.fr'), 'Seulement FR');
  assert.equal(i18n.t('missing.everywhere'), 'missing.everywhere');
});

test('t() fills {placeholders} and leaves unknown ones alone', () => {
  i18n.setMessages('fr', { 'budget.left': '{n} min restantes, {other}' });
  assert.equal(i18n.t('budget.left', { n: 12 }), '12 min restantes, {other}');
});

test('formatDuration shows m:ss with two digits for seconds', () => {
  assert.equal(ui.formatDuration(225), '3:45');
  assert.equal(ui.formatDuration(59), '0:59');
  assert.equal(ui.formatDuration(3600), '60:00');
});

test('formatDate gives a 24-hour time in the current locale', () => {
  const text = ui.formatDate('2026-12-20T20:30:00Z', { timeZone: 'UTC' });
  assert.match(text, /2026/);
  assert.match(text, /20:30/);
});

test('isSignedIn follows the stored tokens', () => {
  assert.equal(session.isSignedIn(), false);
  session.setTokens({ access: 'a', refresh: 'r' });
  assert.equal(session.isSignedIn(), true);
  session.clearSession();
  assert.equal(session.isSignedIn(), false);
});
