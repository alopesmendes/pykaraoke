// Duet requests for the playlist page: asking for a duet on someone else's song, and the inbox of
// requests on the caller's own songs (accept or decline).
import { api, ApiError } from '../api.js';
import { refusedChanges, submit, waitingChanges } from '../outbox.js';
import { waitingChip } from '../ui/outbox-strip.js';
import { errorMessage, showMessage, toast } from '../ui/feedback.js';
import { actionButton, el, span } from '../ui/dom.js';
import { t } from '../i18n.js';

// Duet asks sent this session, by song id. No endpoint lists them, so they live here only.
export const askedDuets = new Set();

const isAskFor = (song) => (change) => change.kind === 'duetAsk' && change.itemId === song.id;

// The duet button for one song. Once asked, it stays disabled and shows a check.
export function duetButton(song, onAsk) {
  if (waitingChanges().some(isAskFor(song))) return waitingChip();
  const asked = askedDuets.has(song.id) && !refusedChanges().some(isAskFor(song));
  const button = asked
    ? actionButton(t('playlist.duetPending'), 'button--tonal', () => {}, 'check')
    : actionButton(t('playlist.askDuet'), 'button--outline', (event) => onAsk(song, event.currentTarget), 'user-plus');
  button.disabled = asked;
  return button;
}

export async function askDuet(eventId, song, target, error) {
  showMessage(error, '');
  try {
    const { sent } = await submit('duetAsk', { eventId, itemId: song.id, name: song.title });
    askedDuets.add(song.id);
    toast(t(sent ? 'playlist.duetSent' : 'outbox.saved'));
  } catch (err) {
    if (err.status === 409) askedDuets.add(song.id); // already asked: show it as pending
    else if (err.status === 403) showMessage(error, t('playlist.notAccepted'));
    else showMessage(error, errorMessage(err));
  }
  if (askedDuets.has(song.id)) target.replaceWith(duetButton(song, () => {}));
}

// The inbox is for singers with a song in this event. Anyone else gets 403, and the section stays hidden.
export async function loadInbox(eventId, error, refresh) {
  const section = document.getElementById('inbox-section');
  try {
    const items = await api(`/api/events/${encodeURIComponent(eventId)}/playlist/duet-requests/`);
    section.hidden = items.length === 0;
    document.getElementById('inbox-count').textContent = String(items.length);
    document.getElementById('inbox').replaceChildren(...items.map((item) => inboxRow(item, eventId, error, refresh)));
  } catch (err) {
    if (!(err instanceof ApiError) || err.status !== 403) throw err;
    section.hidden = true;
  }
}

function inboxRow(item, eventId, error, refresh) {
  const who = el('p', '', el('strong', '', `@${item.requester_pseudo} `), span(t('playlist.wantsDuet')));
  const song = el('p', '', item.song_title);
  const answer = async (status, message) => {
    showMessage(error, '');
    try {
      const { sent } = await submit('duetAnswer', { eventId, itemId: item.id, name: item.song_title, body: { status } });
      toast(t(sent ? message : 'outbox.saved'));
      if (sent) await refresh();
      else actions.replaceChildren(waitingChip());
    } catch (err) {
      showMessage(error, errorMessage(err));
    }
  };
  const actions = el(
    'div',
    'inbox__actions',
    actionButton(t('playlist.decline'), 'button--outline', () => answer('declined', 'playlist.duetDeclined')),
    actionButton(t('playlist.accept'), 'button--filled', () => answer('accepted', 'playlist.duetAccepted')),
  );
  if (waitingChanges(eventId).some((c) => c.itemId === item.id)) actions.replaceChildren(waitingChip());
  return el('li', 'inbox__item', el('div', '', who, song), actions);
}
