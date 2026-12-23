// Sign-up. The checklist uses the same rules as the API (js/password.js); the server has the final say.
import { api } from '../api.js';
import { setTokens } from '../session.js';
import { bootPublic } from '../ui/layout.js';
import { showMessage, errorMessage } from '../ui/feedback.js';
import { pageUrl } from '../ui/dom.js';
import { passwordRules } from '../password.js';
import { t } from '../i18n.js';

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

toggle.addEventListener('click', () => {
  const showing = password.type === 'text';
  password.type = showing ? 'password' : 'text';
  toggle.setAttribute('aria-pressed', String(!showing));
  toggle.textContent = t(showing ? 'signup.showPassword' : 'signup.hidePassword');
});

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  showMessage(error, '');
  pseudoError.hidden = true;
  const data = new FormData(form);
  try {
    const res = await api('/sign-up/', {
      method: 'POST',
      body: { fullname: data.get('fullname'), pseudo: data.get('pseudo'), password: data.get('password') },
      auth: false,
    });
    setTokens({ access: res.access_token, refresh: res.refresh_token });
    // A new account is not verified: the code comes first.
    location.replace(pageUrl('verify.html'));
  } catch (err) {
    if (err.status === 409) pseudoError.hidden = false;
    else showMessage(error, errorMessage(err));
  }
});
