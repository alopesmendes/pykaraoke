// Admin: one user. Their events with placement and ban, the site-wide ban, and deletion.
// Every change goes through an existing admin route; the page reloads the user afterwards.
import { api } from '../api.js';
import { boot } from '../ui/layout.js';
import { refuseNonStaff, adminErrorMessage, showMessage, toast, openDialog, showOutagePanel } from '../ui/feedback.js';
import { actionButton, queryParam, statusChip } from '../ui/dom.js';
import { formatDate } from '../ui/format.js';
import { t } from '../i18n.js';

const error = document.getElementById('error');
const participantId = queryParam('id');
const userUrl = `/api/admin/participants/${encodeURIComponent(participantId)}/`;
const bansUrl = `${userUrl}bans/`;
const PLACEMENTS = ['accepted', 'waiting', 'refused'];
let user = null;

function cell(content, className) {
  const td = document.createElement('td');
  td.append(content);
  if (className) td.className = className;
  return td;
}

// Run one admin call, say it worked, and show the user again. A refusal is shown, then the page reloads
// so the controls match what the server holds.
async function change(request, doneKey) {
  showMessage(error, '');
  try {
    await request();
    toast(t(doneKey));
  } catch (err) {
    showMessage(error, adminErrorMessage(err));
  }
  await load();
}

const ban = (eventId) => change(
  () => api(bansUrl, { method: 'POST', body: { event_id: eventId } }),
  'admin.banDone',
);
const validateAccount = () => change(
  () => api(`${userUrl}verification/`, { method: 'POST' }),
  'admin.validateDone',
);
const unban = (eventId) => change(
  () => api(eventId ? `${bansUrl}?event_id=${encodeURIComponent(eventId)}` : bansUrl, { method: 'DELETE' }),
  'admin.unbanDone',
);

function placementSelect(entry) {
  const select = document.createElement('select');
  select.setAttribute('aria-label', t('admin.placement'));
  for (const value of PLACEMENTS) {
    const option = new Option(t(`placement.${value}`), value);
    option.selected = value === entry.placement;
    select.append(option);
  }
  select.addEventListener('change', () => change(
    () => api(`/api/admin/events/${encodeURIComponent(entry.event_id)}/participations/${encodeURIComponent(participantId)}/`, {
      method: 'PATCH',
      body: { placement: select.value },
    }),
    'admin.placementSaved',
  ));
  return select;
}

function banCell(entry) {
  if (entry.is_banned) {
    return cell(inline(statusChip('refused', 'cancel', t('admin.bannedFromThisEvent')),
      actionButton(t('admin.unban'), 'button--text', () => unban(entry.event_id))));
  }
  return cell(actionButton(t('admin.banSubmit'), 'button--text', () => ban(entry.event_id)));
}

// Chip and button side by side in one cell.
function inline(...nodes) {
  const wrap = document.createElement('span');
  wrap.className = 'list-row-actions';
  wrap.append(...nodes);
  return wrap;
}

function row(entry) {
  const tr = document.createElement('tr');
  // A ban without a sign-up has no intent, invites or placement to show or change.
  const signedUp = entry.placement !== null;
  tr.append(
    cell(entry.title, 'cell-strong'),
    cell(formatDate(entry.starts_at)),
    cell(signedUp ? t(`intent.${entry.intent}`) : t('placement.none')),
    cell(String(signedUp ? entry.invites : 0), 'counter col-end'),
    cell(signedUp ? placementSelect(entry) : '—'),
    banCell(entry),
  );
  return tr;
}

function profileRows() {
  const items = [
    [t('field.fullname'), user.fullname],
    [t('admin.createdAt'), formatDate(user.created_at)],
  ];
  return items.flatMap(([label, value]) => {
    const dt = document.createElement('dt');
    dt.textContent = label;
    const dd = document.createElement('dd');
    dd.textContent = value;
    return [dt, dd];
  });
}

function render() {
  const title = document.getElementById('title');
  title.textContent = `@${user.pseudo}`;
  const badge = document.getElementById('staff-badge');
  badge.hidden = !user.is_staff;
  badge.replaceChildren(...(user.is_staff ? [statusChip('accepted', 'check-circle', t('account.staff'))] : []));
  document.getElementById('profile').replaceChildren(...profileRows());

  document.getElementById('verification-state').replaceChildren(
    user.is_verified
      ? statusChip('accepted', 'check-circle', t('admin.verified'))
      : statusChip('waiting', 'clock', t('admin.unverified')),
  );
  const validate = document.getElementById('validate');
  validate.hidden = user.is_verified;
  validate.onclick = validateAccount;

  const globalState = document.getElementById('global-state');
  globalState.replaceChildren(
    user.is_globally_banned
      ? statusChip('refused', 'cancel', t('admin.bannedGlobally'))
      : statusChip('none', 'circle', t('admin.notBanned')),
  );
  const globalButton = document.getElementById('global-ban');
  globalButton.textContent = t(user.is_globally_banned ? 'admin.unban' : 'admin.banSubmit');
  globalButton.onclick = () => (user.is_globally_banned ? unban(null) : ban(null));

  document.getElementById('rows').replaceChildren(...user.events.map(row));
  document.getElementById('empty').hidden = user.events.length > 0;
  document.getElementById('table-wrap').hidden = user.events.length === 0;
  document.getElementById('delete').hidden = user.is_staff;
  document.getElementById('staff-note').hidden = !user.is_staff;
}

async function load() {
  try {
    user = await api(userUrl);
    render();
  } catch (err) {
    if (!showOutagePanel(err, load)) showMessage(error, adminErrorMessage(err));
  }
}

const deleteDialog = document.getElementById('delete-dialog');

document.getElementById('delete').addEventListener('click', async () => {
  document.getElementById('delete-dialog-title').textContent = t('admin.confirmDeleteTitle', { pseudo: user.pseudo });
  if ((await openDialog(deleteDialog)) !== 'confirm') return;
  showMessage(error, '');
  try {
    await api(userUrl, { method: 'DELETE' });
    toast(t('admin.deleteUserDone'));
    location.replace('participants.html');
  } catch (err) {
    showMessage(error, adminErrorMessage(err));
  }
});

const profile = await boot();
if (profile && !refuseNonStaff(profile)) {
  if (!participantId) {
    showMessage(error, t('error.notFound'));
  } else {
    await load();
  }
}
