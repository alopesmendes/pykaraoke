// Admin: who is in one event, and their placement (accepted, waiting or refused).
import { api } from '../api.js';
import { boot } from '../ui/layout.js';
import { refuseNonStaff, adminErrorMessage, showMessage } from '../ui/feedback.js';
import { queryParam } from '../ui/dom.js';
import { formatDate } from '../ui/format.js';
import { t } from '../i18n.js';

const error = document.getElementById('error');
const eventId = queryParam('id');
const base = `/api/admin/events/${encodeURIComponent(eventId)}/participations`;
const PLACEMENTS = ['accepted', 'waiting', 'refused'];

function cell(text, className) {
  const td = document.createElement('td');
  td.textContent = text;
  if (className) td.className = className;
  return td;
}

function row(entry) {
  const tr = document.createElement('tr');
  const select = document.createElement('select');
  select.className = 'select';
  select.setAttribute('aria-label', t('admin.placement'));
  for (const value of PLACEMENTS) {
    const option = document.createElement('option');
    option.value = value;
    option.textContent = t(`placement.${value}`);
    option.selected = value === entry.placement;
    select.append(option);
  }
  select.addEventListener('change', () => setPlacement(entry, select.value));

  const placement = document.createElement('td');
  placement.append(select);
  const link = document.createElement('a');
  link.className = 'button button--text';
  link.href = `participant.html?id=${encodeURIComponent(entry.participant_id)}`;
  link.textContent = t('admin.participant');
  const actions = document.createElement('td');
  actions.append(link);

  tr.append(
    cell(entry.pseudo),
    cell(entry.fullname),
    cell(t(`intent.${entry.intent}`)),
    cell(String(entry.invites), 'counter'),
    placement,
    cell(formatDate(entry.signed_up_at)),
    actions,
  );
  return tr;
}

async function setPlacement(entry, placement) {
  showMessage(error, '');
  try {
    await api(`${base}/${encodeURIComponent(entry.participant_id)}/`, {
      method: 'PATCH',
      body: { placement },
    });
  } catch (err) {
    showMessage(error, adminErrorMessage(err));
  }
  await load();
}

async function load() {
  const roster = await api(`${base}/`);
  document.getElementById('seats').textContent = t('admin.seatsText', {
    taken: roster.seats_taken,
    capacity: roster.capacity,
  });
  document.getElementById('rows').replaceChildren(...roster.rows.map(row));
}

const profile = await boot();
if (profile && !refuseNonStaff(profile)) {
  if (!eventId) {
    showMessage(error, t('error.notFound'));
  } else {
    try {
      await load();
    } catch (err) {
      showMessage(error, adminErrorMessage(err));
    }
  }
}
