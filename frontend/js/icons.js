// Outline icons as inline SVG, drawn on a 24px grid. No icon font and no network request.
// Shapes are built with DOM calls (never markup strings), and every icon is hidden from screen
// readers: the text next to it, or the button's aria-label, carries the meaning.

const SVG_NS = 'http://www.w3.org/2000/svg';

// Each shape is "tag:values". circle = cx,cy,r. rect = x,y,w,h,rx. line = x1,y1,x2,y2.
const SHAPES = {
  mic: ['rect:9,3,6,11,3', 'path:M5 11a7 7 0 0 0 14 0M12 18v3'],
  search: ['circle:11,11,7', 'path:M20 20l-4-4'],
  block: ['circle:12,12,9', 'path:M5.6 5.6l12.8 12.8'],
  'calendar-check': ['rect:3,5,18,16,2', 'path:M3 10h18M8 3v4M16 3v4M9.5 15l2 2 3.5-4'],
  'user-x': ['circle:9,8,3.5', 'path:M2.5 20v-1a6 6 0 0 1 6-6h1a6 6 0 0 1 6 6v1M17 9l4 4M21 9l-4 4'],
  gavel: ['path:M14 3l7 7-3.5 3.5-7-7zM10.5 9.5L3 17l4 4 7.5-7.5M13 21h8'],
  calendar: ['rect:3,5,18,16,2', 'path:M3 10h18M8 3v4M16 3v4'],
  'calendar-x': ['rect:3,5,18,16,2', 'path:M3 10h18M8 3v4M16 3v4M10 14l4 4M14 14l-4 4'],
  history: ['path:M3 12a9 9 0 1 0 3-6.7L3 8M3 3v5h5M12 7v5l3 2'],
  pin: ['path:M12 21s-7-5.6-7-11a7 7 0 0 1 14 0c0 5.4-7 11-7 11z', 'circle:12,10,2.5'],
  group: ['circle:9,8,3', 'path:M3 20v-1a5 5 0 0 1 5-5h2a5 5 0 0 1 5 5v1', 'circle:17,9,2.5', 'path:M17 14a4 4 0 0 1 4 4v2'],
  'user-plus': ['circle:9,8,3.5', 'path:M2.5 20v-1a6 6 0 0 1 6-6h1a6 6 0 0 1 6 6v1M19 8v6M16 11h6'],
  user: ['circle:12,12,9', 'circle:12,10,3', 'path:M6.5 18.5a7 7 0 0 1 11 0'],
  person: ['circle:12,8,4', 'path:M4 21a8 8 0 0 1 16 0'],
  clock: ['circle:12,12,9', 'path:M12 7v5l3 2'],
  timer: ['circle:12,13,8', 'path:M12 9v4l2 2M9 2h6'],
  check: ['path:M5 12.5l4.5 4.5L19 7.5'],
  'check-circle': ['circle:12,12,9', 'path:M8 12.5l3 3 5-6'],
  cancel: ['circle:12,12,9', 'path:M9 9l6 6M15 9l-6 6'],
  circle: ['circle:12,12,9'],
  error: ['circle:12,12,9', 'path:M12 8v5M12 16.5v.01'],
  close: ['path:M6 6l12 12M18 6L6 18'],
  plus: ['path:M12 5v14M5 12h14'],
  minus: ['path:M5 12h14'],
  'arrow-left': ['path:M19 12H5M11 6l-6 6 6 6'],
  'chevron-left': ['path:M15 6l-6 6 6 6'],
  'chevron-right': ['path:M9 6l6 6-6 6'],
  'chevron-down': ['path:M6 9l6 6 6-6'],
  menu: ['path:M4 6h16M4 12h16M4 18h16'],
  star: ['polygon:12 3 14.7 9 21 9.6 16.2 13.8 17.7 20 12 16.7 6.3 20 7.8 13.8 3 9.6 9.3 9'],
  play: ['circle:12,12,9', 'path:M10 8.5l5.5 3.5-5.5 3.5z'],
  pause: ['circle:12,12,9', 'path:M10 9v6M14 9v6'],
  bars: ['path:M4 10v4M8 6v12M12 3v18M16 7v10M20 10v4'],
  logout: ['path:M10 4H5v16h5M15 8l4 4-4 4M19 12H9'],
  mail: ['rect:3,5,18,14,2', 'path:M3 7l9 6 9-6'],
  'mail-unread': ['path:M20 12v5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h8M3 8l8.5 5.5L15 11.3', 'circle:19,6,2.5'],
  lock: ['rect:5,11,14,10,2', 'path:M8 11V8a4 4 0 0 1 8 0v3'],
  send: ['path:M21 3L10 14M21 3l-7 18-4-7-7-4z'],
  refresh: ['path:M20 12a8 8 0 1 1-2.3-5.7M20 4v5h-5'],
  help: ['circle:12,12,9', 'path:M9.5 9.5a2.5 2.5 0 1 1 3.6 2.2c-.7.4-1.1 1-1.1 1.8M12 16.8v.01'],
  info: ['circle:12,12,9', 'path:M12 11v6M12 7.5v.01'],
  edit: ['path:M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4.5 4.5'],
  translate: ['path:M3 5h8M7 3v2M5 5c0 4 3 7 6 8M9 5c0 3-2 6-6 8M13 20l4-9 4 9M14.5 17h5'],
  moon: ['path:M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z'],
  sun: ['circle:12,12,4', 'path:M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4'],
  queue: ['path:M3 6h13M3 11h13M3 16h7', 'circle:17,18,2.5', 'path:M19.5 18V9'],
  eye: ['path:M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z', 'circle:12,12,3'],
  'eye-off': ['path:M3 3l18 18', 'path:M10.6 6.1A9.8 9.8 0 0 1 12 5c6.4 0 10 7 10 7a17 17 0 0 1-3 3.9M6.6 6.6A17 17 0 0 0 2 12s3.6 7 10 7a9.8 9.8 0 0 0 5.4-1.7'],
};

function shapeElement(spec) {
  const split = spec.indexOf(':');
  const tag = spec.slice(0, split);
  const values = spec.slice(split + 1);
  const el = document.createElementNS(SVG_NS, tag);
  const n = values.split(',');
  if (tag === 'path') el.setAttribute('d', values);
  else if (tag === 'polygon') el.setAttribute('points', values);
  else if (tag === 'circle') {
    el.setAttribute('cx', n[0]);
    el.setAttribute('cy', n[1]);
    el.setAttribute('r', n[2]);
  } else if (tag === 'rect') {
    ['x', 'y', 'width', 'height', 'rx'].forEach((name, i) => el.setAttribute(name, n[i]));
  }
  return el;
}

export function iconNames() {
  return Object.keys(SHAPES);
}

// Returns a new <svg class="icon">. Size comes from CSS (1.25em by default).
export function icon(name) {
  const shapes = SHAPES[name];
  if (!shapes) throw new Error(`unknown icon: ${name}`);
  const svg = document.createElementNS(SVG_NS, 'svg');
  svg.setAttribute('class', 'icon');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('focusable', 'false');
  svg.append(...shapes.map(shapeElement));
  return svg;
}

// Fills every <span data-icon="name"> under root. Static pages use this for their icons.
export function applyIcons(root = document) {
  for (const el of root.querySelectorAll('[data-icon]')) {
    el.replaceChildren(icon(el.dataset.icon));
  }
}
