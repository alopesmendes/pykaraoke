// What tells the user something happened: inline messages, errors, toasts and dialogs.

import { t } from '../i18n.js';
import { ApiError } from '../api.js';
import { pageUrl } from './dom.js';

export function showMessage(el, text) {
  el.textContent = text ?? '';
  el.hidden = !text;
}

// Maps an ApiError kind to a translated message. Unknown kinds use the generic one.
export function errorMessage(err) {
  const kind = err instanceof ApiError ? err.kind : 'server';
  return t(`error.${kind}`);
}

// Admin pages never say 401 or 403. Any refusal there reads as "Page introuvable".
export function adminErrorMessage(err) {
  if (err instanceof ApiError && [401, 403, 404].includes(err.status)) {
    return t('admin.notFound');
  }
  return errorMessage(err);
}

// Admin pages: a non-staff visitor sees "Page introuvable", then goes to events.html.
// Returns true when the page must stop.
export function refuseNonStaff(profile) {
  if (profile.is_staff) return false;
  showMessage(document.getElementById('not-found'), t('admin.notFound'));
  setTimeout(() => location.replace(pageUrl('events.html')), 2000);
  return true;
}

function toastRegion() {
  let region = document.querySelector('.toast-region');
  if (!region) {
    region = document.createElement('div');
    region.className = 'toast-region';
    region.setAttribute('aria-live', 'polite');
    document.body.append(region);
  }
  return region;
}

export function toast(message, { level = 'info', timeout = 4000 } = {}) {
  const el = document.createElement('div');
  el.className = 'toast';
  el.dataset.level = level;
  el.textContent = message;
  toastRegion().append(el);
  setTimeout(() => el.remove(), timeout);
}

// Opens a modal dialog. Resolves with dialog.returnValue when it closes.
export function openDialog(dialog) {
  const opener = document.activeElement;
  return new Promise((resolve) => {
    dialog.addEventListener(
      'close',
      () => {
        opener?.focus?.();
        resolve(dialog.returnValue);
      },
      { once: true },
    );
    dialog.showModal();
  });
}
