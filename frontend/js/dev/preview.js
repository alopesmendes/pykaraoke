// Sample answers for preview mode (see config.js): the admin pages and the header, with no backend and no sign-in.
// Loaded only when preview mode is on. Writes are accepted and change nothing, so a page shows the same data again.

const NOW = Date.UTC(2027, 0, 1, 12);
const DAY = 86_400_000;

const USERS = Array.from({ length: 45 }, (_, i) => ({
  id: `00000000-0000-4000-8000-${String(i).padStart(12, '0')}`,
  pseudo: `user${i}`,
  fullname: `Utilisateur Numéro ${i}`,
  created_at: new Date(NOW + i * DAY).toISOString(),
  karaoke_count: i % 7,
  is_globally_banned: i % 9 === 2,
  is_staff: i === 0,
}));

const EVENTS = [
  { id: 'e1', title: 'Soirée J-Pop & Années 90', place: 'Chez Marie', starts_at: '2027-01-19T19:30:00Z', capacity: 12, seats_taken: 4, is_closed: false },
  { id: 'e2', title: 'Spéciale Disney & Pixar', place: 'Chez Marie', starts_at: '2027-01-26T19:00:00Z', capacity: 12, seats_taken: 9, is_closed: false },
  { id: 'e3', title: 'Nouvel An Karaoké', place: 'Le Studio', starts_at: '2026-12-31T20:00:00Z', capacity: 8, seats_taken: 8, is_closed: true },
];

const DASHBOARD = {
  users: USERS.length,
  globally_banned_users: USERS.filter((u) => u.is_globally_banned).length,
  open_events: 2,
  closed_events: 1,
  signups: { going: 5, waiting: 2, not_going: 1, refused: 0 },
  event_bans: 1,
};

function userPage(params) {
  const search = (params.get('search') ?? '').toLowerCase();
  const size = Number(params.get('page_size') ?? 20);
  const page = Number(params.get('page') ?? 1);
  const matching = USERS.filter(
    (u) => `${u.pseudo} ${u.fullname}`.toLowerCase().includes(search)
      && (params.get('status') !== 'globally_banned' || u.is_globally_banned),
  );
  const eventStatuses = ['going', 'waiting', 'not_going', 'refused', 'not_signed_up'];
  const results = matching.slice((page - 1) * size, page * size).map((u) => ({
    ...u,
    event_status: params.get('event_id') ? (u.is_globally_banned ? 'banned' : eventStatuses[u.karaoke_count % 5]) : null,
  }));
  return { count: matching.length, page, page_size: size, results };
}

function userDetail(user) {
  return {
    ...user,
    events: [
      { event_id: 'e1', title: EVENTS[0].title, starts_at: EVENTS[0].starts_at, intent: 'going', invites: 1, placement: 'accepted', is_banned: false },
      { event_id: 'e2', title: EVENTS[1].title, starts_at: EVENTS[1].starts_at, intent: 'not_going', invites: 0, placement: 'waiting', is_banned: true },
      { event_id: 'e3', title: EVENTS[2].title, starts_at: EVENTS[2].starts_at, intent: null, invites: 0, placement: null, is_banned: true },
    ],
  };
}

function answer(path, method) {
  const url = new URL(path, 'http://preview.invalid');
  if (method !== 'GET') return { status: 200, body: {} };
  if (url.pathname === '/api/me/') return { status: 200, body: { pseudo: 'camille_l', fullname: 'Camille Laurent', is_staff: true } };
  if (url.pathname === '/api/admin/dashboard/') return { status: 200, body: DASHBOARD };
  if (url.pathname === '/api/admin/events/') return { status: 200, body: EVENTS };
  if (url.pathname === '/api/admin/participants/') return { status: 200, body: userPage(url.searchParams) };
  const one = url.pathname.match(/^\/api\/admin\/participants\/([^/]+)\/$/);
  if (one) {
    const user = USERS.find((u) => u.id === one[1]);
    return user ? { status: 200, body: userDetail(user) } : { status: 404, body: { detail: 'Not found.' } };
  }
  return { status: 404, body: { detail: 'Preview mode has no sample data for this route.' } };
}

export function previewResponse(path, method = 'GET') {
  const { status, body } = answer(path, method);
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
}
