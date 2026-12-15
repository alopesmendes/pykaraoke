// Duet requests for the playlist page: asking for a duet on someone else's song, and the inbox of
// requests on the caller's own songs (accept or decline).
import { api, ApiError } from '../api.js';
import { errorMessage, showMessage, actionButton } from '../ui.js';
import { t } from '../i18n.js';

// Duet asks sent this session, by song id. No endpoint lists them, so they live here only.
export const askedDuets = new Set();

// Returns the button label for a song's duet state, and disables the button when already asked.
export function duetButton(song, onAsk) {
  const asked = askedDuets.has(song.id);
  const button = actionButton(asked ? t('playlist.duetPending') : t('playlist.askDuet'), 'button--tonal', (event) =>
    onAsk(song, event.currentTarget),
  );
  button.disabled = asked;
  return button;
}

export async function askDuet(base, song, target, error) {
  showMessage(error, '');
  try {
    await api(`${base}/${song.id}/duet-requests/`, { method: 'POST' });
    askedDuets.add(song.id);
  } catch (err) {
    if (err.status === 409) askedDuets.add(song.id); // already asked: show it as pending
    else if (err.status === 403) showMessage(error, t('playlist.notAccepted'));
    else showMessage(error, errorMessage(err));
  }
  if (askedDuets.has(song.id)) {
    target.textContent = t('playlist.duetPending');
    target.disabled = true;
  }
}

// The inbox is for singers with a song in this event. Anyone else gets 403, and the section stays hidden.
export async function loadInbox(base, error, refresh) {
  const section = document.getElementById('inbox-section');
  try {
    const items = await api(`${base}/duet-requests/`);
    section.hidden = false;
    document.getElementById('inbox').replaceChildren(...items.map((item) => inboxRow(item, base, error, refresh)));
  } catch (err) {
    if (!(err instanceof ApiError) || err.status !== 403) throw err;
    section.hidden = true;
  }
}

function inboxRow(item, base, error, refresh) {
  const li = document.createElement('li');
  const text = document.createElement('span');
  text.textContent = t('playlist.duetAsk', { pseudo: item.requester_pseudo, song: item.song_title });
  const answers = document.createElement('div');
  answers.className = 'list-row-actions';
  const answer = async (status) => {
    showMessage(error, '');
    try {
      await api(`${base}/duet-requests/${item.id}/`, { method: 'PATCH', body: { status } });
      await refresh();
    } catch (err) {
      showMessage(error, errorMessage(err));
    }
  };
  answers.append(
    actionButton(t('playlist.accept'), 'button--filled', () => answer('accepted')),
    actionButton(t('playlist.decline'), 'button--tonal', () => answer('declined')),
  );
  li.append(text, answers);
  return li;
}
