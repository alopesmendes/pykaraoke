# 39: Third-party scripts: load them when asked

*What to learn from making a red test suite green again. Milestone 3.*

**Shipped:** the playlist contacts YouTube only on play, and three accessibility faults are fixed
**Files:** `frontend/js/ui/youtube-driver.js`, `frontend/css/components.css`, `frontend/reset-password.html`, `frontend/scripts/design-system.e2e.mjs`

---

## Concepts

- **A script tag is a request**: loading a file from another site gives that site the visitor's IP address, even when
  nothing is shown. Loading it at the press makes it the person's choice.
- **Lazy loading with one promise**: `apiReady ??= new Promise(...)` starts the work at the first call and shares it
  with the next ones. After a failure it is set back to `null`, or every later press would get the same failure.
- **User activation**: a browser lets a page play sound for a short time after a touch. Work that takes longer, such as
  loading a script, can use that time up.
- **`role="alert"` or moving the focus**: an alert reads a message and leaves the person where they are. When the form
  they were in disappears, moving the focus to the message is better.
- **`flex-wrap`**: a line of two items overflows when the text grows. Letting it wrap handles 200% text with no media
  query.

## Docs to read

- [ ] [MDN: User activation](https://developer.mozilla.org/en-US/docs/Web/Security/User_activation). What a touch allows, and for how long
- [ ] [WCAG 2.2: Resize text](https://www.w3.org/WAI/WCAG22/Understanding/resize-text.html). Why the tests use 200%
- [ ] [MDN: `ARIA: alert role`](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Roles/alert_role). When not to use it

## Hands-on

- [ ] Open a playlist with the Network tab open, filter on `youtube`, and press play
- [ ] Block `www.youtube.com` in the Network tab, press play, read the message, unblock it, and press again
- [ ] Put `loadApi();` back in `createYouTubeDriver`, run `node scripts/design-system.e2e.mjs` in `frontend/`, read the failures, and undo it

## Quiz

1. Why does `script.onerror` set `apiReady` back to `null`?
   <details><summary>Answer</summary>A promise settles once. Without a new one, every later press would fail at once, even with YouTube back.</details>
2. Why did 18 failures come from only four causes?
   <details><summary>Answer</summary>The suite repeats its checks for each language, theme and width, so one fault is counted many times.</details>
3. Why does a suite that always fails protect nothing?
   <details><summary>Answer</summary>A new failure looks like the old ones. And `&&` stopped the scripts after it from running.</details>

## Gotchas hit

- **The documentation promised what the code did not do** → nobody read the failing check → a check now opens every page
  and fails on any outside request.
- **A half-loaded script fails in silence** → YouTube's first file loads a second one, and `onerror` sees only the first
  → a time limit covers both, and removes what was half loaded before the next try.
- **Two browser checks failed when the Mac went to sleep during the run** → they measure seconds → keep the computer
  awake with `caffeinate -i` during a long run.

## Still unclear

- Whether the video starts at the first press on an iPhone. To be filled in after the check on a real one.
