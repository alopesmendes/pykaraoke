// The show and hide button of a password field. An open eye means the password is hidden (press to show);
// a crossed eye means it is shown (press to hide). The label carries the meaning; the icon is hidden.
import { icon } from '../icons.js';
import { t } from '../i18n.js';

export function bindPasswordToggle(input, button) {
  const render = () => {
    const showing = input.type === 'text';
    button.setAttribute('aria-pressed', String(showing));
    button.setAttribute('aria-label', t(showing ? 'signup.hidePassword' : 'signup.showPassword'));
    button.replaceChildren(icon(showing ? 'eye-off' : 'eye'));
  };
  button.addEventListener('click', () => {
    input.type = input.type === 'text' ? 'password' : 'text';
    render();
  });
  render();
}
