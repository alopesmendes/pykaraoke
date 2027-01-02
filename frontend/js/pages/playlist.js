// Playlist of one event: time budget, paged songs, add, edit and delete. Duets live in playlist-duets.js.
import { api, ApiError } from '../api.js';
import { submit, waitingChanges, watchOutbox } from '../outbox.js';
import { boot } from '../ui/layout.js';
import { queryParam, actionButton, el, span } from '../ui/dom.js';
import { errorMessage, showMessage, openDialog, toast, showOutagePanel } from '../ui/feedback.js';
import { showSavedThenLive } from '../ui/saved-view.js';
import { waitingChip } from '../ui/outbox-strip.js';
import { formatDuration, formatSpan } from '../ui/format.js';
import { icon } from '../icons.js';
import { t } from '../i18n.js';
import { duetButton, askDuet, loadInbox } from './playlist-duets.js';
import { createSongPlayer, playLabel } from '../ui/song-player.js';
import { createYouTubeDriver } from '../ui/youtube-driver.js';

const PAGE_SIZE = 20;
const eventId = queryParam('id');
const base = `/api/events/${encodeURIComponent(eventId)}/playlist`;
const error = document.getElementById('error');
let page = 1;
let editing = null;
let deleting = null;

// One player for the page: its video opens under the row of the song that plays.
const rows = new Map(); // song id → { song, tile, slot, message }
const player = createSongPlayer(createYouTubeDriver({
  onState: (state) => player.onDriverState(state),
  onError: (message) => player.onDriverError(message),
}));
player.subscribe(paintRows);

function paintRows() {
  for (const id of rows.keys()) paintRow(id);
}

function paintRow(id) {
  const row = rows.get(id);
  const state = player.stateOf(id);
  row.tile.replaceChildren(icon(state === 'playing' ? 'pause' : 'play'));
  row.tile.setAttribute('aria-label', playLabel(state, row.song.title));
  row.slot.hidden = player.activeSongId() !== id;
  row.message.hidden = state !== 'error';
  row.message.textContent = state === 'error' ? t(player.messageOf(id)) : '';
}

function setText(id, text) {
  document.getElementById(id).textContent = text;
}

