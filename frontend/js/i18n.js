// Translations. French is the source and the fallback; Japanese is the second language.
// Messages are JSON files in locales/, loaded through import attributes, so no fetch() is needed.
//
// Markup: data-i18n="key" sets textContent;
//         data-i18n-attr="aria-label:key" sets an attribute (several pairs separated by spaces).

const STORAGE_KEY = 'pykaraoke.lang';
const DEFAULT_LANG = 'fr';
const SUPPORTED = ['fr', 'ja'];
const LOCALE_TAG = { fr: 'fr-FR', ja: 'ja-JP' };

const loaders = {
  fr: () => import('../locales/fr.json', { with: { type: 'json' } }),
  ja: () => import('../locales/ja.json', { with: { type: 'json' } }),
};

const messages = {};
let current = DEFAULT_LANG;

export function setMessages(lang, dict) {
  messages[lang] = dict;
}

export function currentLang() {
  return current;
}

export function localeTag() {
  return LOCALE_TAG[current];
}

// Looks up a key in the current language, then in French. Fills {name} placeholders.
export function t(key, vars = {}) {
  const text = messages[current]?.[key] ?? messages[DEFAULT_LANG]?.[key] ?? key;
  return text.replace(/\{(\w+)\}/g, (whole, name) => (name in vars ? String(vars[name]) : whole));
}

async function ensure(lang) {
  if (!messages[lang]) {
    const mod = await loaders[lang]();
    setMessages(lang, mod.default);
  }
}

export async function loadLang(lang) {
  const chosen = SUPPORTED.includes(lang) ? lang : DEFAULT_LANG;
  await ensure(DEFAULT_LANG);
  await ensure(chosen);
  current = chosen;
  return chosen;
}

export function applyTranslations(root = document) {
  for (const el of root.querySelectorAll('[data-i18n]')) {
    el.textContent = t(el.dataset.i18n);
  }
  for (const el of root.querySelectorAll('[data-i18n-attr]')) {
    for (const pair of el.dataset.i18nAttr.split(' ')) {
      const [attr, key] = pair.split(':');
      el.setAttribute(attr, t(key));
    }
  }
  document.documentElement.lang = current;
}

// Called once per page. Uses the saved choice, else French.
export async function initLang() {
  const saved = localStorage.getItem(STORAGE_KEY);
  await loadLang(saved ?? DEFAULT_LANG);
  applyTranslations();
  return current;
}

// The language switcher calls this. Pages listen for 'langchange' to redraw dynamic content.
export async function setLang(lang) {
  localStorage.setItem(STORAGE_KEY, lang);
  await loadLang(lang);
  applyTranslations();
  document.dispatchEvent(new CustomEvent('langchange', { detail: { lang: current } }));
}
