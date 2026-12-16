// Entry point: signed-in visitors go to the events list, everyone else to sign-in.
import { isSignedIn } from '../session.js';
import { pageUrl } from '../ui/dom.js';

location.replace(pageUrl(isSignedIn() ? 'events.html' : 'sign-in.html'));
