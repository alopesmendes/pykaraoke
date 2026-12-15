// Base URL of the JSON API, chosen by the host serving the frontend. Change it here only.
const API_BY_HOST = {
  'pykaraoke-web-dev.onrender.com': 'https://pykaraoke-dev.onrender.com',
};

// Any other host (localhost, a LAN IP) talks to the local backend.
export const API_BASE = API_BY_HOST[globalThis.location?.hostname] ?? 'http://localhost:8000';
