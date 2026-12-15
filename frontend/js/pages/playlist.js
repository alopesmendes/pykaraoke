// Playlist of one event: time budget, paged songs, add, edit and delete. Duets live in playlist-duets.js.
import { api, ApiError } from '../api.js';
import {
  boot, queryParam, errorMessage, showMessage, formatDuration, openDialog, actionButton,
} from '../ui.js';
import { t } from '../i18n.js';
import { duetButton, askDuet, loadInbox } from './playlist-duets.js';

const PAGE_SIZE = 20;
const eventId = queryParam('id');
const base = `/api/events/${encodeURIComponent(eventId)}/playlist`;
const error = document.getElementById('error');
let page = 1;
let editing = null;

async function loadBudget() {
  const budget = await api(`${base}/budget/`);
  const share = budget.share_seconds;
  const pct = share > 0 ? Math.min(100, Math.round((budget.used_seconds / share) * 100)) : 0;
  document.getElementById('budget-fill').style.setProperty('--progress', `${pct}%`);
  document.getElementById('budget-bar').setAttribute('aria-valuenow', String(pct));
  document.getElementById('budget-text').textContent = t('playlist.budgetText', {
    left: formatDuration(budget.remaining_share_seconds),
    share: formatDuration(share),
  });
}

function songRow(song) {
  const item = document.createElement('li');
  const info = document.createElement('div');
  const title = document.createElement('strong');
  title.textContent = song.title;
  const meta = document.createElement('small');
  const singers = (song.co_singers ?? []).map((c) => (typeof c === 'string' ? c : c.pseudo)).filter(Boolean);
  meta.textContent = [song.owner_pseudo, ...singers].join(' · ');
  info.append(title, document.createElement('br'), meta);

  const duration = document.createElement('span');
  duration.className = 'duration';
  duration.textContent = formatDuration(song.duration_seconds);

  const actions = document.createElement('div');
  actions.className = 'list-row-actions';
  if (song.is_mine) {
    actions.append(
      actionButton(t('playlist.edit'), 'button--tonal', () => openEdit(song)),
      actionButton(t('playlist.delete'), 'button--text', () => removeSong(song)),
    );
  } else {
    actions.append(duetButton(song, (s, target) => askDuet(base, s, target, error)));
  }
  item.append(info, duration, actions);
  return item;
}

async function loadSongs() {
  const data = await api(`${base}/?page=${page}&page_size=${PAGE_SIZE}`);
  document.getElementById('songs').replaceChildren(...data.results.map(songRow));
  document.getElementById('empty').hidden = data.count > 0;
  const pages = Math.max(1, Math.ceil(data.count / PAGE_SIZE));
  document.getElementById('page-info').textContent = t('playlist.pageInfo', { page, pages });
  document.getElementById('prev').disabled = page <= 1;
  document.getElementById('next').disabled = page >= pages;
}

async function refresh() {
  try {
    await Promise.all([loadBudget(), loadSongs(), loadInbox(base, error, refresh)]);
  } catch (err) {
    showMessage(error, errorMessage(err));
  }
}

async function removeSong(song) {
  if (!confirm(t('playlist.confirmDelete'))) return;
  showMessage(error, '');
  try {
    await api(`${base}/${song.id}/`, { method: 'DELETE' });
    await refresh();
  } catch (err) {
    showMessage(error, errorMessage(err));
  }
}

// ---- Edit dialog ----

const dialog = document.getElementById('edit-dialog');
const editError = document.getElementById('edit-error');

function openEdit(song) {
  editing = song;
  document.getElementById('edit-title').value = song.title;
  document.getElementById('edit-duration').value = String(song.duration_seconds);
  showMessage(editError, '');
  openDialog(dialog);
}

document.getElementById('edit-cancel').addEventListener('click', () => dialog.close());

document.getElementById('edit-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const body = { title: document.getElementById('edit-title').value.trim() };
  const duration = document.getElementById('edit-duration').value;
  if (duration) body.duration_seconds = Number(duration);
  try {
    await api(`${base}/${editing.id}/`, { method: 'PATCH', body });
    dialog.close();
    await refresh();
  } catch (err) {
    showMessage(editError, errorMessage(err));
  }
});

// ---- Add: the duration field appears only when the link lookup failed ----

const addForm = document.getElementById('add-form');
const durationField = document.getElementById('duration-field');

addForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  showMessage(error, '');
  const body = { url: document.getElementById('url').value.trim() };
  const duration = document.getElementById('duration').value;
  if (!durationField.hidden && duration) body.duration_seconds = Number(duration);
  try {
    await api(`${base}/`, { method: 'POST', body });
    addForm.reset();
    durationField.hidden = true;
    page = 1;
    await refresh();
  } catch (err) {
    const refused = err instanceof ApiError ? err.status : 0;
    if (err.code === 'duration_required') {
      durationField.hidden = false;
      showMessage(error, t('playlist.durationNeeded'));
    } else if (refused === 409 && err.body?.song_id) {
      showMessage(error, t('playlist.duplicate'));
    } else if (refused === 403) {
      showMessage(error, t('playlist.notAccepted'));
    } else {
      showMessage(error, errorMessage(err));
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

const profile = await boot();
if (profile) {
  if (!eventId) {
    showMessage(error, t('error.notFound'));
  } else {
    try {
      const event = await api(`/api/events/${encodeURIComponent(eventId)}/`);
      document.getElementById('event-title').textContent = event.title;
      await refresh();
    } catch (err) {
      showMessage(error, errorMessage(err));
    }
  }
}
