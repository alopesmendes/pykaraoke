// Every event the caller signed up to, closed ones included.
import { api } from '../api.js';
import { boot, errorMessage, showMessage, formatDate } from '../ui.js';
import { t } from '../i18n.js';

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
      const status = document.createElement('span');
      status.className = 'status';
      status.textContent = t(`placement.${entry.placement}`);
      item.append(title, status);
      list.append(item);
    }
  } catch (err) {
    showMessage(error, errorMessage(err));
  }
}
