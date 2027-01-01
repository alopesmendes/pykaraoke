// The YouTube IFrame Player, the driver for js/ui/song-player.js. Browser only: node tests cannot load it.
// The official player is drawn inside the song's row, as a video. Nothing is downloaded by our server.
// The API script loads when this module is created, so a press rarely waits for it.

const STATE = { 0: 'ended', 1: 'playing', 2: 'paused' };

let apiReady = null;
function loadApi() {
  apiReady ??= new Promise((resolve) => {
    window.onYouTubeIframeAPIReady = resolve;
    const script = document.createElement('script');
    script.src = 'https://www.youtube.com/iframe_api';
    document.head.append(script);
  });
  return apiReady;
}

export function createYouTubeDriver({ onState, onError }) {
  let player = null;
  let slot = null;
  let token = 0; // a load that finishes after a stop or another load does nothing

  function destroy() {
    token += 1;
    player?.destroy();
    player = null;
    slot?.replaceChildren();
    slot = null;
  }

  loadApi();
  return {
    async load(videoId, rowSlot) {
      destroy();
      const mine = token;
      slot = rowSlot;
      await loadApi();
      if (mine !== token) return;
      const mount = document.createElement('div');
      slot.replaceChildren(mount);
      player = new window.YT.Player(mount, {
        width: '100%',
        height: '100%',
        videoId,
        playerVars: { autoplay: 1, playsinline: 1, rel: 0 },
        events: {
          onStateChange: (event) => STATE[event.data] && onState(STATE[event.data]),
          onError: () => onError(),
        },
      });
    },
    pause() {
      player?.pauseVideo();
    },
    resume() {
      player?.playVideo();
    },
    stop() {
      destroy();
    },
  };
}
