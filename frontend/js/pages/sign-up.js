// Sign-up. The checklist uses the same rules as the API (js/password.js); the server has the final say.
import { api } from '../api.js';
import { startSession } from '../session.js';
import { bootPublic } from '../ui/layout.js';
import { showMessage, errorMessage } from '../ui/feedback.js';
import { pageUrl } from '../ui/dom.js';
import { passwordRules } from '../password.js';
import { bindPasswordToggle } from '../ui/password-toggle.js';

await bootPublic();

const form = document.getElementById('signup-form');
const password = document.getElementById('password');
const pseudoError = document.getElementById('pseudo-error');
const error = document.getElementById('error');
const toggle = document.getElementById('toggle-password');

function updateRules() {
  const rules = passwordRules(password.value);
  for (const [name, met] of Object.entries(rules)) {
    document.querySelector(`#password-rules [data-rule="${name}"]`).dataset.met = String(met);
  }
}
password.addEventListener('input', updateRules);
updateRules();

bindPasswordToggle(password, toggle);

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  showMessage(error, '');
  pseudoError.hidden = true;
  const data = new FormData(form);
  const submit = document.getElementById('signup-submit');
  const spinner = document.getElementById('signup-spinner');
  submit.setAttribute('aria-busy', 'true');
  submit.disabled = true;
  spinner.hidden = false;
  try {
    const res = await api('/sign-up/', {
      method: 'POST',
      body: { fullname: data.get('fullname'), pseudo: data.get('pseudo'), password: data.get('password') },
      auth: false,
    });
    startSession({ access: res.access_token, refresh: res.refresh_token });
    // A new account is not verified: the code comes first.
    location.replace(pageUrl('verify.html'));
  } catch (err) {
    if (err.status === 409) pseudoError.hidden = false;
    else showMessage(error, errorMessage(err));
  } finally {
    submit.removeAttribute('aria-busy');
    submit.disabled = false;
    spinner.hidden = true;
  }
});
