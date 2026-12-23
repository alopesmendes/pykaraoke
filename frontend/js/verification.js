// What the verification page works out from the API's answers. No DOM here, so node tests can run it.
//
// The server decides every rule (lifetime, tries, re-sends). This file only turns its dates and
// counts into what the page shows. The 6-digit check below only enables the button: the server
// still refuses anything else with the same answer as a wrong code.

// The `code` the API puts in an error body, and the text key that explains it.
const ERROR_KEYS = {
  invalid_contact: 'verify.error.invalidContact',
  invalid_code: 'verify.error.invalidCode',
  too_many_codes: 'verify.error.tooManyCodes',
  no_resend_left: 'verify.error.noResendLeft',
  code_not_sent: 'verify.error.codeNotSent',
  channel_unavailable: 'verify.error.channelUnavailable',
};

// The text key for an ApiError, or null when the page has no special wording for it.
export function errorKey(err) {
  return ERROR_KEYS[err?.code] ?? null;
}

// Whole seconds from `now` until `isoDate`, never below 0. A missing date counts as already past.
export function secondsUntil(isoDate, now = Date.now()) {
  if (!isoDate) return 0;
  return Math.max(0, Math.ceil((Date.parse(isoDate) - now) / 1000));
}

// A code is live when the server gave an expiry that has not come yet.
export function hasLiveCode(status, now = Date.now()) {
  return secondsUntil(status?.expires_at, now) > 0;
}

// What the resend button shows: hidden when no re-send is left, else waiting or ready.
export function resendState(status, now = Date.now()) {
  if (status.resends_left <= 0) return { visible: false, wait: 0 };
  return { visible: true, wait: secondsUntil(status.resend_at, now) };
}

export function isCodeShape(text) {
  return /^[0-9]{6}$/.test(text);
}
