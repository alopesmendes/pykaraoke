// Session: the token pair in localStorage. Readable by any script on the page (see frontend/README.md).

import { PREVIEW } from './config.js';

const KEY = 'pykaraoke.tokens';

export function getTokens() {
  const raw = localStorage.getItem(KEY);
  return raw ? JSON.parse(raw) : null;
}

export function setTokens({ access, refresh }) {
  localStorage.setItem(KEY, JSON.stringify({ access, refresh }));
}

export function clearSession() {
  localStorage.removeItem(KEY);
}

export function isSignedIn() {
  return PREVIEW || getTokens() !== null;
}

// The user chose to sign out. Clears the tokens and returns to sign-in.
export function signOut() {
  clearSession();
  if (typeof location !== 'undefined') {
    // Pages in admin/ sit one folder down.
    location.replace(location.pathname.includes('/admin/') ? '../sign-in.html' : 'sign-in.html');
  }
}
