// Session: the token pair in localStorage. Readable by any script on the page (see frontend/README.md).

import { PREVIEW } from './config.js';
import { eraseAllSaved } from './data-cache.js';

const KEY = 'pykaraoke.tokens';
const ID_KEY = 'pykaraoke.session';

export function getTokens() {
  const raw = localStorage.getItem(KEY);
  return raw ? JSON.parse(raw) : null;
}

export function setTokens({ access, refresh }) {
  localStorage.setItem(KEY, JSON.stringify({ access, refresh }));
}

// Changes at each sign-in, and stays the same when the tokens are renewed. An answer asked for in one session must
// not count for the next one.
export function sessionId() {
  return localStorage.getItem(ID_KEY);
}

// The permanent id of the signed-in account, from the access token, or null. Only to tell accounts apart in this
// browser: the server checks the token itself.
export function accountId() {
  try {
    const payload = getTokens().access.split('.')[1].replaceAll('-', '+').replaceAll('_', '/');
    return JSON.parse(atob(payload)).sub ?? null;
  } catch {
    return null;
  }
}

// A new sign-in. The data saved for the account before must not show for this one.
export function startSession(tokens) {
  eraseAllSaved();
  localStorage.setItem(ID_KEY, `${Date.now()}.${Math.random()}`); // only has to differ, it is not a secret
  setTokens(tokens);
}

export function clearSession() {
  localStorage.removeItem(KEY);
  localStorage.removeItem(ID_KEY);
  eraseAllSaved();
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
