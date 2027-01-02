// The YouTube IFrame Player, the driver for js/ui/song-player.js. Browser only: node tests cannot load it.
// The official player is drawn inside the song's row, as a video. Nothing is downloaded by our server.
// The API script loads at the first press, not before: it gives Google the person's IP address (docs/SECURITY.md).

const LOAD_LIMIT_MS = 10_000; // YouTube has not answered by then: say so, and let the next press try again
const STATE = { 0: 'ended', 1: 'playing', 2: 'paused' };

let apiReady = null;
function loadApi() {
  apiReady ??= new Promise((resolve, reject) => {
    const script = document.createElement('script');
    const fail = () => {
      clearTimeout(timer);
      apiReady = null; // the next press tries again
      script.remove();
      delete window.YT; // half loaded, it would stop the next try from loading the rest
      reject(new Error('YouTube did not answer'));
    };
    // The script loads a second one, and only that one calls back. Its failure shows as silence.
    const timer = setTimeout(fail, LOAD_LIMIT_MS);
    window.onYouTubeIframeAPIReady = () => {
      clearTimeout(timer);
      resolve();
    };
    script.src = 'https://www.youtube.com/iframe_api';
    script.onerror = fail;
    document.head.append(script);
  });
  return apiReady;
}

export function createYouTubeDriver({ onState, onError }) {
  let player = null;
  let slot = null;
  let ready = false; // the player takes orders only from then on
  let paused = false; // what the person asked for last
  let token = 0; // a load that finishes after a stop or another load does nothing

  function destroy() {
    token += 1;
    player?.destroy();
    player = null;
    ready = false;
    paused = false;
    slot?.replaceChildren();
    slot = null;
  }

  return {
    async load(videoId, rowSlot) {
      destroy();
      const mine = token;
      slot = rowSlot;
      try {
        await loadApi();
      } catch {
        if (mine === token) onError('playlist.playUnreachable');
        return;
      }
      if (mine !== token) return;
      const mount = document.createElement('div');
      slot.replaceChildren(mount);
      player = new window.YT.Player(mount, {
        width: '100%',
        height: '100%',
        videoId,
        playerVars: { autoplay: 1, playsinline: 1, rel: 0 },
        events: {
          onReady: () => {
            if (mine !== token) return;
            ready = true;
            if (paused) player.pauseVideo();
          },
          onAutoplayBlocked: () => onState('paused'), // the row shows play again: the next press starts it
          onStateChange: (event) => STATE[event.data] && onState(STATE[event.data]),
          onError: () => onError('playlist.playFailed'),
        },
      });
    },
    pause() {
      paused = true;
      if (ready) player.pauseVideo();
    },
    resume() {
      paused = false;
      if (ready) player.playVideo();
    },
    stop() {
      destroy();
    },
  };
}
