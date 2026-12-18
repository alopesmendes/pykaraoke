// Duet requests for the playlist page: asking for a duet on someone else's song, and the inbox of
// requests on the caller's own songs (accept or decline).
import { api, ApiError } from '../api.js';
import { errorMessage, showMessage, toast } from '../ui/feedback.js';
import { actionButton, el, span } from '../ui/dom.js';
import { t } from '../i18n.js';

// Duet asks sent this session, by song id. No endpoint lists them, so they live here only.
export const askedDuets = new Set();

// The duet button for one song. Once asked, it stays disabled and shows a check.
export function duetButton(song, onAsk) {
  const asked = askedDuets.has(song.id);
  const button = asked
    ? actionButton(t('playlist.duetPending'), 'button--tonal', () => {}, 'check')
    : actionButton(t('playlist.askDuet'), 'button--outline', (event) => onAsk(song, event.currentTarget), 'user-plus');
  button.disabled = asked;
  return button;
}

export async function askDuet(base, song, target, error) {
  showMessage(error, '');
  try {
    await api(`${base}/${song.id}/duet-requests/`, { method: 'POST' });
    askedDuets.add(song.id);
    toast(t('playlist.duetSent'));
  } catch (err) {
    if (err.status === 409) askedDuets.add(song.id); // already asked: show it as pending
    else if (err.status === 403) showMessage(error, t('playlist.notAccepted'));
    else showMessage(error, errorMessage(err));
  }
  if (askedDuets.has(song.id)) target.replaceWith(duetButton(song, () => {}));
}

// The inbox is for singers with a song in this event. Anyone else gets 403, and the section stays hidden.
export async function loadInbox(base, error, refresh) {
  const section = document.getElementById('inbox-section');
  try {
    const items = await api(`${base}/duet-requests/`);
    section.hidden = items.length === 0;
    document.getElementById('inbox-count').textContent = String(items.length);
    document.getElementById('inbox').replaceChildren(...items.map((item) => inboxRow(item, base, error, refresh)));
  } catch (err) {
    if (!(err instanceof ApiError) || err.status !== 403) throw err;
    section.hidden = true;
  }
}

function inboxRow(item, base, error, refresh) {
  const who = el('p', '', el('strong', '', `@${item.requester_pseudo} `), span(t('playlist.wantsDuet')));
  const song = el('p', '', item.song_title);
  const answer = async (status, message) => {
    showMessage(error, '');
    try {
      await api(`${base}/duet-requests/${item.id}/`, { method: 'PATCH', body: { status } });
      toast(t(message));
      await refresh();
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
  return el('li', 'inbox__item', el('div', '', who, song), actions);
}
