// Tests for js/verification.js. Run with: npm test (from frontend/).

import { test } from 'node:test';
import assert from 'node:assert/strict';

const { errorKey, secondsUntil, hasLiveCode, resendState, isCodeShape } = await import('../js/verification.js');

const NOW = Date.parse('2027-01-01T12:00:00Z');
const at = (seconds) => new Date(NOW + seconds * 1000).toISOString();

test('every error code the API sends has its own text key', () => {
  for (const code of [
    'invalid_contact', 'invalid_code', 'too_many_codes', 'no_resend_left', 'code_not_sent', 'channel_unavailable',
  ]) {
    assert.match(errorKey({ code }), /^verify\.error\./, code);
  }
});

test('an unknown or missing error code gets no special text', () => {
  assert.equal(errorKey({ code: 'something_new' }), null);
  assert.equal(errorKey({ code: null }), null);
  assert.equal(errorKey(undefined), null);
});

test('secondsUntil rounds up and never goes below zero', () => {
  assert.equal(secondsUntil(at(59.2), NOW), 60);
  assert.equal(secondsUntil(at(1), NOW), 1);
  assert.equal(secondsUntil(at(0), NOW), 0);
  assert.equal(secondsUntil(at(-30), NOW), 0);
});

test('secondsUntil treats a missing date as already past', () => {
  assert.equal(secondsUntil(null, NOW), 0);
  assert.equal(secondsUntil(undefined, NOW), 0);
});

test('a code is live only while its expiry is in the future', () => {
  assert.equal(hasLiveCode({ expires_at: at(600) }, NOW), true);
  assert.equal(hasLiveCode({ expires_at: at(0) }, NOW), false);
  assert.equal(hasLiveCode({ expires_at: null }, NOW), false);
});

test('the resend button waits for resend_at, then is ready', () => {
  assert.deepEqual(resendState({ resends_left: 3, resend_at: at(42) }, NOW), { visible: true, wait: 42 });
  assert.deepEqual(resendState({ resends_left: 3, resend_at: at(-1) }, NOW), { visible: true, wait: 0 });
  assert.deepEqual(resendState({ resends_left: 2, resend_at: null }, NOW), { visible: true, wait: 0 });
});

test('with no re-send left the resend button is hidden', () => {
  assert.equal(resendState({ resends_left: 0, resend_at: at(-1) }, NOW).visible, false);
});

test('only six digits enable the confirm button', () => {
  assert.equal(isCodeShape('123456'), true);
  for (const text of ['12345', '1234567', 'abcdef', '12 456', '']) {
    assert.equal(isCodeShape(text), false, JSON.stringify(text));
  }
});
