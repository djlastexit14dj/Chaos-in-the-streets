(() => {
  const players = Array.from(document.querySelectorAll('audio[controls]'));
  players.forEach(player => player.addEventListener('play', () => {
    players.forEach(other => { if (other !== player && !other.paused) other.pause(); });
  }));
})();
