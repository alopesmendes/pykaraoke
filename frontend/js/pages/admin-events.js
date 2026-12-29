// Admin: list, create and delete events. Non-staff see "Page introuvable" and go to events.html.
import { api } from '../api.js';
import { boot } from '../ui/layout.js';
import { refuseNonStaff, adminErrorMessage, showMessage } from '../ui/feedback.js';
import { formatDate } from '../ui/format.js';
import { statusChip } from '../ui/dom.js';
import { placeNode } from '../ui/place-link.js';
import { nextSaturdayEvening, toDatetimeLocal } from '../ui/event-defaults.js';
import { t } from '../i18n.js';

const error = document.getElementById('error');
const rows = document.getElementById('rows');

// datetime-local gives local wall-clock time; the API wants ISO 8601 with an offset.
const iso = (value) => new Date(value).toISOString();

// Title, place, capacity and length are the inputs' value attributes. The start depends on today, so it
// is set here, as the input's default value: form.reset() then brings it back too.
const startsAt = document.getElementById('starts_at');
startsAt.defaultValue = toDatetimeLocal(nextSaturdayEvening());
startsAt.value = startsAt.defaultValue;

function row(event) {
  const tr = document.createElement('tr');
  const cells = [
    event.title,
    formatDate(event.starts_at),
    placeNode(event.place),
    `${event.seats_taken} / ${event.capacity}`,
    event.is_closed
      ? statusChip('none', 'calendar-x', t('admin.closed'))
      : statusChip('accepted', 'calendar-check', t('admin.open')),
  ];
  for (const text of cells) {
    const td = document.createElement('td');
    td.append(text);
    tr.append(td);
  }
  const actions = document.createElement('td');
  const roster = document.createElement('a');
  roster.className = 'button button--text';
  roster.href = `roster.html?id=${encodeURIComponent(event.id)}`;
  roster.textContent = t('admin.roster');
  actions.append(roster);
  if (new Date(event.starts_at) > new Date()) {
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.className = 'button button--text';
    remove.textContent = t('admin.delete');
    remove.addEventListener('click', () => removeEvent(event));
    actions.append(remove);
  }
  tr.append(actions);
  return tr;
}

async function load() {
  const events = await api('/api/admin/events/');
  rows.replaceChildren(...events.map(row));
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
    showMessage(error, adminErrorMessage(err));
  }
}
