(() => {
  const config = __CONFIG__;
  if (window.fieldworkSound) return window.fieldworkSound.update(config);
  let settings = config, unlocked = false, current = "", room = null;
  const clips = new Map(), active = new Set();
  function load(name) {
    const a = new Audio("/app/static/audio/" + name + ".mp3");
    a.addEventListener("error", () => console.warn("Fieldwork cannot load",name));
    return a;
  }
  for (const name of ["on","off","key","mouse"]) clips.set(name,load(name));
  function sync() {
    const next = unlocked && !settings.mute && settings.room && !document.hidden ? settings.track : "";
    if (next !== current) {
      room?.pause();
      current = next;
      room = next ? load(next) : null;
      if (room) room.loop = true;
    }
    if (room) {
      room.volume = settings.room;
      if (room.paused) room.play().catch(e => {
        if (e.name === "NotAllowedError") unlocked = false;
      });
    }
  }
  function play(name) {
    if (settings.mute || !settings.fx || active.size >= 8) return;
    const a = clips.get(name).cloneNode();
    active.add(a);
    a.volume = settings.fx;
    a.onended = a.onerror = () => active.delete(a);
    a.play().catch(() => active.delete(a));
  }
  window.fieldworkSound = {update(c) {
    settings = c;
    for (const a of active) a.volume = c.mute ? 0 : c.fx;
    sync();
  }};
  function unlock() { if (!unlocked) { unlocked = true; sync(); } }
  document.addEventListener("visibilitychange",sync);
  document.addEventListener("pointerdown",unlock,true);
  document.addEventListener("click", e => {
    if (!e.isTrusted) return;
    unlock();
    if (e.target.closest(".st-key-physical_power_button")) play(settings.on ? "off":"on");
    else if (settings.on && e.target.closest(".st-key-desk_setup, .fw-zoom-button")) play("mouse");
  },true);
  document.addEventListener("keydown", e => {
    if (!e.isTrusted || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
    unlock();
    if (settings.on && (e.key.length === 1 || ["Enter","Backspace","Tab","Delete"].includes(e.key))) play("key");
  },true);
})();
