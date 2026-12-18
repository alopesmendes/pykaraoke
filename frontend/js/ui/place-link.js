// The place is a Google Maps link for now, so it is shown as a link. Anything that is not an
// http(s) URL (a plain address, or javascript:) stays plain text: user data never becomes a link target.

export function placeUrl(place) {
  try {
    const url = new URL(place);
    return url.protocol === 'https:' || url.protocol === 'http:' ? url.href : null;
  } catch {
    return null;
  }
}

export function placeNode(place) {
  const href = placeUrl(place);
  if (href === null) return document.createTextNode(place);
  const link = document.createElement('a');
  link.href = href;
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  link.textContent = place;
  return link;
}
