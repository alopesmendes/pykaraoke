// Shared UI helpers: boot, site header and footer, tools, toasts, the native <dialog> helper, dates and durations.
// Text is always written with textContent, so user data never becomes markup.

import { t, localeTag, currentLang, initLang, setLang } from './i18n.js';
import { api, ApiError } from './api.js';
import { isSignedIn, signOut } from './session.js';
import { icon, applyIcons } from './icons.js';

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

// Signed-in pages: language, sign-in check, profile, then the site header and footer.
// Returns the profile, or null after a redirect.
export async function boot() {
  initTheme();
  await initLang();
  if (!isSignedIn()) {
    location.replace(pageUrl('sign-in.html'));
    return null;
  }
  const me = await api('/api/me/');
  const site = document.querySelector('.site');
  site.prepend(buildHeader(me));
  site.append(buildFooter());
  applyIcons();
  return me;
}

// Public pages (sign-in, sign-up): the header is static markup; only the tools are added.
export async function bootPublic() {
  initTheme();
  await initLang();
  document.querySelector('.page-tools')?.append(...headerTools());
  applyIcons();
}

// ---- Small DOM helper: an element with a class and children ----

export function el(tag, className, ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.append(...children);
  return node;
}

export function span(text) {
  const node = document.createElement('span');
  node.textContent = text;
  return node;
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

// ---- Header tools: language (shows the current one) and theme (shows what a click gives) ----

function toolButton(label, ...children) {
  const button = el('button', 'tool', ...children);
  button.type = 'button';
  button.setAttribute('aria-label', label);
  return button;
}

function langButton() {
  const lang = currentLang();
  const next = lang === 'fr' ? 'ja' : 'fr';
  const button = toolButton(t('lang.switch'), icon('translate'), span(lang === 'fr' ? 'FR' : '日本語'));
  button.classList.add('tool--label');
  button.addEventListener('click', async () => {
    await setLang(next);
    location.reload();
  });
  return button;
}

function themeButton() {
  const button = toolButton(t('theme.toggle'));
  const draw = () => button.replaceChildren(icon(currentTheme() === 'dark' ? 'sun' : 'moon'));
  draw();
  button.addEventListener('click', () => {
    const next = currentTheme() === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    localStorage.setItem(THEME_KEY, next);
    draw();
  });
  return button;
}

function headerTools() {
  return [langButton(), themeButton()];
}

// ---- Site header: brand, pill navigation, tools, account menu. A drawer replaces the nav on phones ----

function navItems(isStaff) {
  const items = [
    { href: pageUrl('events.html'), key: 'nav.events', icon: 'calendar' },
    { href: pageUrl('history.html'), key: 'nav.history', icon: 'history' },
  ];
  if (isStaff) items.push({ href: pageUrl('admin/events.html'), key: 'nav.admin', icon: 'group' });
  return items;
}

function pill(item) {
  const link = el('a', 'pill', icon(item.icon), span(t(item.key)));
  link.href = item.href;
  if (new URL(item.href, location.href).pathname === location.pathname) {
    link.setAttribute('aria-current', 'page');
  }
  return link;
}

function brandLink() {
  const link = el('a', 'brand', el('span', 'brand__mark', icon('mic')), span('pykaraoke'));
  link.href = pageUrl('events.html');
  return link;
}

function roleLabel(me) {
  return t(me.is_staff ? 'account.staff' : 'account.participant');
}

function accountMenu(me) {
  const trigger = el('button', 'account__button', icon('user'), span(`@${me.pseudo}`), icon('chevron-down'));
  trigger.type = 'button';
  trigger.setAttribute('aria-haspopup', 'menu');
  trigger.setAttribute('aria-expanded', 'false');
  const signOutItem = el('button', 'account__item', icon('logout'), span(t('account.signOut')));
  signOutItem.type = 'button';
  signOutItem.setAttribute('role', 'menuitem');
  signOutItem.addEventListener('click', signOut);
  const menu = el(
    'div',
    'account__menu',
    el('div', 'account__who', el('strong', '', `@${me.pseudo}`), span(roleLabel(me))),
    signOutItem,
  );
  menu.setAttribute('role', 'menu');
  menu.hidden = true;
  const close = () => {
    menu.hidden = true;
    trigger.setAttribute('aria-expanded', 'false');
  };
  trigger.addEventListener('click', (event) => {
    event.stopPropagation();
    menu.hidden = !menu.hidden;
    trigger.setAttribute('aria-expanded', String(!menu.hidden));
  });
  document.addEventListener('click', close);
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') close();
  });
  return el('div', 'account', trigger, menu);
}

