// What every page starts with: boot, the site header, its tools and the footer.

import { t, currentLang, initLang, setLang } from '../i18n.js';
import { api, isRefreshing, refreshSettled, wakeServer } from '../api.js';
import { eraseExpired, readSaved } from '../data-cache.js';
import { eraseOldChanges, ownerIsHere, startOutbox } from '../outbox.js';
import { isSignedIn } from '../session.js';
import { icon, applyIcons } from '../icons.js';
import { pageUrl, el, span, toolButton } from './dom.js';
import { initTheme, themeButton } from './theme.js';
import { leaveAccount, mountStrip } from './outbox-strip.js';
import { currentPage, isOutage, unavailableReason, unavailableUrl, watchSlowRequests } from './feedback.js';

// The profile call. Returns null after a redirect: to the unavailable page when the API cannot answer,
// and to sign-in when the session has ended (api() does that itself).
async function loadMe() {
  try {
    return await api('/api/me/');
  } catch (err) {
    if (!isOutage(err)) throw err;
    location.replace(unavailableUrl(unavailableReason(err), currentPage()));
    return null;
  }
}

// The profile saved at the last visit, or null. Admin pages always ask the server who is there.
function savedProfile() {
  if (location.pathname.includes('/admin/')) return null;
  const me = readSaved('/api/me/')?.data;
  return me?.is_verified ? me : null;
}

// True when the API refuses every other route until the account is verified: the person goes and verifies it.
function sentToVerify(me) {
  if (me.is_verified !== false) return false;
  location.replace(pageUrl('verify.html'));
  return true;
}

// The page opened with the saved profile. A failure changes nothing here: the page's own load reports it, and
// api() itself handles a session that ended.
async function checkLiveProfile(saved) {
  try {
    const me = await api('/api/me/');
    if (sentToVerify(me)) return;
    if (me.pseudo === saved.pseudo && me.is_staff === saved.is_staff) return;
    document.querySelector('.site-header').replaceWith(buildHeader(me));
  } catch {
    // Nothing to do, see above.
  }
}

// Saved data can be clicked while the session is being renewed. Leaving then would lose the new tokens, so a link
// waits for them. A new tab leaves this page open, and needs no wait.
async function followLink(event) {
  const link = event.target.closest?.('a[href]');
  const sameTab = event.button === 0 && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey;
  if (!link || link.target === '_blank' || !sameTab || event.defaultPrevented || !isRefreshing()) return;
  event.preventDefault();
  await refreshSettled();
  if (isSignedIn()) location.assign(link.href); // otherwise api() is already on its way to sign-in
}

// Signed-in pages: language, sign-in check, profile, then the site header and footer.
// Returns the profile, or null after a redirect.
export async function boot() {
  initTheme();
  eraseExpired();
  eraseOldChanges();
  watchSlowRequests();
  await initLang();
  if (!isSignedIn()) {
    location.replace(pageUrl('sign-in.html'));
    return null;
  }
  const saved = savedProfile();
  const me = saved ?? (await loadMe());
  if (!me || !ownerIsHere() || sentToVerify(me)) return null;
  const site = document.querySelector('.site');
  site.prepend(buildHeader(me));
  site.append(buildFooter());
  applyIcons();
  mountStrip();
  startOutbox();
  document.addEventListener('click', followLink);
  if (saved) checkLiveProfile(saved);
  return me;
}

// The verification page: signed in, not verified yet. A verified account has nothing to do here.
// The header is static markup, as on the public pages. Returns the profile, or null after a redirect.
export async function bootVerify() {
  initTheme();
  eraseExpired();
  eraseOldChanges();
  watchSlowRequests();
  await initLang();
  if (!isSignedIn()) {
    location.replace(pageUrl('sign-in.html'));
    return null;
  }
  const me = await loadMe();
  if (!me) return null;
  if (me.is_verified !== false) {
    location.replace(pageUrl('events.html'));
    return null;
  }
  document.querySelector('.page-tools')?.append(...headerTools());
  applyIcons();
  return me;
}

// Public pages (sign-in, sign-up): the header is static markup; only the tools are added.
// The server starts waking now, while the person types. The unavailable page runs its own checks instead.
export async function bootPublic({ wake = true } = {}) {
  initTheme();
  eraseExpired();
  eraseOldChanges();
  watchSlowRequests();
  if (wake) wakeServer().catch(() => {}); // the form reports the outage when it is sent
  await initLang();
  document.querySelector('.page-tools')?.append(...headerTools());
  applyIcons();
}

function langButton() {
  const lang = currentLang();
  const next = lang === 'fr' ? 'ja' : 'fr';
  const button = toolButton(t('lang.switch'), icon('translate'), span(lang === 'fr' ? 'FR' : '日本語'));
  button.classList.add('tool--label');
  button.addEventListener('click', async () => {
    await setLang(next);
    await refreshSettled();
    location.reload();
  });
  return button;
}

function headerTools() {
  return [langButton(), themeButton()];
}

function navItems(isStaff) {
  const items = [
    { href: pageUrl('events.html'), key: 'nav.events', icon: 'calendar' },
    { href: pageUrl('history.html'), key: 'nav.history', icon: 'history' },
  ];
  if (isStaff) {
    items.push({ href: pageUrl('admin/events.html'), key: 'nav.admin', icon: 'group' });
    items.push({ href: pageUrl('admin/participants.html'), key: 'nav.adminUsers', icon: 'user' });
  }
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
  signOutItem.addEventListener('click', leaveAccount);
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
  signOutRow.addEventListener('click', leaveAccount);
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
