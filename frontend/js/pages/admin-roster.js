// Admin: who is in one event, their placement (accepted, waiting or refused), a ban for this event, and its capacity.
import { api, ApiError } from '../api.js';
import { boot } from '../ui/layout.js';
import { refuseNonStaff, adminErrorMessage, showMessage, toast, showOutagePanel } from '../ui/feedback.js';
import { actionButton, el, queryParam, statusChip } from '../ui/dom.js';
import { formatDate } from '../ui/format.js';
import { t } from '../i18n.js';

const error = document.getElementById('error');
const eventId = queryParam('id');
const base = `/api/admin/events/${encodeURIComponent(eventId)}/participations`;
const PLACEMENTS = ['accepted', 'waiting', 'refused'];

// The rows as the API sent them, and the filters the admin picked.
let roster = { rows: [] };
let placementFilter = '';
let searchText = '';

// `label` names the cell on narrow screens, where the table becomes a stack of cards (roster.html).
function cell(content, className, label) {
  const td = document.createElement('td');
  if (className) td.className = className;
  if (label) td.dataset.label = label;
  if (content instanceof Node) td.append(content);
  else td.textContent = content;
  return td;
}

function placementSelect(entry) {
  const select = document.createElement('select');
  select.className = 'select';
  select.setAttribute('aria-label', `${t('admin.placement')} · ${entry.pseudo}`);
  for (const value of PLACEMENTS) {
    const option = document.createElement('option');
    option.value = value;
    option.textContent = t(`placement.${value}`);
    option.selected = value === entry.placement;
    select.append(option);
  }
  select.addEventListener('change', () => setPlacement(entry, select.value));
  return select;
}

function intentChip(intent) {
  return intent === 'going'
    ? statusChip('accepted', 'check-circle', t('intent.going'))
    : statusChip('none', 'circle', t('intent.not_going'));
}

function roleBadge(role) {
  const badge = el('span', 'role-badge', t(`role.${role}`));
  badge.dataset.role = role;
  return badge;
}

// A guest is cancelled on the sheet ("Annulé"), so the roster offers no ban for them.
function actions(entry) {
  const profile = document.createElement('a');
  profile.className = 'button button--tonal';
  profile.href = `participant.html?id=${encodeURIComponent(entry.participant_id)}`;
  profile.textContent = t('admin.participant');
  const buttons = [profile];
  if (entry.role !== 'guest') buttons.push(actionButton(t('admin.banSubmit'), 'button--outline', () => ban(entry)));
  return el('div', 'list-row-actions', ...buttons);
}

function row(entry) {
  const tr = document.createElement('tr');
  tr.append(
    cell(el('span', 'roster-pseudo', entry.pseudo, roleBadge(entry.role))),
    cell(entry.fullname, '', t('field.fullname')),
    cell(intentChip(entry.intent), '', t('event.intent')),
    cell(String(entry.invites), 'counter col-end', t('admin.invites')),
    cell(placementSelect(entry), '', t('admin.placement')),
    cell(formatDate(entry.signed_up_at), 'roster-date', t('admin.signedUp')),
    cell(actions(entry), '', t('admin.actions')),
  );
  return tr;
}

function visibleRows() {
  return roster.rows.filter((entry) => {
    if (placementFilter && entry.placement !== placementFilter) return false;
    if (!searchText) return true;
    return `${entry.pseudo} ${entry.fullname}`.toLowerCase().includes(searchText);
  });
}

function render() {
  const rows = visibleRows();
  document.getElementById('rows').replaceChildren(...rows.map(row));
  document.getElementById('empty').hidden = rows.length > 0;
}

function renderSeats() {
  const { seats_taken: taken, capacity } = roster;
  document.getElementById('seats').textContent = t('admin.seatsText', { taken, capacity });
  document.getElementById('capacity').value = String(capacity);
  const progress = document.getElementById('seats-progress');
  const percent = capacity ? Math.min(100, Math.round((taken / capacity) * 100)) : 0;
  progress.setAttribute('aria-valuemax', String(capacity));
  progress.setAttribute('aria-valuenow', String(taken));
  progress.querySelector('.progress__bar').style.setProperty('--progress', `${percent}%`);
}

async function setPlacement(entry, placement) {
  showMessage(error, '');
  try {
    await api(`${base}/${encodeURIComponent(entry.participant_id)}/`, {
      method: 'PATCH',
      body: { placement },
    });
    toast(t('admin.placementSaved'));
  } catch (err) {
    showMessage(error, adminErrorMessage(err));
  }
  await load();
}

async function ban(entry) {
  showMessage(error, '');
  try {
    await api(`/api/admin/participants/${encodeURIComponent(entry.participant_id)}/bans/`, {
      method: 'POST',
      body: { event_id: eventId },
    });
    toast(t('admin.banDone'));
  } catch (err) {
    showMessage(error, adminErrorMessage(err));
  }
  await load();
}

// The API refuses a capacity below the seats taken (409), and then the old capacity stays.
async function saveCapacity(event) {
  event.preventDefault();
  showMessage(error, '');
  const capacity = Number(document.getElementById('capacity').value);
  try {
    await api(`/api/admin/events/${encodeURIComponent(eventId)}/`, { method: 'PATCH', body: { capacity } });
    toast(t('admin.capacitySaved'));
  } catch (err) {
    if (err instanceof ApiError && err.code === 'event_started') {
      showMessage(error, t('admin.capacityEventStarted'));
    } else if (err instanceof ApiError && err.status === 409) {
      showMessage(error, t('admin.capacityBelowSeats', { taken: roster.seats_taken }));
    } else {
      showMessage(error, adminErrorMessage(err));
    }
  }
  await load();
}

async function load() {
  roster = await api(`${base}/`);
  renderSeats();
  render();
}

function bindFilters() {
  const chips = [...document.querySelectorAll('.roster-toolbar__chips .chip')];
  for (const chip of chips) {
    chip.addEventListener('click', () => {
      placementFilter = chip.dataset.filter;
      for (const other of chips) other.setAttribute('aria-pressed', String(other === chip));
      render();
    });
  }
  document.getElementById('search').addEventListener('input', (event) => {
    searchText = event.target.value.trim().toLowerCase();
    render();
  });
}

// Not signed in as staff, or the event is unknown: "Page introuvable". Anything else: the load error.
function loadErrorMessage(err) {
  if (err instanceof ApiError && [401, 403, 404].includes(err.status)) return adminErrorMessage(err);
  return t('admin.rosterLoadError');
}

const profile = await boot();
if (profile && !refuseNonStaff(profile)) {
  if (!eventId) {
    showMessage(error, t('error.notFound'));
  } else {
    bindFilters();
    document.getElementById('capacity-form').addEventListener('submit', saveCapacity);
    try {
      await load();
    } catch (err) {
      if (!showOutagePanel(err, load)) showMessage(error, loadErrorMessage(err));
    }
  }
}
