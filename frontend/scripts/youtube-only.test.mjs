import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), 'utf8');

for (const path of ['locales/fr.json', 'locales/ja.json', 'playlist.html', 'js/pages/playlist.js']) {
  test(`${path} does not mention Spotify`, () => {
    assert.doesNotMatch(read(path), /spotify/i);
  });
}

test('the song link label says YouTube in French and Japanese', () => {
  assert.equal(JSON.parse(read('locales/fr.json'))['playlist.url'], 'Lien YouTube');
  assert.equal(JSON.parse(read('locales/ja.json'))['playlist.url'], 'YouTube のリンク');
});
