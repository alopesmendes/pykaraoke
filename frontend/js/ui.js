// Shared UI helpers: boot, nav, language switch, toasts, the native <dialog> helper, dates and durations.
// Text is always written with textContent, so user data never becomes markup.

import { t, localeTag, currentLang, initLang, setLang } from './i18n.js';
import { api, ApiError } from './api.js';
import { isSignedIn } from './session.js';

// ---- Paths: pages in admin/ sit one folder down ----

export function pageUrl(name) {
  const inAdmin = typeof location !== 'undefined' && location.pathname.includes('/admin/');
  return (inAdmin ? '../' : '') + name;
}

export function queryParam(name) {
  return new URLSearchParams(location.search).get(name);
}

export function showMessage(el, text) {
  el.textContent = text ?? '';
  el.hidden = !text;
}

// ---- Boot: every page starts here ----

// Signed-in pages: language, sign-in check, profile, nav. Returns the profile, or null after a redirect.
export async function boot({ nav = true } = {}) {
  initTheme();
  await initLang();
  if (!isSignedIn()) {
    location.replace(pageUrl('sign-in.html'));
    return null;
  }
  const me = await api('/api/me/');
  if (nav) mountNav(me.is_staff);
  mountTools(pageTools());
  return me;
}

// Public pages (sign-in, sign-up): language and theme, in the header when there is one.
export async function bootPublic() {
  initTheme();
  await initLang();
  mountTools(pageTools());
}

function pageTools() {
  return document.querySelector('.page-tools') ?? document.querySelector('.app-main');
}

// ---- Theme: the saved choice wins; otherwise the system setting applies (see tokens.css) ----

const THEME_KEY = 'pykaraoke.theme';

export function initTheme() {
  const saved = localStorage.getItem(THEME_KEY);
  if (saved) document.documentElement.dataset.theme = saved;
}

function currentTheme() {
  const set = document.documentElement.dataset.theme;
  if (set) return set;
  const dark = globalThis.matchMedia?.('(prefers-color-scheme: dark)')?.matches;
  return dark ? 'dark' : 'light';
}

function mountThemeToggle(parent) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'button button--tonal';
  button.textContent = t('theme.dark');
  button.setAttribute('aria-pressed', String(currentTheme() === 'dark'));
  button.addEventListener('click', () => {
    const next = currentTheme() === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    localStorage.setItem(THEME_KEY, next);
    button.setAttribute('aria-pressed', String(next === 'dark'));
  });
  parent.append(button);
}

function mountTools(parent) {
  mountLangSwitch(parent);
  mountThemeToggle(parent);
}

// ---- Dates and durations ----

// Dates in the current locale, 24-hour clock. Pass { timeZone } to override the browser's zone.
export function formatDate(value, options = {}) {
  return new Intl.DateTimeFormat(localeTag(), {
    dateStyle: 'medium',
    timeStyle: 'short',
    hour12: false,
    ...options,
  }).format(new Date(value));
}

// Song lengths and budgets: m:ss with tabular digits (see .duration in components.css).
export function formatDuration(seconds) {
  const minutes = Math.floor(seconds / 60);
  const rest = String(seconds % 60).padStart(2, '0');
  return `${minutes}:${rest}`;
}

// ---- Errors shown to the user ----

// Maps an ApiError kind to a translated message. Unknown kinds use the generic one.
export function errorMessage(err) {
  const kind = err instanceof ApiError ? err.kind : 'server';
  return t(`error.${kind}`);
}

// Admin pages never say 401 or 403. Any refusal there reads as "Page introuvable".
export function adminErrorMessage(err) {
  if (err instanceof ApiError && [401, 403, 404].includes(err.status)) {
    return t('admin.notFound');
  }
  return errorMessage(err);
}

// Admin pages: a non-staff visitor sees "Page introuvable", then goes to events.html.
// Returns true when the page must stop.
export function refuseNonStaff(profile) {
  if (profile.is_staff) return false;
  showMessage(document.getElementById('not-found'), t('admin.notFound'));
  setTimeout(() => location.replace(pageUrl('events.html')), 2000);
  return true;
}

// ---- Navigation: one bar on mobile, a side rail from 48rem (see base.css) ----

// items: [{ href: 'events.html', key: 'nav.events' }, ...]
export function buildNav(items) {
  const nav = document.createElement('nav');
  nav.className = 'app-nav';
  nav.setAttribute('aria-label', t('nav.label'));
  for (const item of items) {
    const link = document.createElement('a');
    link.className = 'button button--text';
    link.href = item.href;
    link.textContent = t(item.key);
    if (new URL(item.href, location.href).pathname === location.pathname) {
      link.setAttribute('aria-current', 'page');
    }
    nav.append(link);
  }
  return nav;
}

function mountNav(isStaff) {
  const items = [
    { href: pageUrl('events.html'), key: 'nav.events' },
    { href: pageUrl('history.html'), key: 'nav.history' },
  ];
  if (isStaff) items.push({ href: pageUrl('admin/events.html'), key: 'nav.admin' });
  document.querySelector('.app').prepend(buildNav(items));
}

// ---- Language switch: shows the other language by its own name, then reloads the page ----

const OTHER_LANG = {
  fr: { lang: 'ja', label: '日本語' },
  ja: { lang: 'fr', label: 'Français' },
};

function mountLangSwitch(parent) {
  const other = OTHER_LANG[currentLang()];
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'button button--tonal';
  button.lang = other.lang;
  button.textContent = other.label;
  button.addEventListener('click', async () => {
    await setLang(other.lang);
    location.reload();
  });
  parent.prepend(button);
}

// A plain button with a label and a click handler.
export function actionButton(label, variant, onClick) {
  const el = document.createElement('button');
  el.type = 'button';
  el.className = `button ${variant}`;
  el.textContent = label;
  el.addEventListener('click', onClick);
  return el;
}

// ---- Toasts: text goes into an aria-live region, so screen readers announce it ----

function toastRegion() {
  let region = document.querySelector('.toast-region');
  if (!region) {
    region = document.createElement('div');
    region.className = 'toast-region';
    region.setAttribute('aria-live', 'polite');
    document.body.append(region);
  }
  return region;
}

export function toast(message, { level = 'info', timeout = 4000 } = {}) {
  const el = document.createElement('div');
  el.className = 'toast';
  el.dataset.level = level;
  el.textContent = message;
  toastRegion().append(el);
  setTimeout(() => el.remove(), timeout);
}

// ---- Native <dialog>: focus goes back to the element that opened it ----

// Opens a modal dialog. Resolves with dialog.returnValue when it closes.
export function openDialog(dialog) {
  const opener = document.activeElement;
  return new Promise((resolve) => {
    dialog.addEventListener(
      'close',
      () => {
        opener?.focus?.();
        resolve(dialog.returnValue);
      },
      { once: true },
    );
    dialog.showModal();
  });
}
