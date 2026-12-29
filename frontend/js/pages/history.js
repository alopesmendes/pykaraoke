// Every event the caller signed up to, closed ones included.
import { api } from '../api.js';
import { boot } from '../ui/layout.js';
import { errorMessage, showMessage } from '../ui/feedback.js';
import { formatShortDateTime } from '../ui/format.js';
import { placementChip, el, span } from '../ui/dom.js';

const error = document.getElementById('error');
const empty = document.getElementById('empty');
const list = document.getElementById('history');

const profile = await boot();
if (profile) {
  try {
    const entries = await api('/api/me/participations/');
    empty.hidden = entries.length > 0;
    entries.sort((a, b) => b.starts_at.localeCompare(a.starts_at));
    for (const entry of entries) {
      const date = span(formatShortDateTime(entry.starts_at));
      date.className = 'duration';
      const link = el('a', 'link-row', date, span(entry.title));
      link.href = `event.html?id=${encodeURIComponent(entry.id)}`;
      list.append(el('li', '', link, placementChip(entry.placement)));
    }
  } catch (err) {
    showMessage(error, errorMessage(err));
  }
}
