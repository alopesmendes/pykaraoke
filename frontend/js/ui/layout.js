// What every page starts with: boot, the site header, its tools and the footer.

import { t, currentLang, initLang, setLang } from '../i18n.js';
import { api, ApiError } from '../api.js';
import { isSignedIn, signOut } from '../session.js';
import { icon, applyIcons } from '../icons.js';
import { pageUrl, el, span, toolButton } from './dom.js';
import { initTheme, themeButton } from './theme.js';
import { currentPage, unavailableReason, unavailableUrl, watchSlowRequests } from './feedback.js';

// Kinds that mean the API could not answer: the person goes to the unavailable page, not to a blank screen.
const OUTAGE_KINDS = ['network', 'unavailable', 'server'];

// The profile call. Returns null after a redirect: to the unavailable page when the API cannot answer,
// and to sign-in when the session has ended (api() does that itself).
async function loadMe() {
  try {
    return await api('/api/me/');
  } catch (err) {
    if (!(err instanceof ApiError) || !OUTAGE_KINDS.includes(err.kind)) throw err;
    location.replace(unavailableUrl(unavailableReason(err), currentPage()));
    return null;
  }
}

// Signed-in pages: language, sign-in check, profile, then the site header and footer.
// Returns the profile, or null after a redirect.
export async function boot() {
  initTheme();
  watchSlowRequests();
  await initLang();
  if (!isSignedIn()) {
    location.replace(pageUrl('sign-in.html'));
    return null;
  }
  const me = await loadMe();
  if (!me) return null;
  // The API refuses every other route until the account is verified, so go and verify it.
  if (me.is_verified === false) {
    location.replace(pageUrl('verify.html'));
    return null;
  }
  const site = document.querySelector('.site');
  site.prepend(buildHeader(me));
  site.append(buildFooter());
  applyIcons();
  return me;
}

// The verification page: signed in, not verified yet. A verified account has nothing to do here.
// The header is static markup, as on the public pages. Returns the profile, or null after a redirect.
export async function bootVerify() {
  initTheme();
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
export async function bootPublic() {
  initTheme();
  watchSlowRequests();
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
