// Admin: a row of count cards, then every user a page at a time, with a search, a role and a status filter for one event.
// The server filters and counts; this page only asks and shows.
import { api } from '../api.js';
import { boot } from '../ui/layout.js';
import { refuseNonStaff, adminErrorMessage, showMessage, showOutagePanel } from '../ui/feedback.js';
import { el, statusChip } from '../ui/dom.js';
import { icon } from '../icons.js';
import { formatDate } from '../ui/format.js';
import { closestEvent } from '../ui/event-defaults.js';
import { t } from '../i18n.js';
import { createPendingResets } from './admin-reset-requests.js';

const PAGE_SIZE = 20;
const STATUSES = [
  ['', 'admin.statusAll'],
  ['going', 'admin.statusGoing'],
  ['not_going', 'admin.statusNotGoing'],
  ['waiting', 'admin.statusWaiting'],
  ['banned_from_event', 'admin.statusBannedFromEvent'],
  ['globally_banned', 'admin.statusGloballyBanned'],
  ['unverified', 'admin.statusUnverified'],
  ['pending_reset', 'admin.statusPendingReset'],
];

// The role filter: everyone, or one of the three roles the API knows.
const ROLES = [
  ['', 'admin.roleAll'],
  ['participant', 'role.participant'],
  ['admin', 'role.admin'],
  ['guest', 'role.guest'],
];

const error = document.getElementById('error');
const form = document.getElementById('filters');
const roleSelect = document.getElementById('role');
const statusSelect = document.getElementById('status');
const eventSelect = document.getElementById('event');
let page = 1;
// The status filter's pending option: the reset requests, not the users.
const PENDING = 'pending_reset';
const pendingView = createPendingResets({
  wrap: document.getElementById('pending-wrap'),
  rows: document.getElementById('pending-rows'),
  empty: document.getElementById('pending-empty'),
  title: document.getElementById('users-title'),
  error,
  retry: () => load(),
});

function cell(content, className) {
  const td = document.createElement('td');
  td.append(content);
  if (className) td.className = className;
  return td;
}

// How one user stands in the chosen event: a chip state, an icon and the text key.
const EVENT_CHIPS = {
  going: ['accepted', 'check-circle', 'intent.going'],
  waiting: ['waiting', 'clock', 'placement.waiting'],
  not_going: ['none', 'user-x', 'intent.not_going'],
  refused: ['refused', 'cancel', 'placement.refused'],
  banned: ['refused', 'block', 'admin.bannedFromThisEvent'],
  not_signed_up: ['none', 'circle', 'placement.none'],
};

// A site-wide ban first, then an account no one has verified yet, then the status for the chosen event,
// else a plain "active".
function statusChipFor(user) {
  if (user.is_globally_banned) return statusChip('refused', 'cancel', t('admin.bannedGlobally'));
  if (!user.is_verified) return statusChip('waiting', 'clock', t('admin.unverified'));
  const chip = EVENT_CHIPS[user.event_status];
  if (chip) return statusChip(chip[0], chip[1], t(chip[2]));
  return statusChip('accepted', 'check-circle', t('admin.statusActive'));
}

// A small tag with the role's name. The colours are in components.css, keyed by `data-role`.
function roleBadge(role) {
  const badge = el('span', 'role-badge', t(`role.${role}`));
  badge.dataset.role = role;
  return badge;
}

function row(user) {
  const tr = document.createElement('tr');
  const url = `participant.html?id=${encodeURIComponent(user.id)}`;
  // The pseudo is a real link (keyboard, screen reader); a click anywhere else on the row follows it too.
  const link = el('a', 'cell-strong', user.pseudo);
  link.href = url;
  const status = statusChipFor(user);
  tr.className = 'row-link';
  tr.addEventListener('click', (event) => {
    if (!event.target.closest('a')) location.assign(url);
  });
  tr.append(
    cell(link),
    cell(user.fullname),
    cell(roleBadge(user.role)),
    cell(String(user.karaoke_count), 'counter col-end'),
    cell(formatDate(user.created_at)),
    cell(status),
  );
  return tr;
}

function query() {
  const params = new URLSearchParams({ page, page_size: PAGE_SIZE });
  const search = document.getElementById('search').value.trim();
  if (search) params.set('search', search);
  if (roleSelect.value) params.set('role', roleSelect.value);
  if (statusSelect.value) params.set('status', statusSelect.value);
  if (eventSelect.value) params.set('event_id', eventSelect.value);
  return params;
}

// The pending view replaces the table, the pager and the two filters that do not apply to requests.
function showPendingView(pending) {
  document.querySelector('.filters__search').hidden = pending;
  document.querySelector('.filters__event').hidden = pending;
  document.querySelector('.filters__role').hidden = pending;
  document.getElementById('pager').hidden = pending;
  document.getElementById('table-wrap').hidden = pending;
  if (!pending) {
    document.getElementById('pending-wrap').hidden = true;
    document.getElementById('pending-empty').hidden = true;
  }
}

