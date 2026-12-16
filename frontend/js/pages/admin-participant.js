// Admin: one participant's history, and bans (global, or for one event). A ban can be lifted the same way.
import { api } from '../api.js';
import { boot } from '../ui/layout.js';
import { refuseNonStaff, adminErrorMessage, showMessage, toast } from '../ui/feedback.js';
import { queryParam } from '../ui/dom.js';
import { formatDate } from '../ui/format.js';
import { t } from '../i18n.js';

const error = document.getElementById('error');
const participantId = queryParam('id');
const base = `/api/admin/participants/${encodeURIComponent(participantId)}/bans/`;

function row(entry) {
  const tr = document.createElement('tr');
  for (const text of [entry.title, formatDate(entry.starts_at), t(`placement.${entry.placement}`), t(`intent.${entry.intent}`)]) {
    const td = document.createElement('td');
    td.textContent = text;
    tr.append(td);
  }
  return tr;
}

async function loadHistory() {
  const entries = await api(`/api/admin/participants/${encodeURIComponent(participantId)}/history/`);
  document.getElementById('rows').replaceChildren(...entries.map(row));
}

async function loadScopes() {
  const events = await api('/api/admin/events/');
  const select = document.getElementById('scope');
  const global = new Option(t('admin.globalBan'), '');
  select.replaceChildren(global, ...events.map((e) => new Option(e.title, e.id)));
}

document.getElementById('ban-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  showMessage(error, '');
  const action = event.submitter?.value;
  const eventId = document.getElementById('scope').value;
  try {
    if (action === 'ban') {
      await api(base, { method: 'POST', body: { event_id: eventId || null } });
      toast(t('admin.banDone'));
    } else {
      const query = eventId ? `?event_id=${encodeURIComponent(eventId)}` : '';
      await api(`${base}${query}`, { method: 'DELETE' });
      toast(t('admin.unbanDone'));
    }
  } catch (err) {
    showMessage(error, adminErrorMessage(err));
  }
});

const profile = await boot();
if (profile && !refuseNonStaff(profile)) {
  if (!participantId) {
    showMessage(error, t('error.notFound'));
  } else {
    try {
      await Promise.all([loadHistory(), loadScopes()]);
    } catch (err) {
      showMessage(error, adminErrorMessage(err));
    }
  }
}
