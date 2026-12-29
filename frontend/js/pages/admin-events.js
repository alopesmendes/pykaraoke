// Admin: list, create and delete events. Non-staff see "Page introuvable" and go to events.html.
import { api } from '../api.js';
import { boot } from '../ui/layout.js';
import { refuseNonStaff, adminErrorMessage, showMessage, showOutagePanel } from '../ui/feedback.js';
import { formatDate } from '../ui/format.js';
import { statusChip } from '../ui/dom.js';
import { placeNode } from '../ui/place-link.js';
import { nextSaturdayEvening, toDatetimeLocal } from '../ui/event-defaults.js';
import { t } from '../i18n.js';

const error = document.getElementById('error');
const rows = document.getElementById('rows');
const count = document.getElementById('count');

// datetime-local gives local wall-clock time; the API wants ISO 8601 with an offset.
const iso = (value) => new Date(value).toISOString();

// Title, place, capacity and length are the inputs' value attributes. The start depends on today, so it
// is set here, as the input's default value: form.reset() then brings it back too.
const startsAt = document.getElementById('starts_at');
startsAt.defaultValue = toDatetimeLocal(nextSaturdayEvening());
startsAt.value = startsAt.defaultValue;

function cell(content, className = '') {
  const td = document.createElement('td');
  if (className) td.className = className;
  td.append(content);
  return td;
}

// The roster and delete buttons of one event. Delete is only offered before the event starts.
function actions(event) {
  const wrap = document.createElement('div');
  wrap.className = 'list-row-actions';
  const roster = document.createElement('a');
  roster.className = 'button button--tonal';
  roster.href = `roster.html?id=${encodeURIComponent(event.id)}`;
  roster.textContent = t('admin.roster');
  wrap.append(roster);
  if (new Date(event.starts_at) > new Date()) {
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.className = 'button button--danger';
    remove.textContent = t('admin.delete');
    remove.addEventListener('click', () => removeEvent(event));
    wrap.append(remove);
  }
  return wrap;
}

function row(event) {
  const title = document.createElement('a');
  title.href = `event.html?id=${encodeURIComponent(event.id)}`;
  title.textContent = event.title;
  const state = event.is_closed
    ? statusChip('none', 'calendar-x', t('admin.closed'))
    : statusChip('accepted', 'calendar-check', t('admin.open'));
  const tr = document.createElement('tr');
  tr.append(
    cell(title, 'event-text'),
    cell(formatDate(event.starts_at), 'counter event-text'),
    cell(placeNode(event.place), 'event-text'),
    cell(`${event.seats_taken} / ${event.capacity}`, 'counter'),
    cell(state),
    cell(actions(event)),
  );
  return tr;
}

async function load() {
  const events = await api('/api/admin/events/');
  rows.replaceChildren(...events.map(row));
  count.textContent = String(events.length);
}

async function removeEvent(event) {
  if (!confirm(t('admin.confirmDelete', { title: event.title }))) return;
  try {
    await api(`/api/admin/events/${encodeURIComponent(event.id)}/`, { method: 'DELETE' });
    await load();
  } catch (err) {
    showMessage(error, adminErrorMessage(err));
  }
}

document.getElementById('create-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  showMessage(error, '');
  const form = event.currentTarget; // currentTarget is null after an await
  const data = new FormData(form);
  const body = {
    title: data.get('title'),
    place: data.get('place'),
    starts_at: iso(data.get('starts_at')),
    capacity: Number(data.get('capacity')),
    duration_minutes: Number(data.get('duration_minutes')),
  };
  if (data.get('signup_deadline')) body.signup_deadline = iso(data.get('signup_deadline'));
  try {
    await api('/api/admin/events/', { method: 'POST', body });
    form.reset();
    await load();
  } catch (err) {
    showMessage(error, adminErrorMessage(err));
  }
});

const profile = await boot();
if (profile && !refuseNonStaff(profile)) {
  try {
    await load();
  } catch (err) {
    if (!showOutagePanel(err, load)) showMessage(error, adminErrorMessage(err));
  }
}
