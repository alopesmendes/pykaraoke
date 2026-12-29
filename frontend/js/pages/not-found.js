// The 404 page: served by the static host for any unknown address. Static text, the theme and the language.
import { bootPublic } from '../ui/layout.js';

await bootPublic();
document.querySelector('h1').focus();