function buildHeader(me) {
  const items = navItems(me.is_staff);
  const nav = el('nav', 'site-nav', ...items.map(pill));
  nav.setAttribute('aria-label', t('nav.label'));

  const signOutRow = el('button', 'pill pill--danger', icon('logout'), span(t('account.signOut')));
  signOutRow.type = 'button';
  signOutRow.addEventListener('click', signOut);
  const drawer = el(
    'nav',
    'drawer',
    ...items.map(pill),
    el('div', 'drawer__account', el('strong', '', `@${me.pseudo}`), signOutRow),
  );
  drawer.id = 'site-drawer';
  drawer.setAttribute('aria-label', t('nav.label'));
  drawer.hidden = true;

  const toggle = toolButton(t('menu.open'), icon('menu'));
  toggle.classList.add('menu-toggle');
  toggle.setAttribute('aria-controls', 'site-drawer');
  toggle.setAttribute('aria-expanded', 'false');
  toggle.addEventListener('click', () => {
    drawer.hidden = !drawer.hidden;
    toggle.setAttribute('aria-expanded', String(!drawer.hidden));
    toggle.setAttribute('aria-label', t(drawer.hidden ? 'menu.open' : 'menu.close'));
    toggle.replaceChildren(icon(drawer.hidden ? 'menu' : 'close'));
  });

  const bar = el(
    'div',
    'site-header__bar',
    el('div', 'site-header__start', brandLink(), nav),
    el('div', 'site-header__end', ...headerTools(), accountMenu(me), toggle),
  );
  return el('header', 'site-header', bar, drawer);
}

function buildFooter() {
  const links = el('div', 'site-footer__links');
  for (const item of navItems(false)) {
    const link = el('a', '', t(item.key));
    link.href = item.href;
    links.append(link);
  }
  return el('footer', 'site-footer', el('div', 'site-footer__bar', el('p', '', t('footer.tagline')), links));
}

// ---- Status chips: icon and text, never colour alone ----

const CHIP_ICON = { accepted: 'check-circle', waiting: 'clock', refused: 'cancel', none: 'circle' };

// state: accepted, waiting, refused or none (not signed up).
export function placementChip(state) {
  return statusChip(state, CHIP_ICON[state], t(`placement.${state}`));
}

// Any status pill: a state (sets the colour), an icon name and the text.
export function statusChip(state, iconName, text) {
  const chip = el('span', 'chip-status', icon(iconName), span(text));
  chip.dataset.state = state;
  return chip;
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

// The exports write a day as "Ven. 19 déc." and a time as "20h30" in French.
export function formatDay(value, options = {}) {
  const text = new Intl.DateTimeFormat(localeTag(), {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    ...options,
  }).format(new Date(value));
  return text.charAt(0).toLocaleUpperCase(localeTag()) + text.slice(1);
}

export function formatTime(value, options = {}) {
  const text = new Intl.DateTimeFormat(localeTag(), {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
    ...options,
  }).format(new Date(value));
  return currentLang() === 'fr' ? text.replace(':', 'h') : text;
}

// "18 déc. · 20h30": a short date and a time, for deadlines.
export function formatShortDateTime(value, options = {}) {
  const day = new Intl.DateTimeFormat(localeTag(), { day: 'numeric', month: 'short', ...options }).format(new Date(value));
  return `${day} · ${formatTime(value, options)}`;
}

// Time left as its two largest units: "3j 12h", "1h 30 min", "45 min". null once it is over.
export function formatCountdown(ms) {
  if (ms <= 0) return null;
  const minutes = Math.floor(ms / 60000);
  const days = Math.floor(minutes / 1440);
  const hours = Math.floor((minutes % 1440) / 60);
  const rest = minutes % 60;
  let parts;
  if (days > 0) parts = [['days', days], ['hours', hours]];
  else if (hours > 0) parts = [['hours', hours], ['minutes', rest]];
  else parts = [['minutes', rest]];
  return parts
    .filter(([, n], i) => i === 0 || n > 0)
    .map(([unit, n]) => t(`time.${unit}`, { n }))
    .join(' ');
}

// A length in seconds as hours and minutes: "12 min", "1h 18 min".
export function formatSpan(seconds) {
  return formatCountdown(seconds * 1000) ?? t('time.minutes', { n: 0 });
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

// A pill button with a label, an optional icon name and a click handler.
export function actionButton(label, variant, onClick, iconName) {
  const button = el('button', `button ${variant}`);
  button.type = 'button';
  if (iconName) button.append(icon(iconName));
  button.append(span(label));
  button.addEventListener('click', onClick);
  return button;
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
