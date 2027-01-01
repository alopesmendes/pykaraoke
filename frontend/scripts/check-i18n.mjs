// Fails (exit 1) when the translation files and the pages disagree:
//  - a key used in js/ or in a page's data-i18n attributes is missing from fr.json or ja.json;
//  - a key exists in one locale file but not the other.
// Run: node frontend/scripts/check-i18n.mjs   (or npm run i18n from frontend/)

import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

const FRONTEND = fileURLToPath(new URL('..', import.meta.url));
const read = (rel) => readFileSync(join(FRONTEND, rel), 'utf8');
const readJson = (rel) => JSON.parse(read(rel));

// Namespaces the code uses. A string literal in js/ counts as a key only if it starts with one of these.
const NAMESPACES = [
  'nav', 'signin', 'signup', 'events', 'event', 'playlist', 'history', 'admin',
  'roster', 'participant', 'field', 'common', 'error', 'placement', 'intent', 'title',
  'theme', 'footer', 'account', 'lang', 'menu', 'time', 'verify', 'notice', 'unavailable',
  'forgot', 'reset', 'seats', 'guest', 'outbox',
];
const LITERAL_KEY = new RegExp(`['"\`]((?:${NAMESPACES.join('|')})\\.[A-Za-z][A-Za-z.]*)['"\`]`, 'g');

// Keys built at run time: t(`prefix.${value}`). Every possible value is listed here.
const DYNAMIC = {
  placement: ['accepted', 'waiting', 'refused', 'none'],
  intent: ['going', 'not_going'],
  time: ['days', 'hours', 'minutes'],
  error: ['validation', 'unauthorized', 'forbidden', 'notFound', 'conflict', 'server', 'network', 'unavailable'],
};
const DYNAMIC_PREFIX = /`(placement|intent|error|time)\.\$\{/g;

const jsFiles = [
  ...readdirSync(join(FRONTEND, 'js')).filter((f) => f.endsWith('.js')).map((f) => `js/${f}`),
  ...readdirSync(join(FRONTEND, 'js/pages')).filter((f) => f.endsWith('.js')).map((f) => `js/pages/${f}`),
  ...readdirSync(join(FRONTEND, 'js/ui')).filter((f) => f.endsWith('.js')).map((f) => `js/ui/${f}`),
];
const pageFiles = [
  ...readdirSync(FRONTEND).filter((f) => f.endsWith('.html')),
  ...readdirSync(join(FRONTEND, 'admin')).filter((f) => f.endsWith('.html')).map((f) => `admin/${f}`),
];

const used = new Map(); // key -> where it was found
const FILE_NAME = /\.(html|js|mjs|json)$/;
const note = (key, where) => {
  if (FILE_NAME.test(key)) return; // "events.html" is a page, not a key
  if (!used.has(key)) used.set(key, where);
};

for (const file of jsFiles) {
  const source = read(file);
  for (const match of source.matchAll(LITERAL_KEY)) note(match[1], file);
  for (const match of source.matchAll(DYNAMIC_PREFIX)) {
    for (const value of DYNAMIC[match[1]]) note(`${match[1]}.${value}`, file);
  }
}

for (const file of pageFiles) {
  const source = read(file);
  for (const match of source.matchAll(/data-i18n="([^"]+)"/g)) note(match[1], file);
  for (const match of source.matchAll(/data-i18n-attr="([^"]+)"/g)) {
    for (const pair of match[1].split(' ')) note(pair.split(':')[1], file);
  }
}

const fr = readJson('locales/fr.json');
const ja = readJson('locales/ja.json');
const problems = [];

for (const [key, where] of used) {
  if (!(key in fr)) problems.push(`missing in fr.json: ${key}  (used in ${where})`);
  if (!(key in ja)) problems.push(`missing in ja.json: ${key}  (used in ${where})`);
}
for (const key of Object.keys(fr)) {
  if (!(key in ja)) problems.push(`in fr.json but not ja.json: ${key}`);
}
for (const key of Object.keys(ja)) {
  if (!(key in fr)) problems.push(`in ja.json but not fr.json: ${key}`);
}

const unused = Object.keys(fr).filter((key) => !used.has(key));
for (const key of unused) console.warn(`warning: not found by the scan (check the key or the scan): ${key}`);

if (problems.length) {
  console.error(`check-i18n: ${problems.length} problem(s)`);
  for (const line of problems) console.error('  ' + line);
  process.exit(1);
}
console.log(`check-i18n: ${used.size} keys used, ${Object.keys(fr).length} in each locale, all match.`);
