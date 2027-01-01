// Open events as date-anchored cards. Filters: all, mine (any sign-up), signed (accepted or waiting).
import { watchOutbox } from '../outbox.js';
import { boot } from '../ui/layout.js';
import { showSavedThenLive } from '../ui/saved-view.js';
import { formatDay, formatTime, formatShortDateTime } from '../ui/format.js';
import { placementChip, el, span } from '../ui/dom.js';
import { seatBar, seatsLeftChip, seatsTakenText } from '../ui/seats.js';
import { icon } from '../icons.js';
import { t } from '../i18n.js';

const error = document.getElementById('error');
const empty = document.getElementById('empty');
const list = document.getElementById('list');

let events = [];
let mine = new Map(); // event id -> the caller's participation
let filter = 'all';

// What the card shows: a signed-up, going participant has a placement; anyone else is "none".
function stateOf(eventId) {
  const part = mine.get(eventId);
  return !part || part.intent === 'not_going' ? 'none' : part.placement;
}

function card(event) {
  const link = el('a', 'event-card');
  link.href = `event.html?id=${encodeURIComponent(event.id)}`;

  const date = el('div', 'event-card__date', icon('calendar'), span(formatDay(event.starts_at)));
  const time = span(formatTime(event.starts_at));
  time.className = 'duration';
  date.append(time);

  const top = el('div', 'event-card__top', el('h2', '', event.title), placementChip(stateOf(event.id)));

  const place = el('p', 'meta', icon('pin'), span(event.place));
  const taken = event.seats_taken;
  const seats = el(
    'span',
    'meta counter seats-count',
    icon('group'),
    span(seatsTakenText(taken, event.capacity)),
    seatsLeftChip(taken, event.capacity),
  );
  const deadline = span(t('events.deadline', { date: formatShortDateTime(event.signup_deadline) }));
  deadline.className = 'counter';
  const meta = el(
    'div',
    'event-card__meta',
    place,
    el('div', 'meta meta--group', seats, deadline),
    seatBar(taken, event.capacity),
  );

  link.append(date, el('div', 'event-card__body', top, meta));
  return link;
}

function visible(event) {
  if (filter === 'mine') return mine.has(event.id);
  if (filter === 'signed') return ['accepted', 'waiting'].includes(stateOf(event.id));
  return true;
}

function render() {
  const shown = events.filter(visible);
  list.replaceChildren(...shown.map(card));
  empty.hidden = shown.length > 0;
}

document.querySelectorAll('.chip').forEach((chip) => {
  chip.addEventListener('click', () => {
    filter = chip.dataset.filter;
    document.querySelectorAll('.chip').forEach((c) => c.setAttribute('aria-pressed', String(c === chip)));
    render();
  });
});

async function read(get) {
  const [open, participations] = await Promise.all([get('/api/events/'), get('/api/me/participations/')]);
  return { open, participations };
}

function draw({ open, participations }) {
  events = open;
  mine = new Map(participations.map((p) => [p.id, p]));
  render();
}

const show = () => showSavedThenLive({ read, draw }, error);

const profile = await boot();
if (profile) {
  watchOutbox({ reload: show });
  await show();
}
