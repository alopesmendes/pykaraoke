// Entry point: signed-in visitors go to the events list, everyone else to sign-in. The server starts waking at once.
import { wakeServer } from '../api.js';
import { isSignedIn } from '../session.js';
import { pageUrl } from '../ui/dom.js';

wakeServer().catch(() => {});
location.replace(pageUrl(isSignedIn() ? 'events.html' : 'sign-in.html'));
