// Sign-up. The password checklist mirrors the server rule: 8 to 128 characters.
import { api } from '../api.js';
import { setTokens } from '../session.js';
import { bootPublic, showMessage, errorMessage, pageUrl } from '../ui.js';

const PASSWORD_MIN = 8;
const PASSWORD_MAX = 128;

await bootPublic();

const form = document.getElementById('signup-form');
const password = document.getElementById('password');
const pseudoError = document.getElementById('pseudo-error');
const error = document.getElementById('error');

function updateRules() {
  const length = password.value.length;
  const rules = document.querySelectorAll('#password-rules li');
  rules[0].dataset.met = String(length >= PASSWORD_MIN);
  rules[1].dataset.met = String(length <= PASSWORD_MAX);
}
password.addEventListener('input', updateRules);
updateRules();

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
    location.replace(pageUrl('events.html'));
  } catch (err) {
    if (err.status === 409) pseudoError.hidden = false;
    else showMessage(error, errorMessage(err));
  }
});
