// Dates and durations in the current language.

import { t, localeTag, currentLang } from '../i18n.js';

// Dates in the current locale, 24-hour clock. Pass { timeZone } to override the browser's zone.
export function formatDate(value, options = {}) {
  return new Intl.DateTimeFormat(localeTag(), {
    dateStyle: 'medium',
    timeStyle: 'short',
    hour12: false,
    ...options,
  }).format(new Date(value));
}

// Song lengths and budgets: m:ss with tabular digits (see .duration in components.css).
export function formatDuration(seconds) {
  const minutes = Math.floor(seconds / 60);
  const rest = String(seconds % 60).padStart(2, '0');
  return `${minutes}:${rest}`;
}

// The exports write a day as "Ven. 19 déc." and a time as "20h30" in French.
export function formatDay(value, options = {}) {
  const text = new Intl.DateTimeFormat(localeTag(), {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    ...options,
  }).format(new Date(value));
  return text.charAt(0).toLocaleUpperCase(localeTag()) + text.slice(1);
}

export function formatTime(value, options = {}) {
  const text = new Intl.DateTimeFormat(localeTag(), {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
    ...options,
  }).format(new Date(value));
  return currentLang() === 'fr' ? text.replace(':', 'h') : text;
}

// "18 déc. · 20h30": a short date and a time, for deadlines.
export function formatShortDateTime(value, options = {}) {
  const day = new Intl.DateTimeFormat(localeTag(), { day: 'numeric', month: 'short', ...options }).format(new Date(value));
  return `${day} · ${formatTime(value, options)}`;
}

// Time left as its two largest units: "3j 12h", "1h 30 min", "45 min". null once it is over.
export function formatCountdown(ms) {
  if (ms <= 0) return null;
  const minutes = Math.floor(ms / 60000);
  const days = Math.floor(minutes / 1440);
  const hours = Math.floor((minutes % 1440) / 60);
  const rest = minutes % 60;
  let parts;
  if (days > 0) parts = [['days', days], ['hours', hours]];
  else if (hours > 0) parts = [['hours', hours], ['minutes', rest]];
  else parts = [['minutes', rest]];
  return parts
    .filter(([, n], i) => i === 0 || n > 0)
    .map(([unit, n]) => t(`time.${unit}`, { n }))
    .join(' ');
}

// A length in seconds as hours and minutes: "12 min", "1h 18 min".
export function formatSpan(seconds) {
  return formatCountdown(seconds * 1000) ?? t('time.minutes', { n: 0 });
}
