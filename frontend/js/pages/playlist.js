// Playlist of one event: time budget, paged songs, add, edit and delete. Duets live in playlist-duets.js.
import { api, ApiError } from '../api.js';
import { boot } from '../ui/layout.js';
import { queryParam, actionButton, el, span } from '../ui/dom.js';
import { errorMessage, showMessage, openDialog, toast, showOutagePanel } from '../ui/feedback.js';
import { formatDuration, formatSpan } from '../ui/format.js';
import { icon } from '../icons.js';
import { t } from '../i18n.js';
import { duetButton, askDuet, loadInbox } from './playlist-duets.js';

const PAGE_SIZE = 20;
const eventId = queryParam('id');
const base = `/api/events/${encodeURIComponent(eventId)}/playlist`;
const error = document.getElementById('error');
let page = 1;
let editing = null;
let deleting = null;
// A guest may read the playlist and add or change songs, but takes no part in duets (those routes
// answer 404 to a guest), so no duet button and no duet inbox for them.
let noDuets = false;

function setText(id, text) {
  document.getElementById(id).textContent = text;
}

async function loadBudget() {
  const budget = await api(`${base}/budget/`);
  const share = budget.share_seconds;
  const pct = share > 0 ? Math.min(100, Math.round((budget.used_seconds / share) * 100)) : 0;
  document.getElementById('budget-fill').style.setProperty('--progress', `${pct}%`);
  document.getElementById('budget-bar').setAttribute('aria-valuenow', String(pct));
  setText('budget-title', t('playlist.budgetLeft', { time: formatSpan(budget.remaining_share_seconds) }));
  setText('budget-approx', t(budget.approx_songs === 1 ? 'playlist.approxOne' : 'playlist.approx', { n: budget.approx_songs }));
  setText('budget-used', t('playlist.used', { time: formatSpan(budget.used_seconds) }));
  setText('budget-share', t('playlist.allocated', { time: formatSpan(share) }));
  setText('budget-event', t('playlist.eventLeft', { time: formatSpan(budget.event_remaining_seconds) }));
}

function songRow(song) {
  const singers = (song.co_singers ?? []).map((c) => (typeof c === 'string' ? c : c.pseudo)).filter(Boolean);
  const title = el('div', 'song-row__title', el('p', '', song.title));
  if (song.is_mine) title.append(el('span', 'tag tag--mine', icon('star'), span(t('playlist.mine'))));
  for (const pseudo of singers) title.append(el('span', 'tag', icon('person'), span(`+ @${pseudo}`)));
  const meta = el('p', 'song-row__meta', `@${song.owner_pseudo} · ${formatDuration(song.duration_seconds)}`);

  const tile = el('span', 'song-row__tile', icon('play'));
  tile.title = 'YouTube';
  const main = el('div', 'song-row__main', tile, el('div', 'song-row__text', title, meta));

  const actions = el('div', 'song-row__actions');
  if (song.is_mine) {
    actions.append(
      actionButton(t('playlist.edit'), 'button--outline', () => openEdit(song)),
      actionButton(t('playlist.delete'), 'button--danger-text', () => askDelete(song)),
    );
  } else if (!noDuets) {
    actions.append(duetButton(song, (s, target) => askDuet(base, s, target, error)));
  }
  return el('li', `song-row${song.is_mine ? ' song-row--mine' : ''}`, main, actions);
}

async function loadSongs() {
  const data = await api(`${base}/?page=${page}&page_size=${PAGE_SIZE}`);
  document.getElementById('songs').replaceChildren(...data.results.map(songRow));
  document.getElementById('empty').hidden = data.count > 0;
  setText('songs-title', t('playlist.songsHeading', { n: data.count }));
  const pages = Math.max(1, Math.ceil(data.count / PAGE_SIZE));
  setText('page-info', t('playlist.pageInfo', { page, pages }));
  document.getElementById('prev').disabled = page <= 1;
  document.getElementById('next').disabled = page >= pages;
}

