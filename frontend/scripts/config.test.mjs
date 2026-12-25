// Tests for js/config.js: which API each host talks to, and that preview stays off on deployed hosts.
// Run with: npm test (from frontend/).

import test from 'node:test';
import assert from 'node:assert/strict';
import { apiBaseFor, previewEnabled } from '../js/config.js';

const store = () => {
  const data = new Map();
  return { getItem: (k) => data.get(k) ?? null, setItem: (k, v) => data.set(k, v), removeItem: (k) => data.delete(k) };
};

test('API base is the production API on the production static host', () => {
  assert.equal(apiBaseFor('pykaraoke-web.onrender.com'), 'https://pykaraoke-prod.onrender.com');
});

test('API base is the dev API on the dev static host', () => {
  assert.equal(apiBaseFor('pykaraoke-web-dev.onrender.com'), 'https://pykaraoke-dev.onrender.com');
});

test('API base stays http://localhost:8000 on localhost and on any other host', () => {
  assert.equal(apiBaseFor('localhost'), 'http://localhost:8000');
  assert.equal(apiBaseFor('192.168.1.20'), 'http://localhost:8000');
  assert.equal(apiBaseFor(''), 'http://localhost:8000');
});

test('preview is disabled on the production static host, even when asked for', () => {
  const storage = store();
  assert.equal(previewEnabled({ hostname: 'pykaraoke-web.onrender.com', search: '?preview=1', storage }), false);
  assert.equal(storage.getItem('pykaraoke.preview'), null);
});
