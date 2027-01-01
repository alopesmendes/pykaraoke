// The last known answers of the API, kept in localStorage so a page can show them while the server wakes up.
//
// Only the reads listed in SAVED_PATHS are kept: what a participant sees on their own pages. Never an admin
// route (it returns full names), and the profile is kept without its full name. See docs/SECURITY.md.

import { PREVIEW } from './config.js';

const PREFIX = 'pykaraoke.saved:';
const DAY_MS = 24 * 60 * 60 * 1000;
export const SAVED_MAX_AGE_MS = 7 * DAY_MS; // as long as the refresh token

const PROFILE = '/api/me/';
const PROFILE_FIELDS = ['pseudo', 'role', 'is_staff', 'is_verified']; // the full name stays out
const MY_EVENTS = '/api/me/participations/';
const EVENTS = '/api/events/';
const SAVED_PATHS = [
  /^\/api\/me\/$/,
  /^\/api\/me\/participations\/$/,
  /^\/api\/events\/$/,
  /^\/api\/events\/[\w-]+\/$/,
  /^\/api\/events\/[\w-]+\/participation\/$/,
  /^\/api\/events\/[\w-]+\/playlist\/$/,
  /^\/api\/events\/[\w-]+\/playlist\/budget\/$/,
];

const withoutQuery = (path) => path.split('?')[0];

function savedKeys() {
  const keys = Array.from({ length: localStorage.length }, (_, i) => localStorage.key(i));
  return keys.filter((key) => key.startsWith(PREFIX));
}

function parse(raw) {
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

// An entry dated in the future was saved before the clock moved back: its age is unknown.
function isFresh(entry, now) {
  return entry !== null && entry.savedAt <= now && now - entry.savedAt < SAVED_MAX_AGE_MS;
}

function onlyProfileFields(profile) {
  return Object.fromEntries(Object.entries(profile).filter(([name]) => PROFILE_FIELDS.includes(name)));
}

// Keeps the answer of a read, when it is one of the listed paths.
export function saveAnswer(path, data, now = Date.now()) {
  if (PREVIEW || !SAVED_PATHS.some((pattern) => pattern.test(withoutQuery(path)))) return;
  const kept = withoutQuery(path) === PROFILE ? onlyProfileFields(data) : data;
  try {
    localStorage.setItem(PREFIX + path, JSON.stringify({ savedAt: now, data: kept }));
  } catch {
    // Storage is full or blocked: the page works without saved data.
  }
}

// Returns { savedAt, data }, or null when nothing usable is saved.
export function readSaved(path, now = Date.now()) {
  if (PREVIEW) return null;
  const key = PREFIX + path;
  const entry = parse(localStorage.getItem(key));
  if (isFresh(entry, now)) return entry;
  localStorage.removeItem(key);
  return null;
}

// Erases one read and everything under it: the playlist takes its pages and its budget with it.
export function eraseSaved(path) {
  const start = PREFIX + withoutQuery(path);
  savedKeys().filter((key) => key.startsWith(start)).forEach((key) => localStorage.removeItem(key));
}

export function eraseAllSaved() {
  savedKeys().forEach((key) => localStorage.removeItem(key));
}

// Every page calls this: it also clears pages that nobody opens again.
export function eraseExpired(now = Date.now()) {
  savedKeys()
    .filter((key) => !isFresh(parse(localStorage.getItem(key)), now))
    .forEach((key) => localStorage.removeItem(key));
}

// A change makes some saved reads wrong: a sign-up moves the seats and the lists, a song moves the playlist.
export function eraseAfterWrite(path) {
  const participation = path.match(/^(\/api\/events\/[^/]+\/)participation\/$/);
  if (participation) {
    eraseSaved(participation[1]);
    localStorage.removeItem(PREFIX + EVENTS);
    localStorage.removeItem(PREFIX + MY_EVENTS);
  }
  const song = path.match(/^(\/api\/events\/[^/]+\/playlist\/)([^/]+\/)?$/);
  if (song) eraseSaved(song[1]);
}
