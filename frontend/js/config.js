// Base URL of the JSON API, chosen by the host serving the frontend. Change it here only.
const API_BY_HOST = {
  'pykaraoke-web-dev.onrender.com': 'https://pykaraoke-dev.onrender.com',
  'pykaraoke-web.onrender.com': 'https://pykaraoke-prod.onrender.com',
};

// Any other host (localhost, a LAN IP) talks to the local backend.
export function apiBaseFor(hostname) {
  return Object.hasOwn(API_BY_HOST, hostname) ? API_BY_HOST[hostname] : 'http://localhost:8000';
}

export const API_BASE = apiBaseFor(globalThis.location?.hostname ?? '');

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