// The notice above the filters: how many reset requests wait, and a button to open them. It stays hidden when
// none wait, and while the pending view is open. It is optional, so a failed count just leaves it hidden.
async function updateResetNotice() {
  const notice = document.getElementById('reset-notice');
  notice.hidden = true;
  if (statusSelect.value === PENDING) return;
  try {
    const requests = await api('/api/admin/password-reset-requests/');
    if (requests.length === 0) return;
    document.getElementById('reset-notice-text').textContent = t('admin.resetNotice', { count: requests.length });
    notice.hidden = false;
  } catch {
    // The table reports an outage itself.
  }
}

async function load() {
  showMessage(error, '');
  updateResetNotice();
  const pending = statusSelect.value === PENDING;
  showPendingView(pending);
  if (pending) return pendingView.load();
  try {
    const data = await api(`/api/admin/participants/?${query()}`);
    const pages = Math.max(1, Math.ceil(data.count / PAGE_SIZE));
    document.getElementById('rows').replaceChildren(...data.results.map(row));
    document.getElementById('users-title').textContent = t('admin.totalUsers', { count: data.count });
    document.getElementById('empty').hidden = data.results.length > 0;
    document.getElementById('table-wrap').hidden = data.results.length === 0;
    document.getElementById('page-info').textContent = t('playlist.pageInfo', { page, pages });
    document.getElementById('prev').disabled = page <= 1;
    document.getElementById('next').disabled = page >= pages;
  } catch (err) {
    if (!showOutagePanel(err, loadAll)) showMessage(error, adminErrorMessage(err));
  }
}

// One card per count, in this order: a label key, an icon, a tone for the icon tile, and how to read the
// figure from the API answer. The first card is the large one.
const DASHBOARD_CARDS = [
  ['admin.dashUsers', 'group', 'primary', (d) => d.users],
  ['admin.dashGloballyBanned', 'block', 'error', (d) => d.globally_banned_users],
  ['admin.dashOpenEvents', 'calendar-check', 'primary', (d) => d.open_events],
  ['admin.dashClosedEvents', 'calendar-x', 'secondary', (d) => d.closed_events],
  ['admin.dashGoing', 'check-circle', 'primary', (d) => d.signups.going],
  ['admin.dashWaiting', 'clock', 'tertiary', (d) => d.signups.waiting],
  ['admin.dashNotGoing', 'user-x', 'secondary', (d) => d.signups.not_going],
  ['admin.dashRefused', 'cancel', 'error', (d) => d.signups.refused],
  ['admin.dashEventBans', 'gavel', 'error', (d) => d.event_bans],
];

function dashboardCard([key, iconName, tone, get], data, index) {
  const tile = el('span', 'stat__tile', icon(iconName));
  tile.dataset.tone = tone;
  const label = el('span', 'stat__label', t(key));
  const value = el('span', 'stat__value', String(get(data)));
  return el('li', index === 0 ? 'stat stat--lead' : 'stat', tile, label, value);
}

async function loadDashboard() {
  const data = await api('/api/admin/dashboard/');
  document.getElementById('stats').replaceChildren(
    ...DASHBOARD_CARDS.map((card, index) => dashboardCard(card, data, index)),
  );
}

// The whole page load: the dashboard, the filters and the table. A failure shows one panel, whose retry runs all of it.
async function loadAll() {
  await loadDashboard();
  await setupFilters();
  await load();
}

function fill(select, options) {
  select.replaceChildren(...options.map(([value, label]) => new Option(label, value)));
}

async function setupFilters() {
  fill(roleSelect, ROLES.map(([value, key]) => [value, t(key)]));
  fill(statusSelect, STATUSES.map(([value, key]) => [value, t(key)]));
  const events = await api('/api/admin/events/');
  if (events.length === 0) {
    fill(eventSelect, [['', t('admin.noEvents')]]);
  } else {
    fill(eventSelect, events.map((e) => [e.id, `${e.title} · ${formatDate(e.starts_at)}`]));
    eventSelect.value = closestEvent(events).id;
  }
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  page = 1;
  load();
});
for (const select of [roleSelect, statusSelect, eventSelect]) {
  select.addEventListener('change', () => {
    page = 1;
    load();
  });
}
document.getElementById('prev').addEventListener('click', () => {
  page -= 1;
  load();
});
document.getElementById('reset-notice-open').addEventListener('click', () => {
  statusSelect.value = PENDING;
  page = 1;
  load();
});
document.getElementById('next').addEventListener('click', () => {
  page += 1;
  load();
});

const profile = await boot();
if (profile && !refuseNonStaff(profile)) {
  try {
    await loadDashboard();
    await setupFilters();
    await load();
  } catch (err) {
    if (!showOutagePanel(err, loadAll)) showMessage(error, adminErrorMessage(err));
  }
}
