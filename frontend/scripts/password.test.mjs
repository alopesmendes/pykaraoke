// Tests for js/password.js: the same five rules as the API (domain/karaoke/entities.py).
// Run with: npm test (from frontend/).

import { test } from 'node:test';
import assert from 'node:assert/strict';

const { passwordRules, allRulesMet } = await import('../js/password.js');

test('length is 8 to 128 characters', () => {
  assert.equal(passwordRules('a'.repeat(7)).length, false);
  assert.equal(passwordRules('a'.repeat(8)).length, true);
  assert.equal(passwordRules('a'.repeat(128)).length, true);
  assert.equal(passwordRules('a'.repeat(129)).length, false);
});

test('length counts characters, not UTF-16 units', () => {
  // Each mathematical bold A is two UTF-16 units but one character.
  assert.equal(passwordRules('\u{1D400}'.repeat(8)).length, true);
  assert.equal(passwordRules('\u{1D400}'.repeat(7)).length, false);
});

test('upper and lower case letters are each required', () => {
  assert.equal(passwordRules('abc123!x').upper, false);
  assert.equal(passwordRules('Abc123!x').upper, true);
  assert.equal(passwordRules('ABC123!X').lower, false);
  assert.equal(passwordRules('ABc123!X').lower, true);
});

test('a digit is required', () => {
  assert.equal(passwordRules('Abcdef!x').digit, false);
  assert.equal(passwordRules('Abcdef!1').digit, true);
});

test('a special character is anything that is not a letter or a digit, spaces included', () => {
  assert.equal(passwordRules('Abc12345').special, false);
  assert.equal(passwordRules('Abc1234!').special, true);
  assert.equal(passwordRules('Abc1234 ').special, true);
});

test('allRulesMet is true only when every rule passes', () => {
  assert.equal(allRulesMet('Karaoke-night-1'), true);
  assert.equal(allRulesMet('karaoke-night-1'), false);
  assert.equal(allRulesMet('Karaoke-night'), false);
});
