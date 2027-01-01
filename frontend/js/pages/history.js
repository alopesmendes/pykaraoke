// Every event the caller signed up to, closed ones included, newest first. Filters: all, accepted, absent.
import { watchOutbox } from '../outbox.js';
import { boot } from '../ui/layout.js';
import { showSavedThenLive } from '../ui/saved-view.js';
import { formatDate } from '../ui/format.js';
import { placementChip, statusChip, el, span } from '../ui/dom.js';
import { icon } from '../icons.js';
import { localeTag, t } from '../i18n.js';

const error = document.getElementById('error');
const empty = document.getElementById('empty');
const list = document.getElementById('history');

let entries = [];
let filter = 'all';

function absent(entry) {
  return entry.intent === 'not_going';
}

function visible(entry) {
  if (filter === 'accepted') return entry.placement === 'accepted' && !absent(entry);
  if (filter === 'absent') return absent(entry);
  return true;
}

// The date tile: day number, then the short month in capitals ("16" / "JAN").
function dateTile(value) {
  const date = new Date(value);
  const day = new Intl.DateTimeFormat(localeTag(), { day: '2-digit' }).format(date);
  const month = new Intl.DateTimeFormat(localeTag(), { month: 'short' }).format(date).replace('.', '');
  return el('div', 'event-card__date',
    el('span', 'event-card__day', span(day)),
    el('span', 'event-card__month', span(month.toLocaleUpperCase(localeTag()))));
}

function linkButton(label, href, variant, iconName) {
  const link = el('a', `button ${variant}`, ...(iconName ? [icon(iconName)] : []), span(label));
  link.href = href;
  return link;
}

function card(entry) {
  const title = el('a', '', span(entry.title));
  title.href = `event.html?id=${encodeURIComponent(entry.id)}`;
  const chip = absent(entry)
    ? statusChip('none', 'cancel', t('intent.not_going'))
    : placementChip(entry.placement);
  const top = el('div', 'event-card__top', el('h2', '', title), chip);

  const when = el('p', 'meta counter', span(formatDate(entry.starts_at)));
  const actions = el('div', 'event-card__actions');
  if (entry.placement === 'accepted' && !absent(entry)) {
    actions.append(linkButton(t('history.playlist'), `playlist.html?id=${encodeURIComponent(entry.id)}`, 'button--tonal', 'queue'));
  } else {
    actions.append(linkButton(t('history.details'), `event.html?id=${encodeURIComponent(entry.id)}`, 'button--outline'));
  }

  const main = el('div', 'event-card__main', top, when);
  const body = el('div', 'event-card__body', main, actions);
  const classes = absent(entry) ? 'event-card event-card--history event-card--absent' : 'event-card event-card--history';
  return el('article', classes, dateTile(entry.starts_at), body);
}

function render() {
  const shown = entries.filter(visible);
  list.replaceChildren(...shown.map(card));
  empty.hidden = shown.length > 0;
}

document.querySelectorAll('.chips .chip').forEach((chip) => {
  chip.addEventListener('click', () => {
    filter = chip.dataset.filter;
    document.querySelectorAll('.chips .chip').forEach((c) => c.setAttribute('aria-pressed', String(c === chip)));
    render();
  });
});

const read = (get) => get('/api/me/participations/');

function draw(participations) {
  entries = participations.toSorted((a, b) => b.starts_at.localeCompare(a.starts_at));
  render();
}

const show = () => showSavedThenLive({ read, draw }, error);

const profile = await boot();
if (profile) {
  watchOutbox({ reload: show });
  await show();
}
