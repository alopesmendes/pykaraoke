// Every event the caller signed up to, closed ones included.
import { api } from '../api.js';
import { boot } from '../ui/layout.js';
import { errorMessage, showMessage } from '../ui/feedback.js';
import { formatDate } from '../ui/format.js';
import { placementChip } from '../ui/dom.js';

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
      const item = document.createElement('li');
      const title = document.createElement('span');
      title.textContent = `${entry.title} · ${formatDate(entry.starts_at)}`;
      item.append(title, placementChip(entry.placement));
      list.append(item);
    }
  } catch (err) {
    showMessage(error, errorMessage(err));
  }
}
