// Admin: the pending password reset requests, one row each, with accept and refuse. The users page shows this
// when its status filter is "pending reset". A decision removes the row: the request's information goes with it.
import { api, ApiError } from '../api.js';
import { adminErrorMessage, showMessage, showOutagePanel, toast } from '../ui/feedback.js';
import { el, actionButton } from '../ui/dom.js';
import { formatDate } from '../ui/format.js';
import { t } from '../i18n.js';

// When the link cannot go out, the API keeps the request so the admin can try again.
const LINK_ERRORS = {
  link_not_sent: 'admin.resetLinkNotSent',
  reset_unavailable: 'admin.resetUnavailable',
};
const DONE = { accept: 'admin.resetAccepted', refuse: 'admin.resetRefused' };

function cell(content) {
  const td = document.createElement('td');
  td.append(content);
  return td;
}

// The parts of the users page this view uses. `retry` runs the page's load again after an outage.
export function createPendingResets({ wrap, rows, empty, title, error, retry }) {
  function refreshCount() {
    const count = rows.children.length;
    title.textContent = t('admin.pendingCount', { count });
    empty.hidden = count > 0;
    wrap.hidden = count === 0;
  }

  async function decide(request, action, tr) {
    showMessage(error, '');
    try {
      await api(`/api/admin/password-reset-requests/${request.participant_id}/${action}/`, { method: 'POST' });
    } catch (err) {
      // Someone else decided it first: the row is stale, so it goes.
      if (err instanceof ApiError && err.status === 404) {
        tr.remove();
        refreshCount();
        showMessage(error, t('admin.resetGone'));
        return;
      }
      const key = err instanceof ApiError ? LINK_ERRORS[err.code] : undefined;
      showMessage(error, key ? t(key) : adminErrorMessage(err));
      return;
    }
    tr.remove();
    refreshCount();
    toast(t(DONE[action]));
  }

  function row(request) {
    const tr = document.createElement('tr');
    const actions = el(
      'div',
      'list-row-actions',
      actionButton(t('admin.accept'), 'button--filled', () => decide(request, 'accept', tr), 'check-circle'),
      actionButton(t('admin.refuse'), 'button--outline', () => decide(request, 'refuse', tr), 'cancel'),
    );
    tr.append(
      cell(el('span', 'cell-strong', request.pseudo)),
      cell(request.fullname),
      cell(request.email),
      cell(formatDate(request.created_at)),
      cell(actions),
    );
    return tr;
  }

  async function load() {
    showMessage(error, '');
    try {
      const requests = await api('/api/admin/password-reset-requests/');
      rows.replaceChildren(...requests.map(row));
      refreshCount();
    } catch (err) {
      if (!showOutagePanel(err, retry)) showMessage(error, adminErrorMessage(err));
    }
  }

  return { load };
}
