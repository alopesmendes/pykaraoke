// Admin: import the sign-up sheet (CSV export) of one evening. Non-staff see "Page introuvable".
import { api, ApiError } from '../api.js';
import { boot } from '../ui/layout.js';
import { refuseNonStaff, adminErrorMessage, showMessage } from '../ui/feedback.js';
import { t } from '../i18n.js';

const form = document.getElementById('import-form');
const error = document.getElementById('error');
const report = document.getElementById('report');

// The codes the server can give a row. Anything else reads as an unknown problem.
const ROW_CODES = [
  'invalid_pseudo',
  'invalid_fullname',
  'invalid_invites',
  'unknown_status',
  'invalid_response_id',
  'already_signed_up',
];

function rowMessage(item) {
  const code = ROW_CODES.includes(item.code) ? item.code : 'unknown';
  return t('guests.line', { line: item.line, message: t(`guests.error.${code}`) });
}

function listOf(items) {
  const list = document.createElement('ul');
  list.append(...items.map((text) => {
    const li = document.createElement('li');
    li.textContent = text;
    return li;
  }));
  return list;
}

function renderReport(result) {
  const counts = listOf([
    `${t('guests.created')} : ${result.created}`,
    `${t('guests.updated')} : ${result.updated}`,
    `${t('guests.skipped')} : ${result.skipped}`,
  ]);
  const nodes = [counts];
  if (result.errors.length > 0) {
    const title = document.createElement('h3');
    title.textContent = t('guests.errors');
    nodes.push(title, listOf(result.errors.map(rowMessage)));
  }
  report.replaceChildren(report.querySelector('h2'), ...nodes);
  report.hidden = false;
}

function importErrorMessage(err) {
  if (err instanceof ApiError && err.code === 'invalid_csv') return t('guests.invalidCsv');
  if (err instanceof ApiError && err.status === 400) return t('guests.invalidFile');
  return adminErrorMessage(err);
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  showMessage(error, '');
  report.hidden = true;
  const data = new FormData(event.currentTarget); // read before the await: currentTarget is null after it
  try {
    renderReport(await api('/api/admin/guests/import/', { method: 'POST', body: data }));
  } catch (err) {
    showMessage(error, importErrorMessage(err));
  }
});

const profile = await boot();
refuseNonStaff(profile);
