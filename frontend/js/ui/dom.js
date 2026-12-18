// Small DOM helpers: paths, elements, buttons and status chips.
// Text is always written with textContent, so user data never becomes markup.

import { t } from '../i18n.js';
import { icon } from '../icons.js';

export function pageUrl(name) {
  const inAdmin = typeof location !== 'undefined' && location.pathname.includes('/admin/');
  return (inAdmin ? '../' : '') + name;
}

export function queryParam(name) {
  return new URLSearchParams(location.search).get(name);
}

export function el(tag, className, ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.append(...children);
  return node;
}

export function span(text) {
  const node = document.createElement('span');
  node.textContent = text;
  return node;
}

export function toolButton(label, ...children) {
  const button = el('button', 'tool', ...children);
  button.type = 'button';
  button.setAttribute('aria-label', label);
  return button;
}

// A pill button with a label, an optional icon name and a click handler.
export function actionButton(label, variant, onClick, iconName) {
  const button = el('button', `button ${variant}`);
  button.type = 'button';
  if (iconName) button.append(icon(iconName));
  button.append(span(label));
  button.addEventListener('click', onClick);
  return button;
}

const CHIP_ICON = { accepted: 'check-circle', waiting: 'clock', refused: 'cancel', none: 'circle' };

// state: accepted, waiting, refused or none (not signed up).
export function placementChip(state) {
  return statusChip(state, CHIP_ICON[state], t(`placement.${state}`));
}

// Any status pill: a state (sets the colour), an icon name and the text.
export function statusChip(state, iconName, text) {
  const chip = el('span', 'chip-status', icon(iconName), span(text));
  chip.dataset.state = state;
  return chip;
}
