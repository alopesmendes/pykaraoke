// Reset password. The token is read from the URL fragment and removed from the address bar before anything else
// runs, so it stays out of the history and out of the next screenshot. Only the confirm call sends it, in the body.
import { api, ApiError } from '../api.js';
import { bootPublic } from '../ui/layout.js';
import { showMessage, errorMessage } from '../ui/feedback.js';
import { pageUrl } from '../ui/dom.js';
import { t } from '../i18n.js';
import { passwordRules } from '../password.js';
import { bindPasswordToggle } from '../ui/password-toggle.js';
import { tokenFromHash, resetErrorKey } from '../password-reset.js';

const token = tokenFromHash(location.hash);
history.replaceState(null, '', location.pathname + location.search);

await bootPublic();

const form = document.getElementById('reset-form');
const password = document.getElementById('password');
const confirm = document.getElementById('confirm');
const mismatch = document.getElementById('mismatch');
const error = document.getElementById('error');
const invalid = document.getElementById('invalid');

function updateRules() {
  const rules = passwordRules(password.value);
  for (const [name, met] of Object.entries(rules)) {
    document.querySelector(`#password-rules [data-rule="${name}"]`).dataset.met = String(met);
  }
}
password.addEventListener('input', updateRules);
updateRules();

bindPasswordToggle(password, document.getElementById('toggle-password'));
bindPasswordToggle(confirm, document.getElementById('toggle-confirm'));

// A link that cannot be read, or that the server refused, ends the form: the page says so and offers a new request.
function showInvalidLink() {
  form.hidden = true;
  invalid.hidden = false;
  document.getElementById('invalid-title').focus(); // the form is gone: a screen reader goes on from the message
}

if (!token) showInvalidLink();

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  showMessage(error, '');
  showMessage(mismatch, '');
  if (password.value !== confirm.value) {
    showMessage(mismatch, t('reset.mismatch'));
    return;
  }
  const submit = document.getElementById('reset-submit');
  const spinner = document.getElementById('reset-spinner');
  submit.setAttribute('aria-busy', 'true');
  submit.disabled = true;
  spinner.hidden = false;
  try {
    await api('/password-reset/confirm/', {
      method: 'POST',
      body: { token, password: password.value },
      auth: false,
    });
    // No sign-in here: the person signs in with the new password on the sign-in page.
    location.replace(`${pageUrl('sign-in.html')}?reason=password-reset`);
  } catch (err) {
    if (err instanceof ApiError && err.code === 'invalid_token') {
      showInvalidLink();
    } else {
      const key = err instanceof ApiError ? resetErrorKey(err.code) : null;
      showMessage(error, key ? t(key) : errorMessage(err));
    }
  } finally {
    submit.removeAttribute('aria-busy');
    submit.disabled = false;
    spinner.hidden = true;
  }
});
