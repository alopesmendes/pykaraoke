// Which song of the playlist is playing, and what its row shows. No DOM here: the player that
// actually plays (js/ui/youtube-driver.js) is passed in, so this file runs under node --test.
// Driver: { load(videoId, slot), pause(), resume(), stop() }.

import { t } from '../i18n.js';

const ID = /^[\w-]+$/;
// The same hosts as _YOUTUBE_HOSTS in domain/karaoke/rules/playlist_rules.py. Keep them in step.
const YOUTUBE_HOSTS = new Set(['youtube.com', 'www.youtube.com', 'm.youtube.com', 'music.youtube.com']);

// The video id of a YouTube or YouTube Music link: watch?v=, youtu.be/, /shorts/ or /embed/.
// Null for anything else. The server already refuses other links; this only reads the id back out.
export function videoIdFromUrl(url) {
  let parsed;
  try {
    parsed = new URL(url);
  } catch {
    return null;
  }
  const host = parsed.hostname;
  let id = null;
  if (YOUTUBE_HOSTS.has(host)) {
    if (parsed.pathname === '/watch') id = parsed.searchParams.get('v');
    else id = parsed.pathname.match(/^\/(?:shorts|embed)\/([^/]+)/)?.[1] ?? null;
  } else if (host === 'youtu.be') {
    id = parsed.pathname.slice(1).split('/')[0] || null;
  }
  return id && ID.test(id) ? id : null;
}

// The accessible name of a song's play control. state: idle, playing, paused or error.
export function playLabel(state, title) {
  return state === 'playing'
    ? t('playlist.pauseSong', { title })
    : t('playlist.playSong', { title });
}

export function createSongPlayer(driver) {
  let active = null; // { songId, state, message } for the one song that is loaded
  const listeners = new Set();
  const notify = () => listeners.forEach((listener) => listener());

  return {
    // Play a song, or pause and resume the one already playing. A different song replaces the current one.
    press(song, slot) {
      if (active?.songId === song.id && active.state === 'playing') {
        driver.pause();
        active.state = 'paused';
        return notify();
      }
      if (active?.songId === song.id && active.state === 'paused') {
        driver.resume();
        active.state = 'playing';
        return notify();
      }
      if (active) driver.stop();
      const videoId = videoIdFromUrl(song.url);
      if (!videoId) {
        active = { songId: song.id, state: 'error', message: 'playlist.playInvalid' };
        return notify();
      }
      active = { songId: song.id, state: 'playing', message: null };
      driver.load(videoId, slot);
      notify();
    },

    // Called by the driver when the YouTube player changes state: playing, paused or ended.
    onDriverState(state) {
      if (!active) return;
      if (state === 'ended') active.state = 'idle';
      else active.state = state;
      notify();
    },

    // Called by the driver when there is no video to show. `message` is the key of the text for the row.
    onDriverError(message) {
      if (!active) return;
      active = { ...active, state: 'error', message };
      notify();
    },

    stateOf(songId) {
      return active?.songId === songId ? active.state : 'idle';
    },

    messageOf(songId) {
      return active?.songId === songId ? active.message : null;
    },

    activeSongId() {
      return active?.songId ?? null;
    },

    reset() {
      if (active) driver.stop();
      active = null;
      notify();
    },

    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}
