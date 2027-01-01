// Forgot password. The answer is the same whatever the account, so after submit the page shows one neutral line.
import { api } from '../api.js';
import { bootPublic } from '../ui/layout.js';
import { showMessage, errorMessage } from '../ui/feedback.js';
import { t, currentLang } from '../i18n.js';

await bootPublic();

const form = document.getElementById('forgot-form');
const error = document.getElementById('error');
const sent = document.getElementById('sent');

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  showMessage(error, '');
  const data = new FormData(form);
  const submit = document.getElementById('forgot-submit');
  const spinner = document.getElementById('forgot-spinner');
  submit.setAttribute('aria-busy', 'true');
  submit.disabled = true;
  spinner.hidden = false;
  try {
    // The email goes to the API once, typed, and the link is written in the language chosen here.
    await api('/password-reset/', {
      method: 'POST',
      body: { pseudo: data.get('pseudo'), email: data.get('email'), language: currentLang() },
      auth: false,
    });
    form.hidden = true;
    showMessage(sent, t('forgot.sent'));
  } catch (err) {
    showMessage(error, errorMessage(err));
  } finally {
    submit.removeAttribute('aria-busy');
    submit.disabled = false;
    spinner.hidden = true;
  }
});
