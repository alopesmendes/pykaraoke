// Tests for js/ui/song-player.js: which song plays, its control state and its row message.
// The YouTube driver is a fake here; the real one (js/ui/youtube-driver.js) runs only in the browser.
// Run with: npm test (from frontend/).

import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

const { createSongPlayer, videoIdFromUrl, playLabel } = await import('../js/ui/song-player.js');
const i18n = await import('../js/i18n.js');

const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), 'utf8');

function fakeDriver() {
  const calls = [];
  return {
    calls,
    load: (videoId, slot) => calls.push(['load', videoId, slot]),
    pause: () => calls.push(['pause']),
    resume: () => calls.push(['resume']),
    stop: () => calls.push(['stop']),
  };
}

const song = (id, url, title = `Chanson ${id}`) => ({ id, url, title });

test('pressing play loads the song\'s video id from its url', () => {
  const driver = fakeDriver();
  const player = createSongPlayer(driver);
  const slot = {};
  player.press(song('s1', 'https://www.youtube.com/watch?v=abc123XYZ_-'), slot);
  assert.deepEqual(driver.calls, [['load', 'abc123XYZ_-', slot]]);
  assert.equal(player.stateOf('s1'), 'playing');
  assert.equal(player.activeSongId(), 's1');
});

test('videoIdFromUrl reads the usual YouTube link shapes and refuses the rest', () => {
  assert.equal(videoIdFromUrl('https://www.youtube.com/watch?v=abc123'), 'abc123');
  assert.equal(videoIdFromUrl('https://m.youtube.com/watch?v=abc123&t=42s'), 'abc123');
  assert.equal(videoIdFromUrl('https://youtu.be/abc123?si=x'), 'abc123');
  assert.equal(videoIdFromUrl('https://music.youtube.com/watch?v=abc123&list=RDAMVMabc123'), 'abc123');
  assert.equal(videoIdFromUrl('https://music.youtube.com/watch?v=abc123'), 'abc123');
  assert.equal(videoIdFromUrl('https://www.youtube.com/shorts/abc123'), 'abc123');
  assert.equal(videoIdFromUrl('https://example.com/watch?v=abc123'), null);
  assert.equal(videoIdFromUrl('not a url'), null);
});

test('starting another song stops the current one', () => {
  const driver = fakeDriver();
  const player = createSongPlayer(driver);
  player.press(song('s1', 'https://youtu.be/one'), {});
  player.press(song('s2', 'https://youtu.be/two'), {});
  assert.deepEqual(driver.calls.map((c) => c[0]), ['load', 'stop', 'load']);
  assert.equal(driver.calls[2][1], 'two');
  assert.equal(player.stateOf('s1'), 'idle');
  assert.equal(player.stateOf('s2'), 'playing');
});

test('the control reflects playing and paused with a French and Japanese accessible name', async () => {
  i18n.setMessages('fr', JSON.parse(read('locales/fr.json')));
  i18n.setMessages('ja', JSON.parse(read('locales/ja.json')));
  const driver = fakeDriver();
  const player = createSongPlayer(driver);
  const s = song('s1', 'https://youtu.be/one', 'Ma chanson');

  player.press(s, {});
  assert.equal(playLabel(player.stateOf('s1'), s.title), 'Mettre en pause Ma chanson');

  player.press(s, {});
  assert.deepEqual(driver.calls.at(-1), ['pause']);
  assert.equal(player.stateOf('s1'), 'paused');
  assert.equal(playLabel(player.stateOf('s1'), s.title), 'Écouter Ma chanson');

  player.press(s, {});
  assert.deepEqual(driver.calls.at(-1), ['resume']);
  player.onDriverState('ended');
  assert.equal(player.stateOf('s1'), 'idle');

  await i18n.loadLang('ja');
  player.onDriverState('playing');
  assert.equal(playLabel(player.stateOf('s1'), s.title), 'Ma chanson を一時停止');
  player.onDriverState('paused');
  assert.equal(playLabel(player.stateOf('s1'), s.title), 'Ma chanson を再生');
  await i18n.loadLang('fr');
});

test('a player error shows a message on the song\'s row', () => {
  i18n.setMessages('fr', JSON.parse(read('locales/fr.json')));
  const driver = fakeDriver();
  const player = createSongPlayer(driver);

  player.press(song('s1', 'https://youtu.be/gone'), {});
  player.onDriverError('playlist.playFailed');
  assert.equal(player.stateOf('s1'), 'error');
  assert.equal(i18n.t(player.messageOf('s1')), 'Cette vidéo ne peut pas être lue ici (supprimée, privée ou lecture désactivée).');

  player.press(song('s2', 'https://example.com/not-youtube'), {});
  assert.equal(player.stateOf('s2'), 'error');
  assert.equal(i18n.t(player.messageOf('s2')), 'Ce lien ne correspond pas à une vidéo YouTube.');
  assert.equal(driver.calls.filter((c) => c[0] === 'load').length, 1, 'an invalid link never reaches the driver');
});

test('reset stops the player and forgets the song', () => {
  const driver = fakeDriver();
  const player = createSongPlayer(driver);
  player.press(song('s1', 'https://youtu.be/one'), {});
  player.reset();
  assert.deepEqual(driver.calls.at(-1), ['stop']);
  assert.equal(player.activeSongId(), null);
  assert.equal(player.stateOf('s1'), 'idle');
});
