// Sign-in. A wrong pseudo and a wrong password get the same message.
// A guest (#75) signs in with the pseudo alone, from the same page: the password field is hidden.
import { api, ApiError } from '../api.js';
import { startSession } from '../session.js';
import { bootPublic } from '../ui/layout.js';
import { showMessage, errorMessage } from '../ui/feedback.js';
import { queryParam, pageUrl } from '../ui/dom.js';
import { t } from '../i18n.js';
import { bindPasswordToggle } from '../ui/password-toggle.js';

await bootPublic();

const notice = document.getElementById('notice');
const error = document.getElementById('error');
const pseudo = document.getElementById('pseudo');
const password = document.getElementById('password');
const submit = document.getElementById('signin-submit');
const spinner = document.getElementById('signin-spinner');
bindPasswordToggle(password, document.getElementById('toggle-password'));
if (queryParam('reason') === 'session-expired') showMessage(notice, t('signin.expired'));
if (queryParam('reason') === 'password-reset') showMessage(notice, t('signin.resetDone'));

const heading = document.getElementById('signin-title');
const guestHint = document.getElementById('guest-hint');
const passwordField = document.getElementById('password-field');
const submitLabel = document.getElementById('signin-label');
const modeToggle = document.getElementById('mode-toggle');
const passwordLinks = document.getElementById('password-links');
let guestMode = false;

// One toggle swaps between the two modes. The password field and its links hide in guest mode.
function setGuestMode(on) {
  guestMode = on;
  heading.textContent = t(on ? 'guest.title' : 'signin.title');
  submitLabel.textContent = t(on ? 'guest.submit' : 'signin.submit');
  guestHint.hidden = !on;
  passwordField.hidden = on;
  password.required = !on;
  passwordLinks.hidden = on;
  modeToggle.textContent = t(on ? 'guest.back' : 'guest.toggle');
  clearError();
}
modeToggle.addEventListener('click', () => setGuestMode(!guestMode));

function clearError() {
  showMessage(error.querySelector('.note__text'), '');
  error.hidden = true;
  pseudo.removeAttribute('aria-invalid');
}

function showError(text) {
  showMessage(error.querySelector('.note__text'), text);
  error.hidden = false;
  pseudo.setAttribute('aria-invalid', 'true');
}

document.getElementById('signin-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  clearError();
  const data = new FormData(event.currentTarget);
  submit.setAttribute('aria-busy', 'true');
  submit.disabled = true;
  spinner.hidden = false;
  try {
    const pair = guestMode
      ? await api('/sign-in/guest/', { method: 'POST', body: { pseudo: data.get('pseudo') }, auth: false, repeatable: true })
      : await api('/sign-in/', {
        method: 'POST',
        body: { pseudo: data.get('pseudo'), password: data.get('password') },
        auth: false,
        repeatable: true,
      });
    startSession({ access: pair.access_token, refresh: pair.refresh_token });
    location.replace(pageUrl('events.html'));
  } catch (err) {
    if (guestMode && err instanceof ApiError && err.code === 'guest_not_found') {
      showError(t('guest.notFound'));
      return;
    }
    const generic = err instanceof ApiError && err.kind === 'unauthorized';
    showError(generic ? t('signin.failed') : errorMessage(err));
  } finally {
    submit.removeAttribute('aria-busy');
    submit.disabled = false;
    spinner.hidden = true;
  }
});
