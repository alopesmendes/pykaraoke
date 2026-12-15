// The sign-up password rules, the same as the API (domain/karaoke/entities.py).
// The server has the final say; this only drives the live checklist.

const MIN = 8;
const MAX = 128;

// Length is counted in characters, as Python does, not in UTF-16 units.
export function passwordRules(password) {
  const chars = [...password];
  return {
    length: chars.length >= MIN && chars.length <= MAX,
    upper: /\p{Lu}/u.test(password),
    lower: /\p{Ll}/u.test(password),
    digit: /\p{Nd}/u.test(password),
    // Anything that is not a letter or a digit, spaces included.
    special: /[^\p{L}\p{N}]/u.test(password),
  };
}

export function allRulesMet(password) {
  return Object.values(passwordRules(password)).every(Boolean);
}
