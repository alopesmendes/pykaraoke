// The seat bar of an event: filled to the share of seats taken, labelled with the count.
import { el, statusChip } from './dom.js';
import { t } from '../i18n.js';

export function seatsTakenText(taken, capacity) {
  return t('seats.taken', { taken, capacity });
}

export function seatsLeftText(taken, capacity) {
  return t('seats.left', { n: Math.max(0, capacity - taken) });
}

// The seats left as a tag: full is red, a quarter or fewer left is amber, the rest is the normal colour.
const LOW_SHARE = 0.25;
export function seatsLeftChip(taken, capacity) {
  const left = Math.max(0, capacity - taken);
  const state = left === 0 ? 'refused' : left <= capacity * LOW_SHARE ? 'waiting' : 'accepted';
  return statusChip(state, 'group', seatsLeftText(taken, capacity));
}

// Fills an existing .progress element, so the detail page can reuse its markup.
export function fillSeats(bar, taken, capacity) {
  const percent = capacity ? Math.min(100, Math.round((taken / capacity) * 100)) : 0;
  bar.classList.add('seats-bar');
  bar.setAttribute('aria-valuemax', String(capacity));
  bar.setAttribute('aria-valuenow', String(taken));
  bar.setAttribute('aria-label', seatsTakenText(taken, capacity));
  bar.querySelector('.progress__bar').style.setProperty('--progress', `${percent}%`);
}

export function seatBar(taken, capacity) {
  const bar = el('div', 'progress', el('div', 'progress__bar'));
  bar.setAttribute('role', 'progressbar');
  bar.setAttribute('aria-valuemin', '0');
  fillSeats(bar, taken, capacity);
  return bar;
}
