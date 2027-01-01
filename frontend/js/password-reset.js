// The reset link's token, and the text key of each reset answer. No DOM, so scripts/password-reset.test.mjs runs it.
//
// The link is `reset-password.html#token=<token>`. The token sits after the #, so the browser never sends it
// to a server, and the reset page removes it from the address bar as soon as it reads it.

// The API makes 43 URL-safe characters (secrets.token_urlsafe(32)). The range only rejects junk.
const TOKEN_SHAPE = /^[A-Za-z0-9_-]{20,128}$/;

// The token from a location hash, or null when the hash does not carry a well-formed one.
export function tokenFromHash(hash) {
  const match = /^#token=([^&#]*)$/.exec(hash ?? '');
  if (!match) return null;
  return TOKEN_SHAPE.test(match[1]) ? match[1] : null;
}

// The text key for a reset error the API names in `code`, or null when the code means nothing here.
export function resetErrorKey(code) {
  const keys = { invalid_token: 'reset.invalidLink', invalid_password: 'reset.invalidPassword' };
  return keys[code] ?? null;
}
