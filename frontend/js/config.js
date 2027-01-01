// Base URL of the JSON API, chosen by the host serving the frontend. Change it here only.
const API_BY_HOST = {
  'pykaraoke-web-dev.onrender.com': 'https://pykaraoke-dev.onrender.com',
  'pykaraoke.onrender.com': 'https://pykaraoke-prod.onrender.com',
};

// Any other host (localhost, a LAN IP) talks to the local backend.
export function apiBaseFor(hostname) {
  return Object.hasOwn(API_BY_HOST, hostname) ? API_BY_HOST[hostname] : 'http://localhost:8000';
}

export const API_BASE = apiBaseFor(globalThis.location?.hostname ?? '');

// Request timing, in milliseconds. Sized for a Render free instance, which takes up to about a minute to wake.
// They are proposals, not measurements: time a cold start on dev before changing them.
export const REQUEST_TIMEOUT_MS = 60_000; // a request with no answer by then counts as a network failure
export const WAKING_NOTICE_MS = 4_000; // a request still open after this shows the "waking up" notice
export const RETRY_DELAYS_MS = [1_000, 3_000]; // GET only: silent retries, then the error is shown
export const HEALTH_POLL_MS = [3_000, 6_000]; // the unavailable page: first checks...
export const HEALTH_POLL_EVERY_MS = 10_000; // ...then one check every 10 s...
export const HEALTH_GIVE_UP_MS = 180_000; // ...and no more checks after 3 minutes (the button stays)

// A free instance sleeps after 15 minutes idle. Past this time without an answer, the server is checked first.
export const AWAKE_FOR_MS = 600_000;
export const SAVED_NOTICE_MS = 1_000; // saved data on screen for longer than this shows its date
export const WAKE_GIVE_UP_MS = 90_000; // the longest wait for it to wake, then the outage screens
export const QUEUE_WAIT_MS = 4_000; // a change with no answer by then shows as waiting to be sent
export const QUEUE_RETRY_MS = 60_000; // how often waiting changes are tried again

// Preview mode: open a page with ?preview=1 and it skips sign-in and shows sample data (js/dev/preview.js),
// for an IDE preview with no backend. ?preview=0 turns it off. It is remembered for the tab, and it can never
// be on at a deployed host. The server still checks every real request; this only changes what the page shows.
const PREVIEW_KEY = 'pykaraoke.preview';

export function previewEnabled({ hostname, search, storage }) {
  if (Object.hasOwn(API_BY_HOST, hostname)) return false;
  const asked = new URLSearchParams(search).get('preview');
  if (asked === '1') storage?.setItem(PREVIEW_KEY, '1');
  if (asked === '0') storage?.removeItem(PREVIEW_KEY);
  return storage?.getItem(PREVIEW_KEY) === '1';
}

export const PREVIEW = previewEnabled({
  hostname: globalThis.location?.hostname ?? '',
  search: globalThis.location?.search ?? '',
  storage: globalThis.sessionStorage,
});
