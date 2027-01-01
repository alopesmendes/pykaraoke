// One event: details, then sign up, change intent and guests, or cancel. Conflicts show inline.
import { api, ApiError } from '../api.js';
import { boot } from '../ui/layout.js';
import { queryParam, placementChip, statusChip } from '../ui/dom.js';
import { errorMessage, showMessage, openDialog, toast } from '../ui/feedback.js';
import { showSavedThenLive } from '../ui/saved-view.js';
import { formatShortDateTime, formatCountdown } from '../ui/format.js';
import { placeNode } from '../ui/place-link.js';
import { fillSeats, seatsLeftChip, seatsTakenText } from '../ui/seats.js';
import { MAX_GUESTS } from '../ui/event-defaults.js';
import { t } from '../i18n.js';

const error = document.getElementById('error');
const guestError = document.getElementById('guest-error');
const eventId = queryParam('id');
const path = `/api/events/${encodeURIComponent(eventId)}/participation/`;

let participation = null; // the caller's participation, or null before the first sign-up
let intent = 'going'; // what the switch shows, not saved until "Enregistrer"
let guests = 0;
let unsaved = false; // the person moved the switch or the guest count since the last save
let changes = 0; // sign-up changes the server accepted
// A guest reads the event: their place is on the sheet, so nothing here changes it.
let readOnly = false;

function setText(id, text) {
  document.getElementById(id).textContent = text;
}

function showCountdown(deadline) {
  const left = formatCountdown(new Date(deadline) - Date.now());
  const chip = left
    ? statusChip('waiting', 'timer', t('event.countdown', { time: left }))
    : statusChip('none', 'timer', t('event.deadlinePassed'));
  chip.id = 'countdown';
  document.getElementById('countdown').replaceWith(chip);
}

function drawEvent(event) {
  setText('event-title', event.title);
  document.getElementById('event-place').replaceChildren(placeNode(event.place));
  setText('event-starts', formatShortDateTime(event.starts_at));
  setText('event-duration', t('event.durationValue', { n: event.duration_minutes }));
  setText('event-capacity', t('event.seatsValue', { n: event.capacity }));
  setText('event-seats', seatsTakenText(event.seats_taken, event.capacity));
  document
    .getElementById('event-seats-left')
    .replaceChildren(seatsLeftChip(event.seats_taken, event.capacity));
  fillSeats(document.getElementById('event-seats-bar'), event.seats_taken, event.capacity);
  setText('event-deadline', formatShortDateTime(event.signup_deadline));
  showCountdown(event.signup_deadline);
  document.getElementById('playlist-link').href = `playlist.html?id=${encodeURIComponent(eventId)}`;
}

const eventPath = `/api/events/${encodeURIComponent(eventId)}/`;

// A 404 means not signed up. `undefined` means not known: saved data has no sign-up to show.
async function readParticipation(get) {
  const before = changes;
  try {
    const answer = await get(path);
    return changes === before ? answer : participation; // a change made meanwhile is newer than this answer
  } catch (err) {
    if (get !== api) return undefined;
    if (err.status !== 404) throw err;
    return null;
  }
}

async function read(get) {
  const event = await get(eventPath);
  return { event, participation: await readParticipation(get) };
}

function draw(data) {
  drawEvent(data.event);
  if (data.participation === undefined) return;
  participation = data.participation;
  render();
}

// After a change: the seats on this page, and the lists the other pages show first at the next visit.
async function refreshAfterChange() {
  try {
    drawEvent(await api(eventPath));
    await Promise.all([api(path), api('/api/events/'), api('/api/me/participations/')]);
  } catch {
    // The change itself is saved and shown. The next page load reads the rest.
  }
}

function drawControls() {
  document.getElementById('intent').setAttribute('aria-checked', String(intent === 'going'));
  document.getElementById('intent').disabled = readOnly;
  setText('guest-count', String(guests));
  document.getElementById('guest-minus').disabled = readOnly || guests <= 0;
  document.getElementById('guest-plus').disabled = readOnly || guests >= MAX_GUESTS;
  document.querySelector('#participation-section .panel__foot').hidden = readOnly;
}

// Going: the participation card and the playlist link. Not signed up, or not going: the sign-up card.
// A guest sees their placement, the playlist, and no sign-up card.
function render() {
  const active = participation !== null && participation.intent === 'going';
  const shown = readOnly ? participation !== null : active;
  document.getElementById('participation-section').hidden = !shown;
  document.getElementById('playlist-link').hidden = !active;
  document.getElementById('signup-section').hidden = readOnly || active;
  if (shown) {
    if (!unsaved) {
      intent = participation.intent;
      guests = participation.invites;
    }
    document.getElementById('placement').replaceChildren(placementChip(participation.placement));
    drawControls();
  }
}

// Sends the change. A 409 means the seats do not allow it: say so next to the control that caused it.
async function send(method, body, { done, conflict }) {
  showMessage(error, '');
  guestError.hidden = true;
  try {
    participation = await api(path, { method, body });
    changes += 1;
    unsaved = false;
    render();
    toast(t(done));
    refreshAfterChange();
  } catch (err) {
    if (err instanceof ApiError && err.status === 409) {
      if (conflict === 'guests') guestError.hidden = false;
      else showMessage(error, t('event.conflictSignup'));
    } else {
      showMessage(error, errorMessage(err));
    }
  }
}

// The switch is "Je viens" (on) or not going (off); Enregistrer saves it.
document.getElementById('intent').addEventListener('click', () => {
  intent = intent === 'going' ? 'not_going' : 'going';
  unsaved = true;
  drawControls();
});

document.getElementById('guest-minus').addEventListener('click', () => {
  guests = Math.max(0, guests - 1);
  unsaved = true;
  guestError.hidden = true;
  drawControls();
});

document.getElementById('guest-plus').addEventListener('click', () => {
  guests = Math.min(MAX_GUESTS, guests + 1);
  unsaved = true;
  guestError.hidden = true;
  drawControls();
});

document.getElementById('save').addEventListener('click', () => {
  send('PATCH', { intent, invites: guests }, { done: 'event.saved', conflict: 'guests' });
});

const cancelDialog = document.getElementById('cancel-dialog');
document.getElementById('cancel').addEventListener('click', async () => {
  if ((await openDialog(cancelDialog)) === 'confirm') {
    await send('PATCH', { intent: 'not_going' }, { done: 'event.cancelled', conflict: 'guests' });
  }
});

// First sign-up creates the participation; coming back after a cancel only flips the intent.
document.getElementById('signup').addEventListener('click', () => {
  if (participation) send('PATCH', { intent: 'going' }, { done: 'event.saved', conflict: 'signup' });
  else send('POST', { invites: 0 }, { done: 'event.saved', conflict: 'signup' });
});

const profile = await boot();
if (profile) {
  readOnly = profile.role === 'guest';
  if (!eventId) showMessage(error, t('error.notFound'));
  else await showSavedThenLive({ read, draw }, error);
}