async function refresh() {
  try {
    const loads = [loadBudget(), loadSongs()];
    if (!noDuets) loads.push(loadInbox(base, error, refresh));
    await Promise.all(loads);
  } catch (err) {
    if (!showOutagePanel(err, refresh)) showMessage(error, errorMessage(err));
  }
}

// ---- Delete: a confirmation dialog first ----

const deleteDialog = document.getElementById('delete-dialog');

async function askDelete(song) {
  deleting = song;
  if ((await openDialog(deleteDialog)) !== 'confirm') return;
  showMessage(error, '');
  try {
    await api(`${base}/${deleting.id}/`, { method: 'DELETE' });
    toast(t('playlist.songDeleted'));
    await refresh();
  } catch (err) {
    showMessage(error, errorMessage(err));
  }
}

// ---- Edit dialog ----

const editDialog = document.getElementById('edit-dialog');
const editError = document.getElementById('edit-error');

function openEdit(song) {
  editing = song;
  document.getElementById('edit-title').value = song.title;
  document.getElementById('edit-duration').value = String(song.duration_seconds);
  showMessage(editError, '');
  openDialog(editDialog);
}

document.getElementById('edit-cancel').addEventListener('click', () => editDialog.close());

document.getElementById('edit-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const body = { title: document.getElementById('edit-title').value.trim() };
  const duration = document.getElementById('edit-duration').value;
  if (duration) body.duration_seconds = Number(duration);
  try {
    await api(`${base}/${editing.id}/`, { method: 'PATCH', body });
    editDialog.close();
    await refresh();
  } catch (err) {
    showMessage(editError, errorMessage(err));
  }
});

// ---- Add dialog: the duration field appears only when the link lookup failed ----

const addDialog = document.getElementById('add-dialog');
const addForm = document.getElementById('add-form');
const addError = document.getElementById('add-error');
const durationField = document.getElementById('duration-field');

function closeAdd() {
  addDialog.close();
  addForm.reset();
  durationField.hidden = true;
  showMessage(addError, '');
}

document.getElementById('add-open').addEventListener('click', () => openDialog(addDialog));
document.getElementById('add-close').addEventListener('click', closeAdd);
document.getElementById('add-cancel').addEventListener('click', closeAdd);

addForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  showMessage(addError, '');
  const body = { url: document.getElementById('url').value.trim() };
  const title = document.getElementById('title').value.trim();
  if (title) body.title = title;
  const duration = document.getElementById('duration').value;
  if (!durationField.hidden && duration) body.duration_seconds = Number(duration);
  try {
    await api(`${base}/`, { method: 'POST', body });
    closeAdd();
    toast(t('playlist.songAdded'));
    page = 1;
    await refresh();
  } catch (err) {
    const status = err instanceof ApiError ? err.status : 0;
    if (err.code === 'duration_required') {
      durationField.hidden = false;
      showMessage(addError, t('playlist.durationNeeded'));
    } else if (status === 409 && err.body?.song_id) {
      showMessage(addError, t('playlist.duplicate'));
    } else if (status === 403) {
      showMessage(addError, t('playlist.notAccepted'));
    } else {
      showMessage(addError, errorMessage(err));
    }
  }
});

document.getElementById('prev').addEventListener('click', () => {
  page -= 1;
  refresh();
});
document.getElementById('next').addEventListener('click', () => {
  page += 1;
  refresh();
});

async function loadPage() {
  const event = await api(`/api/events/${encodeURIComponent(eventId)}/`);
  setText('page-title', t('playlist.heading', { title: event.title }));
  document.getElementById('back-link').href = `event.html?id=${encodeURIComponent(eventId)}`;
  await refresh();
}

const profile = await boot();
if (profile) {
  noDuets = profile.role === 'guest';
  if (!eventId) {
    showMessage(error, t('error.notFound'));
  } else {
    try {
      await loadPage();
    } catch (err) {
      if (!showOutagePanel(err, loadPage)) showMessage(error, errorMessage(err));
    }
  }
}
