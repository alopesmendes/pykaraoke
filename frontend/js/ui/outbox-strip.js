// What the person sees of the outbox on every page: the strip under the header, and the question before signing out.

import { discardAll, dismiss, ownerIsHere, refusedChanges, unsentCount, waitingChanges, watchOutbox } from '../outbox.js';
import { signOut } from '../session.js';
import { icon } from '../icons.js';
import { actionButton, el, span, statusChip } from './dom.js';
import { openDialog } from './feedback.js';
import { t } from '../i18n.js';

const WHAT = {
  signup: 'outbox.what.signup',
  participation: 'outbox.what.participation',
  songAdd: 'outbox.what.songAdd',
  songEdit: 'outbox.what.songEdit',
  songDelete: 'outbox.what.songDelete',
  duetAsk: 'outbox.what.duetAsk',
  duetAnswer: 'outbox.what.duetAnswer',
};

// Why the server refused, in the words of the change. Anything else gets the general message of its error kind.
export function refusalKey({ kind, refused }) {
  const { status, code, duplicate } = refused;
  const aboutEvent = kind === 'signup' || kind === 'participation';
  if (code === 'duration_required') return 'outbox.reason.duration';
  if (status === 404) return aboutEvent || kind === 'songAdd' ? 'outbox.reason.closed' : 'outbox.reason.gone';
  if (status === 409 && kind === 'signup') return 'event.conflictSignup';
  if (status === 409 && aboutEvent) return 'event.overCapacity';
  if (status === 409 && kind === 'songAdd') return duplicate ? 'playlist.duplicate' : 'outbox.reason.share';
  if (status === 403 && (kind === 'songAdd' || kind === 'duetAsk')) return 'playlist.notAccepted';
  return `error.${refused.kind}`;
}

// The chip on an item whose change is not sent yet. Never a placement: the server decides that.
export const waitingChip = () => statusChip('waiting', 'clock', t('outbox.waitingChip'));

function refusedRow(change) {
  const text = t('outbox.refused', { what: t(WHAT[change.kind], { name: change.name }), reason: t(refusalKey(change)) });
  const button = actionButton(t('outbox.dismiss'), 'button--text', () => dismiss(change.id));
  return el('li', '', icon('error'), span(text), button);
}

// Adds the strip under the header. It is hidden while there is nothing to say.
export function mountStrip() {
  const count = el('p');
  count.setAttribute('role', 'status');
  const refused = el('ul');
  const strip = el('section', 'outbox-strip', count, refused);
  strip.setAttribute('aria-label', t('outbox.label'));
  document.querySelector('.site-header').after(strip);
  const draw = () => {
    const waiting = waitingChanges().length;
    const rows = refusedChanges();
    count.hidden = waiting === 0;
    const text = waiting === 0 ? '' : t(waiting === 1 ? 'outbox.waitingOne' : 'outbox.waiting', { n: waiting });
    if (count.textContent !== text) count.textContent = text; // the same text would be read aloud again
    refused.hidden = rows.length === 0;
    refused.replaceChildren(...rows.map(refusedRow));
    strip.hidden = waiting === 0 && rows.length === 0;
  };
  watchOutbox({ redraw: draw });
  draw();
}

function signOutDialog(n) {
  const form = el(
    'form',
    '',
    el('h2', '', t('outbox.signOutTitle')),
    el('p', '', t(n === 1 ? 'outbox.signOutBodyOne' : 'outbox.signOutBody', { n })),
    el('div', 'dialog-actions', choice('stay', 'outbox.stay', 'button--text'), choice('confirm', 'account.signOut', 'button--danger')),
  );
  form.method = 'dialog';
  const dialog = el('dialog', '', form);
  dialog.setAttribute('aria-modal', 'true');
  dialog.setAttribute('aria-label', t('outbox.signOutTitle'));
  return dialog;
}

function choice(value, key, variant) {
  const button = el('button', `button ${variant}`, t(key));
  button.value = value;
  return button;
}

// Signs out. Changes that are not sent would be lost, so it asks first.
export async function leaveAccount() {
  if (!ownerIsHere()) return; // this page is an old one: it must not end the session of someone else
  const unsent = unsentCount();
  if (unsent > 0) {
    const dialog = signOutDialog(unsent);
    document.body.append(dialog);
    const answer = await openDialog(dialog);
    dialog.remove();
    if (answer !== 'confirm') return;
  }
  discardAll();
  signOut();
}
