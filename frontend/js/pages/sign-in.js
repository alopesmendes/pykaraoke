// Sign-in. A wrong pseudo and a wrong password get the same message.
import { api, ApiError } from '../api.js';
import { setTokens } from '../session.js';
import { bootPublic } from '../ui/layout.js';
import { showMessage, errorMessage } from '../ui/feedback.js';
import { queryParam, pageUrl } from '../ui/dom.js';
import { t } from '../i18n.js';

await bootPublic();

const notice = document.getElementById('notice');
const error = document.getElementById('error');
if (queryParam('reason') === 'session-expired') showMessage(notice, t('signin.expired'));

document.getElementById('signin-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  showMessage(error, '');
  const data = new FormData(event.currentTarget);
  try {
    const pair = await api('/sign-in/', {
      method: 'POST',
      body: { pseudo: data.get('pseudo'), password: data.get('password') },
      auth: false,
    });
    setTokens({ access: pair.access_token, refresh: pair.refresh_token });
    location.replace(pageUrl('events.html'));
  } catch (err) {
    const generic = err instanceof ApiError && err.kind === 'unauthorized';
    showMessage(error, generic ? t('signin.failed') : errorMessage(err));
  }
});
