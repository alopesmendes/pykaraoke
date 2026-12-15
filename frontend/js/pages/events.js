// Open events. The "Inscrit" chip keeps the events the caller signed up to.
import { api } from '../api.js';
import { boot, errorMessage, showMessage, formatDate } from '../ui.js';
import { t } from '../i18n.js';

const error = document.getElementById('error');
const empty = document.getElementById('empty');
const list = document.getElementById('list');

let events = [];
let signedIds = new Set();
let filter = 'all';

function card(event) {
  const link = document.createElement('a');
  link.className = 'card';
  link.href = `event.html?id=${encodeURIComponent(event.id)}`;
  const title = document.createElement('h3');
  title.textContent = event.title;
  const detail = document.createElement('p');
  detail.textContent = `${event.place} · ${formatDate(event.starts_at)}`;
  link.append(title, detail);
  if (signedIds.has(event.id)) {
    const status = document.createElement('span');
    status.className = 'status';
    status.textContent = t('events.signedBadge');
    link.append(status);
  }
  return link;
}

function render() {
  const shown = events.filter((e) => filter === 'all' || signedIds.has(e.id));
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

const profile = await boot();
if (profile) {
  try {
    const [open, mine] = await Promise.all([api('/api/events/'), api('/api/me/participations/')]);
    events = open;
    signedIds = new Set(mine.map((p) => p.id));
    render();
  } catch (err) {
    showMessage(error, errorMessage(err));
  }
}
