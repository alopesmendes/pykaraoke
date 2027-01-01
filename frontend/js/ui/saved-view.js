// Shows a page's last known data at once, then the live data. While the server wakes up, the page is usable
// instead of blank.

import { api } from '../api.js';
import { eraseSaved, readSaved } from '../data-cache.js';
import { SAVED_NOTICE_MS } from '../config.js';
import { actionButton, el, span } from './dom.js';
import { errorMessage, hideOutagePanel, isOutage, showMessage, showOutagePanel } from './feedback.js';
import { formatShortDateTime } from './format.js';
import { t } from '../i18n.js';

class NotSaved extends Error {}

// Runs `read` on saved data only. Returns { data, savedAt, paths } with the oldest date, or null when a part is
// missing.
export async function readAllSaved(read) {
  let savedAt = Infinity;
  const paths = [];
  const get = async (path) => {
    const entry = readSaved(path);
    if (!entry) throw new NotSaved();
    savedAt = Math.min(savedAt, entry.savedAt);
    paths.push(path);
    return entry.data;
  };
  try {
    return { data: await read(get), savedAt, paths };
  } catch (err) {
    if (err instanceof NotSaved) return null;
    throw err;
  }
}

// `read(get)` returns the page's data, asking for each path through `get`. `draw(data)` puts it on the page.
// Live data is drawn only when it differs, so a page that has not changed is left alone.
export async function showSavedThenLive({ read, draw }, error) {
  const again = () => showSavedThenLive({ read, draw }, error);
  showMessage(error, '');
  const saved = await readAllSaved(read);
  if (saved) draw(saved.data);
  const notice = saved ? savedNotice(saved.savedAt, again) : null;
  try {
    const live = await read(api);
    notice?.remove();
    if (!saved || JSON.stringify(live) !== JSON.stringify(saved.data)) draw(live);
  } catch (err) {
    if (notice && isOutage(err)) {
      notice.fail();
      return;
    }
    notice?.remove();
    if (saved && [403, 404].includes(err.status)) {
      // The server refuses what is on screen: erase it all, and open the page again without it.
      saved.paths.forEach(eraseSaved);
      location.reload();
    } else if (!showOutagePanel(err, again)) showMessage(error, errorMessage(err));
  }
}

// The line that dates the saved data. It waits a moment first, so an awake server never makes it flash.
function savedNotice(savedAt, retry) {
  const date = formatShortDateTime(new Date(savedAt).toISOString());
  const text = span(t('notice.savedUpdating', { date }));
  const line = el('div', 'hint saved-notice', text);
  line.setAttribute('role', 'status');
  const show = () => document.querySelector('.site-main').prepend(line);
  const timer = setTimeout(show, SAVED_NOTICE_MS);
  return {
    remove() {
      clearTimeout(timer);
      line.remove();
    },
    fail() {
      clearTimeout(timer);
      text.textContent = t('notice.savedStale', { date });
      line.append(actionButton(t('unavailable.retry'), 'button--text', () => {
        line.remove();
        retry();
      }));
      show();
    },
  };
}
