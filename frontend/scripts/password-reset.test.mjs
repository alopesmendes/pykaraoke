// Tests for js/password-reset.js. Run with: npm test (from frontend/).

import { test } from 'node:test';
import assert from 'node:assert/strict';

const { tokenFromHash, resetErrorKey } = await import('../js/password-reset.js');

const TOKEN = 'aB3_dE5-fG7hI9jK1lM2nO4pQ6rS8tU0vW1xY2zA3bC';

test('the token is read from the fragment of a well-formed link', () => {
  assert.equal(tokenFromHash(`#token=${TOKEN}`), TOKEN);
});

test('a missing or empty fragment gives no token', () => {
  assert.equal(tokenFromHash(''), null);
  assert.equal(tokenFromHash('#token='), null);
  assert.equal(tokenFromHash(undefined), null);
});

test('a fragment with another name gives no token', () => {
  assert.equal(tokenFromHash(`#code=${TOKEN}`), null);
  assert.equal(tokenFromHash(`#${TOKEN}`), null);
});

test('a token with characters outside the URL-safe set, or too short, gives no token', () => {
  assert.equal(tokenFromHash('#token=short'), null);
  assert.equal(tokenFromHash('#token=has%20space%20and%20more%20length%20here'), null);
  assert.equal(tokenFromHash(`#token=${TOKEN}&extra=1`), null);
});

test('the two error codes the reset page reads have their own text keys', () => {
  assert.equal(resetErrorKey('invalid_token'), 'reset.invalidLink');
  assert.equal(resetErrorKey('invalid_password'), 'reset.invalidPassword');
});

test('an unknown or missing error code gets no special text', () => {
  assert.equal(resetErrorKey('something_new'), null);
  assert.equal(resetErrorKey(null), null);
});
