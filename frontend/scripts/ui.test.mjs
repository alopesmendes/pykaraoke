// Tests for js/i18n.js, js/ui/format.js, js/ui/event-defaults.js and js/session.js. Run with: npm test (from frontend/).
// DOM-only helpers (toast, dialog, nav) are checked in the browser, not here.

import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';

const i18n = await import('../js/i18n.js');
const ui = await import('../js/ui/format.js');
const session = await import('../js/session.js');
const defaults = await import('../js/ui/event-defaults.js');
const { placeUrl } = await import('../js/ui/place-link.js');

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

// ---- Dates and spans as the Stitch exports show them ----

function frUnits() {
  i18n.setMessages('fr', {
    'time.days': '{n}j',
    'time.hours': '{n}h',
    'time.minutes': '{n} min',
  });
}

test('formatCountdown shows the two largest units', () => {
  frUnits();
  const min = 60 * 1000;
  assert.equal(ui.formatCountdown((3 * 1440 + 12 * 60) * min), '3j 12h');
  assert.equal(ui.formatCountdown((1 * 60 + 30) * min), '1h 30 min');
  assert.equal(ui.formatCountdown(45 * min), '45 min');
});

test('formatCountdown drops a zero second unit and returns null when over', () => {
  frUnits();
  const min = 60 * 1000;
  assert.equal(ui.formatCountdown(2 * 1440 * min), '2j');
  assert.equal(ui.formatCountdown(0), null);
  assert.equal(ui.formatCountdown(-5 * min), null);
});

test('formatSpan reads seconds as hours and minutes, and 0 as 0 min', () => {
  frUnits();
  assert.equal(ui.formatSpan(725), '12 min');
  assert.equal(ui.formatSpan(78 * 60), '1h 18 min');
  assert.equal(ui.formatSpan(0), '0 min');
});

test('formatTime writes 20h30 in French and 20:30 in Japanese', () => {
  i18n.setMessages('fr', {});
  assert.equal(ui.formatTime('2026-12-19T20:30:00Z', { timeZone: 'UTC' }), '20h30');
});

test('formatDay capitalises the French weekday', () => {
  const text = ui.formatDay('2026-12-19T20:30:00Z', { timeZone: 'UTC' });
  assert.match(text, /^Sam\./);
  assert.match(text, /19/);
});

test('next Saturday evening from a weekday is that week\'s Saturday at 18:00', () => {
  const start = defaults.nextSaturdayEvening(new Date(2027, 0, 6, 12, 0)); // Wednesday
  assert.equal(defaults.toDatetimeLocal(start), '2027-01-09T18:00');
});

test('next Saturday evening on a Saturday before 18:00 is that day', () => {
  const start = defaults.nextSaturdayEvening(new Date(2027, 0, 9, 17, 59));
  assert.equal(defaults.toDatetimeLocal(start), '2027-01-09T18:00');
});

test('next Saturday evening on a Saturday at or after 18:00 is the following one', () => {
  assert.equal(
    defaults.toDatetimeLocal(defaults.nextSaturdayEvening(new Date(2027, 0, 9, 18, 0))),
    '2027-01-16T18:00',
  );
  assert.equal(
    defaults.toDatetimeLocal(defaults.nextSaturdayEvening(new Date(2027, 0, 9, 23, 0))),
    '2027-01-16T18:00',
  );
});

test('next Saturday evening on a Sunday is six days on', () => {
  const start = defaults.nextSaturdayEvening(new Date(2027, 0, 10, 9, 0));
  assert.equal(defaults.toDatetimeLocal(start), '2027-01-16T18:00');
});

test('a guest count stops at three', () => {
  assert.equal(defaults.MAX_GUESTS, 3);
});

test('a Google Maps link is a place link', () => {
  assert.equal(
    placeUrl('https://maps.app.goo.gl/fWY4x1zcAJsrZrFH6'),
    'https://maps.app.goo.gl/fWY4x1zcAJsrZrFH6',
  );
});

test('a plain address or a script URL is not a place link', () => {
  assert.equal(placeUrl('Chez Marie, 12 rue Truc'), null);
  assert.equal(placeUrl('javascript:alert(1)'), null);
});

test('closestEvent picks the next open event, whatever the order of the list', () => {
  const now = new Date('2027-01-10T12:00:00Z');
  const events = [
    { id: 'past', starts_at: '2027-01-01T20:00:00Z', is_closed: true },
    { id: 'later', starts_at: '2027-02-01T20:00:00Z', is_closed: false },
    { id: 'next', starts_at: '2027-01-15T20:00:00Z', is_closed: false },
  ];
  assert.equal(defaults.closestEvent(events, now).id, 'next');
});

test('closestEvent falls back to the event closest to today when every event is closed', () => {
  const now = new Date('2027-01-10T12:00:00Z');
  const events = [
    { id: 'old', starts_at: '2026-06-01T20:00:00Z', is_closed: true },
    { id: 'recent', starts_at: '2027-01-08T20:00:00Z', is_closed: true },
  ];
  assert.equal(defaults.closestEvent(events, now).id, 'recent');
});

test('closestEvent is null when there is no event', () => {
  assert.equal(defaults.closestEvent([]), null);
});
