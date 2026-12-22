(() => {
  const rows = Array.from(document.querySelectorAll('.cts-range-player'));
  const allAudio = Array.from(document.querySelectorAll('audio'));
  const fmt = n => { const s = Math.max(0, Math.floor(n + 0.0001)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
  const clamp = (n, lo, hi) => Math.max(lo, Math.min(hi, n));
  let active = null;
  for (const row of rows) {
    const audio = row.querySelector('audio');
    const play = row.querySelector('.cts-play'), scrub = row.querySelector('.cts-scrub');
    const time = row.querySelector('.cts-time'), mute = row.querySelector('.cts-mute');
    const status = row.querySelector('.cts-player-status');
    const start = +row.dataset.start, end = +row.dataset.end, duration = end - start;
    const label = row.getAttribute('aria-label');
    let position = 0, queued = null, raf = 0, finished = false;
    const update = (p) => {
      position = clamp(p, 0, duration);
      scrub.value = String(position);
      scrub.style.setProperty('--progress', (position / duration * 100) + '%');
      scrub.setAttribute('aria-valuetext', fmt(position) + ' of ' + fmt(duration));
      time.textContent = fmt(position) + ' / ' + fmt(duration);
    };
    const icon = () => {
      play.textContent = audio.paused ? '▶' : 'Ⅱ';
      play.setAttribute('aria-label', (audio.paused ? 'Play ' : 'Pause ') + label);
    };
    const seek = p => {
      queued = clamp(p, 0, duration);
      update(queued);
      if (audio.readyState >= 1) {
        const target = start + queued;
        try { if (Math.abs(audio.currentTime-target) > 0.03) audio.currentTime = target; queued = null; } catch (_) {}
      }
    };
    const stop = () => {
      finished = true; audio.pause(); queued = null;
      update(duration);
      icon();
    };
    const check = () => {
      if (audio.paused) { raf = 0; return; }
      if (audio.readyState >= 1 && queued === null && !audio.seeking) {
        if (audio.currentTime >= end - 0.025) { stop(); raf = 0; return; }
        if (audio.currentTime < start - 0.1) { seek(position); }
        else update(audio.currentTime - start);
      }
      raf = requestAnimationFrame(check);
    };
    play.addEventListener('click', () => {
      if (!audio.paused) { audio.pause(); return; }
      status.textContent = '';
      if (finished || position >= duration - 0.05) { finished = false; update(0); }
      allAudio.forEach(a => { if (a !== audio && !a.paused) a.pause(); });
      active = audio;
      seek(position);
      audio.play().catch(() => { icon(); status.textContent = 'Playback could not start. Tap play to retry.'; });
    });
    scrub.addEventListener('input', () => {
      finished = false;
      const next = +scrub.value;
      if (next >= duration - 0.025) { seek(duration); stop(); }
      else seek(next);
    });
    mute.addEventListener('click', () => {
      audio.muted = !audio.muted;
      mute.textContent = audio.muted ? '🔇' : '🔊';
      mute.setAttribute('aria-label', (audio.muted ? 'Unmute ' : 'Mute ') + label);
    });
    audio.addEventListener('loadedmetadata', () => { if (queued !== null) seek(queued); else if (!finished && audio.currentTime < start - 0.1) seek(position); });
    audio.addEventListener('play', () => {
      if(active !== audio) { allAudio.forEach(a=>{ if(a!==audio && !a.paused) a.pause(); }); active=audio; }
      icon(); if (!raf) raf = requestAnimationFrame(check);
    });
    audio.addEventListener('pause', () => { if (raf) cancelAnimationFrame(raf); raf = 0; if (audio.readyState >= 1 && audio.currentTime >= end - .15) {finished=true;update(duration);} icon(); });
    audio.addEventListener('timeupdate', () => { if (finished || queued !== null || audio.seeking) return; if(audio.currentTime >= end - .025 && !audio.paused) stop(); else if(audio.currentTime >= start - .1) update(audio.currentTime-start); });
    audio.addEventListener('ended', stop);
    audio.addEventListener('error', () => { icon(); status.textContent = 'Unable to load audio. Please try again.'; });
    update(0);
  }
  allAudio.filter(a=>!a.closest('.cts-range-player')).forEach(a => {
    a.addEventListener('play', () => { allAudio.forEach(b=>{ if (a!==b && !b.paused) b.pause(); }); active=a; });
  });
})();
