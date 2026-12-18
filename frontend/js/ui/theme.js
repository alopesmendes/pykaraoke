// Light or dark: the saved choice wins, otherwise the system setting applies (see tokens.css).

import { t } from '../i18n.js';
import { icon } from '../icons.js';
import { toolButton } from './dom.js';

const THEME_KEY = 'pykaraoke.theme';

export function initTheme() {
  const saved = localStorage.getItem(THEME_KEY);
  if (saved) document.documentElement.dataset.theme = saved;
}

function currentTheme() {
  const set = document.documentElement.dataset.theme;
  if (set) return set;
  const dark = globalThis.matchMedia?.('(prefers-color-scheme: dark)')?.matches;
  return dark ? 'dark' : 'light';
}

export function themeButton() {
  const button = toolButton(t('theme.toggle'));
  const draw = () => button.replaceChildren(icon(currentTheme() === 'dark' ? 'sun' : 'moon'));
  draw();
  button.addEventListener('click', () => {
    const next = currentTheme() === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    localStorage.setItem(THEME_KEY, next);
    draw();
  });
  return button;
}