function drawBudget(budget) {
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

// A song as the waiting changes will leave it. Its chip says that the server does not have them yet.
function withWaiting(song) {
  const changes = waitingChanges(eventId).filter((c) => c.itemId === song.id);
  const edits = changes.filter((c) => c.kind === 'songEdit').map((c) => c.body);
  const deleted = changes.some((c) => c.kind === 'songDelete');
  return { ...Object.assign({}, song, ...edits), waiting: deleted || edits.length > 0, deleted };
}

// A song that is not in the playlist yet: no id, so nothing to play or change.
function waitingSongRow({ name }) {
  const title = el('div', 'song-row__title', el('p', '', name), waitingChip());
  return el('li', 'song-row song-row--mine', el('div', 'song-row__main', el('div', 'song-row__text', title)));
}

function songRow(saved) {
  const song = withWaiting(saved);
  const singers = (song.co_singers ?? []).map((c) => (typeof c === 'string' ? c : c.pseudo)).filter(Boolean);
  const title = el('div', 'song-row__title', el('p', '', song.title));
  if (song.is_mine) title.append(el('span', 'tag tag--mine', icon('star'), span(t('playlist.mine'))));
  for (const pseudo of singers) title.append(el('span', 'tag', icon('person'), span(`+ @${pseudo}`)));
  if (song.waiting) title.append(waitingChip());
  const meta = el('p', 'song-row__meta', `@${song.owner_pseudo} · ${formatDuration(song.duration_seconds)}`);

  const tile = el('button', 'song-row__tile');
  tile.type = 'button';
  tile.addEventListener('click', () => player.press(song, slot));
  const main = el('div', 'song-row__main', tile, el('div', 'song-row__text', title, meta));
  const slot = el('div', 'song-row__player');
  const message = el('p', 'song-row__error');
  message.setAttribute('role', 'status');
  rows.set(song.id, { song, tile, slot, message });
  paintRow(song.id);

  const actions = el('div', 'song-row__actions');
  if (song.is_mine && !song.deleted) {
    actions.append(
      actionButton(t('playlist.edit'), 'button--outline', () => openEdit(song)),
      actionButton(t('playlist.delete'), 'button--danger-text', () => askDelete(song)),
    );
  } else if (!song.is_mine) {
    actions.append(duetButton(song, (s, target) => askDuet(eventId, s, target, error)));
  }
  return el('li', `song-row${song.is_mine ? ' song-row--mine' : ''}`, main, slot, message, actions);
}

let drawnSongs = null; // the list on screen, so the same list is not drawn again under a playing song
let shown = null; // the playlist last read, to draw again when the waiting changes do

function drawSongs(data) {
  const waiting = waitingChanges(eventId);
  const key = JSON.stringify([data, waiting.map((c) => [c.id, c.body])]);
  if (key === drawnSongs) return;
  drawnSongs = key;
  player.reset(); // a new list of rows: the player stops, as its row is about to be replaced
  rows.clear();
  const added = waiting.filter((c) => c.kind === 'songAdd');
  document.getElementById('songs').replaceChildren(...data.results.map(songRow), ...added.map(waitingSongRow));
  document.getElementById('empty').hidden = data.count + added.length > 0;
  setText('songs-title', t('playlist.songsHeading', { n: data.count }));
  const pages = Math.max(1, Math.ceil(data.count / PAGE_SIZE));
  setText('page-info', t('playlist.pageInfo', { page, pages }));
  document.getElementById('prev').disabled = page <= 1;
  document.getElementById('next').disabled = page >= pages;
}

async function readPlaylist(get) {
  const [budget, songs] = await Promise.all([
    get(`${base}/budget/`),
    get(`${base}/?page=${page}&page_size=${PAGE_SIZE}`),
    get === api ? loadInbox(eventId, error, refresh) : null, // the inbox is never saved, and draws itself
  ]);
  return { budget, songs };
}

function drawPlaylist({ budget, songs }) {
  shown = { budget, songs };
  drawBudget(budget);
  drawSongs(songs);
}

// Live data only: after a change, or for another page of the list.
async function refresh() {
  try {
    drawPlaylist(await readPlaylist(api));
  } catch (err) {
    if (!showOutagePanel(err, refresh)) showMessage(error, errorMessage(err));
  }
}

// After a change: the new playlist when the server has it, or the waiting change on top of the one shown.
async function showChange({ sent }, done) {
  toast(t(sent ? done : 'outbox.saved'));
  if (sent) await refresh();
  else if (shown) drawPlaylist(shown);
}

// ---- Delete: a confirmation dialog first ----

const deleteDialog = document.getElementById('delete-dialog');

async function askDelete(song) {
  deleting = song;
  if ((await openDialog(deleteDialog)) !== 'confirm') return;
  showMessage(error, '');
  try {
    const result = await submit('songDelete', { eventId, itemId: deleting.id, name: deleting.title });
    await showChange(result, 'playlist.songDeleted');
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
    const result = await submit('songEdit', { eventId, itemId: editing.id, name: editing.title, body });
    editDialog.close();
    if (result.sent) await refresh();
    else await showChange(result);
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
    const result = await submit('songAdd', { eventId, name: title || body.url, body });
    closeAdd();
    if (result.sent) page = 1;
    await showChange(result, 'playlist.songAdded');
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

async function read(get) {
  const event = await get(`/api/events/${encodeURIComponent(eventId)}/`);
  return { event, playlist: await readPlaylist(get) };
}

function draw({ event, playlist }) {
  setText('page-title', t('playlist.heading', { title: event.title }));
  document.getElementById('back-link').href = `event.html?id=${encodeURIComponent(eventId)}`;
  drawPlaylist(playlist);
}

const profile = await boot();
if (profile) {
  if (!eventId) showMessage(error, t('error.notFound'));
  else {
    watchOutbox({ redraw: () => shown && drawPlaylist(shown), reload: refresh });
    await showSavedThenLive({ read, draw }, error);
  }
}
