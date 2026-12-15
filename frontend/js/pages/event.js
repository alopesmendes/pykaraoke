// One event: sign up, then change intent or invites, or cancel. Conflicts are shown inline.
import { api, ApiError } from '../api.js';
import { boot, queryParam, errorMessage, showMessage, formatDate } from '../ui.js';
import { t } from '../i18n.js';

const error = document.getElementById('error');
const eventId = queryParam('id');

function showPlacement(part) {
  document.getElementById('signup-section').hidden = true;
  document.getElementById('participation-section').hidden = false;
  const chip = document.getElementById('placement');
  chip.textContent = t(`placement.${part.placement}`);
  document.getElementById('intent').value = part.intent;
  document.getElementById('change-invites').value = part.invites;
  document.getElementById('playlist-link').href = `playlist.html?id=${encodeURIComponent(eventId)}`;
}

async function loadEvent() {
  const event = await api(`/api/events/${encodeURIComponent(eventId)}/`);
  document.getElementById('event-title').textContent = event.title;
  document.getElementById('event-place').textContent = event.place;
  document.getElementById('event-starts').textContent = formatDate(event.starts_at);
  document.getElementById('event-deadline').textContent = formatDate(event.signup_deadline);
  document.getElementById('event-capacity').textContent = String(event.capacity);
  return event;
}

async function loadParticipation() {
  try {
    showPlacement(await api(`/api/events/${encodeURIComponent(eventId)}/participation/`));
  } catch (err) {
    if (err.status !== 404) throw err;
    document.getElementById('signup-section').hidden = false;
  }
}

async function changeParticipation(body, conflictKey) {
  showMessage(error, '');
  try {
    const part = await api(`/api/events/${encodeURIComponent(eventId)}/participation/`, {
      method: 'PATCH',
      body,
    });
    showPlacement(part);
  } catch (err) {
    showMessage(error, err instanceof ApiError && err.status === 409 ? t(conflictKey) : errorMessage(err));
  }
}

document.getElementById('signup-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  showMessage(error, '');
  const invites = Number(document.getElementById('signup-invites').value || 0);
  try {
    const part = await api(`/api/events/${encodeURIComponent(eventId)}/participation/`, {
      method: 'POST',
      body: { invites },
    });
    showPlacement(part);
  } catch (err) {
    showMessage(error, err instanceof ApiError && err.status === 409 ? t('event.conflictSignup') : errorMessage(err));
  }
});

document.getElementById('change-form').addEventListener('submit', (event) => {
  event.preventDefault();
  changeParticipation(
    {
      intent: document.getElementById('intent').value,
      invites: Number(document.getElementById('change-invites').value),
    },
    'event.overCapacity',
  );
});

document.getElementById('cancel').addEventListener('click', () => {
  changeParticipation({ intent: 'not_going' }, 'event.overCapacity');
});

const profile = await boot();
if (profile) {
  if (!eventId) {
    showMessage(error, t('error.notFound'));
  } else {
    try {
      await loadEvent();
      await loadParticipation();
    } catch (err) {
      showMessage(error, errorMessage(err));
    }
  }
}
