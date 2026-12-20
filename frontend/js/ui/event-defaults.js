// What the admin create form starts with. The API applies the same defaults when a field is left out;
// this only saves the admin from retyping them.

export const MAX_GUESTS = 3;

// The coming Saturday at 18h00 in the browser's local time. On a Saturday at or after 18h00, the next one.
export function nextSaturdayEvening(now = new Date()) {
  const start = new Date(now);
  start.setHours(18, 0, 0, 0);
  start.setDate(start.getDate() + ((6 - start.getDay() + 7) % 7));
  if (start <= now) start.setDate(start.getDate() + 7);
  return start;
}

// The value format of an <input type="datetime-local">: local wall-clock time, no offset.
export function toDatetimeLocal(date) {
  const pad = (n) => String(n).padStart(2, '0');
  const day = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  return `${day}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

// The event an admin most likely means: the next one still open, else the one closest to today.
// `events` come from GET /api/admin/events/, each with `starts_at` and `is_closed`. Null when empty.
export function closestEvent(events, now = new Date()) {
  const start = (event) => new Date(event.starts_at).getTime();
  const open = events.filter((event) => !event.is_closed).sort((a, b) => start(a) - start(b));
  if (open.length > 0) return open[0];
  const distance = (event) => Math.abs(start(event) - now.getTime());
  return events.reduce((best, event) => (!best || distance(event) < distance(best) ? event : best), null);
}
