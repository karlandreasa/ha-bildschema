/* Bildschema – the remote control ("Fjärrkontroll"): tick off the agendas that are on and the checklists,
 * and fill in the progress boards (e.g. homework) part by part.
 * Used in the panel's tab and on the remote control web page. Give it `call` (async msg -> result) and `lang`. */

(() => {
  if (customElements.get("bildschema-remote")) return;

  const SV = {
    empty: "Inget att bocka av just nu.",
    close: "✕ Stäng rutinen utan tid",
    allDone: "Allt är avbockat.",
    starts: "Börjar {0}",
    agendas: "Rutin utan tid",
    checklists: "Checklistor",
    progress: "Läxor",
    fullPot: "Full pott!",
    undo: "Ångra",
    show: "Visa",
    closeAll: "■ Stäng allt",
    routines: "Rutiner",
    agendasM: "Rutiner utan tid",
    boards: "Tavlor",
    splits: "Delade skärmar",
    shown: "Visas nu.",
    stopped: "Stängt.",
    screensOff: "Avstängda skärmar",
    screenOn: "Slå på {0} igen",
    screenOnDone: "Slås på …",
    closeIt: "Stäng",
    sound: "Ljud",
    soundPick: "Ljudeffekt",
    receivers: "Spela på",
    noSpeakers: "Ingen högtalare är påslagen.",
    pages: "Skärmarna (helskärmssidan)",
    play: "Spela",
    played: "Spelas.",
    closed: "Allt är stängt.",
    less: "En del mindre",
    more: "En del till",
    error: "Något gick fel: {0}",
    count: "{0} av {1}",
    recHead: "Spela in",
    rec: "🎙 Spela in",
    recStop: "■ Stoppa",
    recOn: "Spelar in … {0}",
    recName: "Namn (tomt = Inspelning 1, 2 …)",
    recPlay: "▶ Spela nu",
    recSave: "Spara",
    recSavePlay: "Spara och spela",
    recDrop: "Kasta",
    recSaved: "Sparat.",
    recNoMic: "Mikrofonen kunde inte användas: {0}",
    recPick: "🎙 Spela in eller välj ljudfil",
    recHint: "Mikrofonen kan bara användas direkt i sidan när den öppnas med https. Här väljer du en inspelningsapp eller en ljudfil (t.ex. från Röstmemon).",
  };
  const EN = {
    empty: "Nothing to tick off right now.",
    close: "✕ Close the untimed routine",
    allDone: "Everything is ticked off.",
    starts: "Starts {0}",
    agendas: "Untimed routine",
    checklists: "Checklists",
    progress: "Homework",
    fullPot: "Full house!",
    undo: "Undo",
    show: "Show",
    closeAll: "■ Close everything",
    routines: "Routines",
    agendasM: "Untimed routines",
    boards: "Boards",
    splits: "Split screens",
    shown: "Showing now.",
    stopped: "Closed.",
    screensOff: "Screens turned off",
    screenOn: "Turn {0} on again",
    screenOnDone: "Turning on …",
    closeIt: "Close",
    sound: "Sound",
    soundPick: "Sound effect",
    receivers: "Play on",
    noSpeakers: "No speaker is on.",
    pages: "The screens (the full-screen page)",
    play: "Play",
    played: "Playing.",
    closed: "Everything is closed.",
    less: "One part less",
    more: "One part more",
    error: "Something went wrong: {0}",
    count: "{0} of {1}",
    recHead: "Record",
    rec: "🎙 Record",
    recStop: "■ Stop",
    recOn: "Recording … {0}",
    recName: "Name (empty = Recording 1, 2 …)",
    recPlay: "▶ Play now",
    recSave: "Save",
    recSavePlay: "Save and play",
    recDrop: "Discard",
    recSaved: "Saved.",
    recNoMic: "The microphone could not be used: {0}",
    recPick: "🎙 Record or choose a sound file",
    recHint: "The microphone can only be used right in the page when it is opened with https. Here you pick a recorder app or a sound file (e.g. from Voice Memos).",
  };
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const f = (t, ...a) => a.reduce((s, v, i) => s.replace(`{${i}}`, v), t);
  const REC_MAX_MS = 120000;  // a recording stops by itself after 2 minutes
  // The microphone in the page needs https (or localhost); otherwise the phone's own recorder via a file picker.
  const canRecord = () => !!(window.isSecureContext && navigator.mediaDevices?.getUserMedia && window.MediaRecorder);
  const extOf = (type, name) => {
    const m = /\.(\w{2,5})$/.exec(name || "");
    if (m) return m[1].toLowerCase();
    const t = String(type || "").toLowerCase();
    return t.includes("mp4") || t.includes("m4a") || t.includes("aac") ? "m4a" : t.includes("ogg") ? "ogg" : t.includes("wav") ? "wav"
      : t.includes("mpeg") ? "mp3" : "webm";
  };

  /** While a pop-up (menu, sound box, framing window) is open, the page behind it can't scroll – else a finger on the
      pop-up often scrolled the page instead. Every element that scrolls, from `el` up through Home Assistant's own
      pages (past shadow roots), is held still and let go again when the pop-up closes. */
  function lockScroll(el, on) {
    const held = (lockScroll.held ||= []);
    if (!on) { for (const [x, o] of held.splice(0)) x.style.overflow = o; return; }
    if (held.length) return;
    for (let x = el; x; x = x.parentElement || x.getRootNode?.().host) {
      const cs = getComputedStyle(x);
      if (x === document.documentElement || x === document.body || (/(auto|scroll)/.test(cs.overflowY) && x.scrollHeight > x.clientHeight)) {
        held.push([x, x.style.overflow]);
        x.style.overflow = "hidden";
      }
    }
  }

  class BildschemaRemote extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._data = null;
      this._error = null;
      this._busy = false;
      this.shadowRoot.addEventListener("click", (e) => this._click(e));
      // The receivers for a sound effect: remembered on this device.
      try { this._rcv = new Set(JSON.parse(localStorage.getItem("bildschema.remote.rcv") || "[]")); } catch (_e) { this._rcv = new Set(); }
      this.shadowRoot.addEventListener("input", (e) => { if (e.target?.dataset?.recname !== undefined && this._rec) this._rec.name = e.target.value; });
      this.shadowRoot.addEventListener("change", (e) => {
        if (e.target?.dataset?.recfile !== undefined) {
          const file = e.target.files?.[0];
          if (file) this._recDone(file, extOf(file.type, file.name));
          return;
        }
        const id = e.target?.dataset?.rcv;
        if (!id) return;
        e.target.checked ? this._rcv.add(id) : this._rcv.delete(id);
        try { localStorage.setItem("bildschema.remote.rcv", JSON.stringify([...this._rcv])); } catch (_e) { /* private mode */ }
        this._render();
      });
    }

    set call(fn) { const first = !this._call; this._call = fn; if (first && this.isConnected) this._load(); }
    get call() { return this._call; }
    set lang(v) { this._lang = v; this._render(); }
    get _t() { return (this._lang || "sv").startsWith("sv") ? SV : EN; }

    connectedCallback() {
      this._timer = setInterval(() => { if (!document.hidden) this._load(); }, 4000);
      if (this._call) this._load();
      this._render();
    }

    disconnectedCallback() { clearInterval(this._timer); this._recStop(); lockScroll(this, false); }

    /** Recording with the microphone (administrators, in the sound box). */
    async _recStart() {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        const mr = new MediaRecorder(stream), chunks = [];
        mr.ondataavailable = (e) => { if (e.data?.size) chunks.push(e.data); };
        mr.onstop = () => {
          stream.getTracks().forEach((tr) => tr.stop());
          clearInterval(this._recTick);
          const blob = new Blob(chunks, { type: mr.mimeType || chunks[0]?.type || "audio/webm" });
          if (blob.size) this._recDone(blob, extOf(blob.type)); else { this._rec = null; this._render(); }
        };
        mr.start();
        this._rec = { state: "rec", mr, started: Date.now() };
        this._recTick = setInterval(() => {
          if (Date.now() - this._rec?.started >= REC_MAX_MS) this._recStop(); else this._render();
        }, 1000);
        this._error = null;
      } catch (err) {
        this._rec = null;
        this._error = f(this._t.recNoMic, err?.message || String(err));
      }
      this._render();
    }

    _recStop() {
      if (this._rec?.state === "rec" && this._rec.mr.state !== "inactive") this._rec.mr.stop();
    }

    _recDone(blob, ext) {
      this._recDrop();
      this._rec = { state: "done", blob, ext, url: URL.createObjectURL(blob), name: "" };
      this._pop = "sound";
      this._render();
    }

    _recDrop() {
      if (this._rec?.url) URL.revokeObjectURL(this._rec.url);
      this._rec = null;
    }

    async _recSend(save, play) {
      const rec = this._rec;
      if (!rec?.blob) return;
      const players = play ? this._players() : [];
      if (play && !players.length) return;
      const data = await new Promise((ok, fail) => {
        const r = new FileReader();
        r.onload = () => ok(String(r.result).split(",")[1] || "");
        r.onerror = () => fail(r.error);
        r.readAsDataURL(rec.blob);
      });
      await this._send({ type: "bildschema/remote_record", data, ext: rec.ext, name: rec.name || "", save, players });
      if (this._error) return;
      if (save) {
        if (this._data.recorded) this._snd = this._data.recorded;
        this._recDrop();
      }
      this._flash(save ? this._t.recSaved : this._t.played);
    }

    /** The receivers chosen in the sound box (and still on). */
    _players() {
      return [...(this._rcv || [])].filter((x) => x === "browser" || (this._data?.menu?.speakers || []).some((s) => s.id === x));
    }

    async _load() {
      if (!this._call || this._busy) return;
      try {
        this._data = await this._call({ type: "bildschema/remote" });
        this._error = null;
      } catch (err) {
        this._error = err?.message || String(err);
      }
      this._render();
    }

    async _send(msg, optimistic) {  // (returns when done)
      this._busy = true;
      optimistic?.();
      this._render();
      try {
        // Ticking an agenda answers with the agendas only: keep the checklists.
        this._data = { ...this._data, ...(await this._call(msg)) };
        this._error = null;
      } catch (err) {
        this._error = err?.message || String(err);
      }
      this._busy = false;
      this._render();
    }

    _click(e) {
      const el = e.target.closest("[data-a]");
      if (!el || this._busy || !this._data) return;
      const d = el.dataset;
      if (d.a === "step") {
        const a = this._data.agendas.find((x) => x.key === d.key), st = a?.steps.find((x) => x.id === d.id);
        if (st) this._send({ type: "bildschema/agenda_check", key: a.key, step: st.id, done: !st.done }, () => { st.done = !st.done; });
      } else if (d.a === "close") {
        this._send({ type: "bildschema/agenda_close", key: d.key });
      } else if (d.a === "item") {
        const b = this._data.checklists.find((x) => x.id === d.board), it = b?.items.find((x) => x.id === d.id);
        if (it) this._send({ type: "bildschema/remote_check", board: b.id, item: it.id, done: !it.done }, () => { it.done = !it.done; });
      } else if (d.a === "menu" || d.a === "soundmenu") {
        // One box at a time: "Show" or "Sound" (a tap outside closes it).
        const which = d.a === "menu" ? "show" : "sound";
        this._pop = this._pop === which || d.close ? null : which; this._render();
      } else if (d.a === "pick") {
        this._snd = d.id; this._render();
      } else if (d.a === "rec") {
        this._recStart();
      } else if (d.a === "recstop") {
        this._recStop();
      } else if (d.a === "recdrop") {
        this._recDrop(); this._render();
      } else if (d.a === "recsend") {
        this._recSend(d.save === "1", d.play === "1");
      } else if (d.a === "play" || d.a === "tapplay") {
        if (d.a === "tapplay") this._snd = d.id;
        const players = this._players();
        if (!this._snd || !players.length) return;
        this._send({ type: "bildschema/remote_sound", sound: this._snd, players }).then(() => this._flash(this._t.played));
      } else if (d.a === "show") {
        this._pop = null;
        this._send({ type: "bildschema/remote_show", ref: d.ref }).then(() => this._flash(this._t.shown));
      } else if (d.a === "unshow") {
        this._send({ type: "bildschema/remote_show", ref: d.ref, close: true }).then(() => this._flash(this._t.stopped));
      } else if (d.a === "screenon") {
        this._pop = null;
        this._send({ type: "bildschema/remote_screen_on", screen: d.id }).then(() => this._flash(this._t.screenOnDone));
      } else if (d.a === "closeall") {
        this._pop = null;
        this._send({ type: "bildschema/remote_close_all" }).then(() => this._flash(this._t.closed));
      } else if (d.a === "pgundo") {
        this._send({ type: "bildschema/remote_progress_undo", board: d.board });
      } else if (d.a === "pg") {
        const b = (this._data.progress || []).find((x) => x.id === d.board), r = b?.rows.find((x) => x.id === d.id), delta = Number(d.d);
        if (r) this._send({ type: "bildschema/remote_progress", board: b.id, row: r.id, delta },
          () => { r.filled = Math.max(0, Math.min(r.parts, r.filled + delta)); });
      }
    }

    _flash(text) {
      if (this._error) return;
      this._note = text; this._render();
      clearTimeout(this._noteTimer);
      this._noteTimer = setTimeout(() => { this._note = null; this._render(); }, 2500);
    }

    /** Administrators: a menu from the side with everything that can be shown, and "Close everything". */
    _menuHtml(m) {
      const t = this._t, on = new Set(m.on || []), icon = { highscore: "🏆", checklist: "☑️", progress: "📚", photos: "🖼️", web: "🌐", split: "◫" };
      const group = (title, list) => !list.length ? "" : `<div class="mg">${esc(title)}</div>${list.map((x) =>
        // Shown now: only its ✕ closes it (a tap on the rest does nothing).
        `<button class="mi ${on.has(x.ref) ? "on" : ""}" data-a="${on.has(x.ref) ? "shown" : "show"}" data-ref="${esc(x.ref)}">${x.type ? `${icon[x.type] || ""} ` : ""}${esc(x.name || "–")}${
          on.has(x.ref) ? `<span class="mx" data-a="unshow" data-ref="${esc(x.ref)}" title="${esc(t.closeIt)}">✕</span>` : ""}</button>`).join("")}`;
      // The display pages first (they play it themselves, without leaving full screen), then the speakers that are on.
      const pop = this._pop, rcv = this._rcv || new Set(), speakers = [{ id: "browser", name: t.pages }, ...(m.speakers || [])], sounds = m.sounds || [];
      if (!sounds.some((x) => x.id === this._snd)) this._snd = sounds[0]?.id || null;
      const canPlay = this._snd && speakers.some((x) => rcv.has(x.id));
      const rec = this._rec, anyRcv = speakers.some((x) => rcv.has(x.id));
      const recHtml = !rec ? (canRecord() ? `<button class="mi recb" data-a="rec">${esc(t.rec)}</button>`
          : `<label class="mi recb">${esc(t.recPick)}<input type="file" accept="audio/*" data-recfile style="display:none"></label><p class="muted rechint">${esc(t.recHint)}</p>`)
        : rec.state === "rec" ? `<button class="mi recb on" data-a="recstop">${esc(t.recStop)} · ${esc(f(t.recOn, `${Math.floor((Date.now() - rec.started) / 1000)} s`))}</button>`
        : `<div class="recbox"><audio controls src="${esc(rec.url)}"></audio>
            <input class="recname" data-recname placeholder="${esc(t.recName)}" value="${esc(rec.name)}">
            <div class="recrow"><button class="mi" data-a="recsend" data-play="1" ${anyRcv ? "" : "disabled"}>${esc(t.recPlay)}</button>
              <button class="mi" data-a="recsend" data-save="1">${esc(t.recSave)}</button>
              <button class="mi" data-a="recsend" data-save="1" data-play="1" ${anyRcv ? "" : "disabled"}>${esc(t.recSavePlay)}</button>
              <button class="mi" data-a="recdrop">${esc(t.recDrop)}</button></div></div>`;
      return `<div class="menuwrap"><button class="menubtn alt" data-a="soundmenu">🔊 ${esc(t.sound)}</button><button class="menubtn" data-a="menu">☰ ${esc(t.show)}</button>
        <div class="scrim ${pop ? "open" : ""}" data-a="menu" data-close="1"></div>
        <nav class="drawer ${pop === "show" ? "open" : ""}">
          ${(m.screens_off || []).length ? `<div class="mg">${esc(t.screensOff)}</div>${m.screens_off.map((x) =>
            `<button class="mi" data-a="screenon" data-id="${esc(x.id)}">📺 ${esc(f(t.screenOn, x.name))}</button>`).join("")}` : ""}
          ${group(t.routines, m.routines)}${group(t.agendasM, m.agendas)}${group(t.boards, m.boards)}${group(t.splits, m.splits)}
          ${m.busy ? `<button class="mi close" data-a="closeall">${esc(t.closeAll)}</button>` : ""}
        </nav>
        <nav class="drawer ${pop === "sound" ? "open" : ""}">
          <div class="mg">${esc(t.recHead)}</div>${recHtml}
          <div class="mg">${esc(t.soundPick)}</div>
          ${sounds.map((x) => m.tap_play  // (tap = play: greyed until a receiver is chosen)
            ? `<button class="mi" data-a="tapplay" data-id="${esc(x.id)}" ${anyRcv ? "" : "disabled"}>▶ ${esc(x.name)}</button>`
            : `<button class="mi ${x.id === this._snd ? "on" : ""}" data-a="pick" data-id="${esc(x.id)}">${x.id === this._snd ? "● " : ""}${esc(x.name)}</button>`).join("")}
          ${m.tap_play ? "" : `<button class="mi play" data-a="play" ${canPlay ? "" : "disabled"}>▶ ${esc(t.play)}</button>`}
          <div class="mg">${esc(t.receivers)}</div>
          ${speakers.length ? speakers.map((x) => `<label class="mi chk"><input type="checkbox" data-rcv="${esc(x.id)}" ${rcv.has(x.id) ? "checked" : ""}> ${esc(x.name)}</label>`).join("")
            : `<p class="muted" style="margin:4px 0">${esc(t.noSpeakers)}</p>`}
        </nav></div>`;
    }

    _time(iso) {
      try { return new Date(iso).toLocaleTimeString(this._lang || "sv", { hour: "2-digit", minute: "2-digit" }); } catch (_e) { return ""; }
    }

    _render() {
      // A menu from the side (phones): the page behind stays still (a box under the button on big screens doesn't).
      lockScroll(this, !!this._pop && !matchMedia("(min-width: 700px) and (orientation: landscape)").matches);
      const t = this._t, d = this._data;
      let body = "";
      if (d) {
        const agendas = (d.agendas || []).map((a) => {
          const left = a.steps.filter((s) => !s.done).length;
          const pending = new Date(a.start) > new Date();
          return `<section><h2>${esc(a.name)}${pending ? ` <small>${esc(f(t.starts, this._time(a.start)))}</small>` : ""}</h2>
            <div class="grid">${a.steps.map((s) => `<button class="step ${s.done ? "done" : ""}" data-a="step" data-key="${esc(a.key)}" data-id="${esc(s.id)}">
              <span class="pic">${s.image ? `<img src="${esc(s.image)}" alt="">` : ""}${s.done ? '<span class="tick">✓</span>' : ""}</span>
              <span class="tt">${esc(s.title)}</span></button>`).join("")}</div>
            ${!left ? `<div class="all"><span class="muted">${esc(t.allDone)}</span><button class="close" data-a="close" data-key="${esc(a.key)}">${esc(t.close)}</button></div>` : ""}
          </section>`;
        }).join("");
        const lists = (d.checklists || []).filter((b) => b.items.length).map((b) => {
          const done = b.items.filter((i) => i.done).length;
          return `<section><h2>${esc(b.title || t.checklists)} <small>${esc(f(t.count, done, b.items.length))}</small></h2>
            <div class="list">${b.items.map((i) => `<button class="item ${i.done ? "done" : ""}" data-a="item" data-board="${esc(b.id)}" data-id="${esc(i.id)}">
              <span class="box">${i.done ? "✓" : ""}</span>${i.image ? `<img src="${esc(i.image)}" alt="">` : ""}<span class="tx">${esc(i.text)}</span></button>`).join("")}</div>
          </section>`;
        }).join("");
        const progress = (d.progress || []).filter((b) => b.rows.length).map((b) => `<section><h2>${esc(b.title || t.progress)}${b.pot ? ` <span class="pot">👑 ${esc(t.fullPot)}${b.pot > 1 ? ` x${b.pot}` : ""}</span>` : ""}</h2>
            ${b.rows.map((r) => {
              // All done ("Full pott!"): no +/− until there is new homework – only "Undo" for a while.
              const bar = `<span class="pgb ${r.filled >= r.parts ? "full" : ""}">${Array.from({ length: r.parts }, (_, k) => `<i class="${k < r.filled ? "f" : ""}"></i>`).join("")}</span>`;
              return `<div class="pgr">
              <div class="pgh"><span class="pgn">${esc(r.name)}</span>${r.trophies ? `<span class="pgt">🏆${r.trophies > 1 ? ` x${r.trophies}` : ""}</span>` : ""}</div>
              <div class="pgl">${b.done ? bar : `<button class="pm" data-a="pg" data-board="${esc(b.id)}" data-id="${esc(r.id)}" data-d="-1" title="${esc(t.less)}" ${r.filled ? "" : "disabled"}>−</button>
                ${bar}
                <button class="pm" data-a="pg" data-board="${esc(b.id)}" data-id="${esc(r.id)}" data-d="1" title="${esc(t.more)}" ${r.filled < r.parts ? "" : "disabled"}>+</button>`}</div>
            </div>`;
            }).join("")}
            ${b.done && b.undo > Date.now() ? `<button class="mi pgundo" data-a="pgundo" data-board="${esc(b.id)}">↶ ${esc(t.undo)}</button>` : ""}</section>`).join("");
        // "Undo" disappears by itself when its time is up.
        clearTimeout(this._undoTimer);
        const until = Math.min(...(d.progress || []).filter((b) => b.done && b.undo > Date.now()).map((b) => b.undo));
        if (until < Infinity) this._undoTimer = setTimeout(() => this._render(), until - Date.now() + 200);
        const menu = d.admin && d.menu ? this._menuHtml(d.menu) : "";
        body = menu + (this._note ? `<p class="note">${esc(this._note)}</p>` : "") + (agendas + lists + progress || `<p class="muted empty">${esc(t.empty)}</p>`);
      }
      const html = `<style>
        :host { display: block; color: var(--primary-text-color, #1c1c1c); }
        .muted { color: var(--secondary-text-color, #666); }
        .err { color: var(--error-color, #c62828); }
        .empty { font-size: 18px; text-align: center; padding: 32px 8px; }
        section { margin: 0 0 22px; }
        h2 { font-size: 20px; margin: 0 0 10px; font-weight: 600; }
        h2 small { font-weight: 400; color: var(--secondary-text-color, #666); font-size: 14px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); gap: 10px; }
        button { font: inherit; color: inherit; cursor: pointer; }
        .step { display: flex; flex-direction: column; gap: 6px; padding: 8px; border-radius: 12px; text-align: center;
          border: 2px solid var(--divider-color, #ddd); background: var(--card-background-color, #fff); }
        .pic { position: relative; display: block; aspect-ratio: 16 / 10; border-radius: 8px; overflow: hidden; background: var(--secondary-background-color, #eee); }
        .pic img { width: 100%; height: 100%; object-fit: contain; display: block; }
        .tt { font-size: 15px; font-weight: 600; line-height: 1.2; overflow-wrap: anywhere; }
        .step.done { opacity: .45; border-style: dashed; }
        .step.done .tt { text-decoration: line-through; }
        .tick { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-size: 44px; font-weight: 800;
          color: #fff; background: rgba(46, 125, 50, .55); }
        .all { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-top: 12px; }
        .close { padding: 10px 16px; border-radius: 10px; border: 0; font-weight: 600; background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff); }
        .list { display: flex; flex-direction: column; gap: 8px; }
        .item { display: flex; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 12px; text-align: left; font-size: 17px;
          border: 2px solid var(--divider-color, #ddd); background: var(--card-background-color, #fff); }
        .item img { width: 44px; height: 44px; object-fit: contain; border-radius: 6px; }
        .box { flex: 0 0 28px; height: 28px; border-radius: 8px; border: 2px solid var(--primary-color, #03a9f4); display: flex; align-items: center;
          justify-content: center; font-weight: 800; color: #fff; }
        .item.done .box { background: #2e7d32; border-color: #2e7d32; }
        .item.done .tx { text-decoration: line-through; opacity: .55; }
        .pgr { margin: 0 0 14px; }
        .note { padding: 8px 12px; border-radius: 10px; background: rgba(46, 125, 50, .15); }
        .menubtn { display: block; margin: 0 0 14px auto; padding: 10px 16px; border-radius: 10px; border: 0; font-weight: 600;
          background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff); }
        /* Above the panel's bar of tabs at the bottom on a phone (z-index 15). */
        .scrim { position: fixed; inset: 0; background: rgba(0, 0, 0, .35); opacity: 0; pointer-events: none; transition: opacity .2s; z-index: 20; touch-action: none; }
        .scrim.open { opacity: 1; pointer-events: auto; }
        /* From the right: Home Assistant's own menu is on the left. */
        .drawer { position: fixed; top: 0; right: 0; bottom: 0; width: min(320px, 85vw); overflow-y: auto; overscroll-behavior: contain; z-index: 21; padding: 14px;
          box-sizing: border-box; background: var(--card-background-color, #fff); box-shadow: -4px 0 16px rgba(0, 0, 0, .25);
          transform: translateX(105%); transition: transform .2s; display: flex; flex-direction: column; gap: 6px; }
        .drawer.open { transform: none; }
        /* Phones: as tall as what is visible (the browser's bars come and go), with room at the bottom. */
        .drawer { bottom: auto; height: 100vh; height: 100dvh; padding-bottom: calc(14px + env(safe-area-inset-bottom, 0px));
          padding-top: calc(14px + env(safe-area-inset-top, 0px)); }  /* (the status bar / notch covered the first heading) */
        .mg { font-size: 13px; text-transform: uppercase; letter-spacing: .04em; color: var(--secondary-text-color, #666); margin: 12px 0 2px; }
        .mi { text-align: left; padding: 10px 12px; border-radius: 10px; font-size: 16px; border: 2px solid var(--divider-color, #ddd);
          background: var(--card-background-color, #fff); }
        .mi.on { border-color: var(--primary-color, #03a9f4); font-weight: 700; }
        .mi .mx { float: right; color: #fff; background: #c62828; border-radius: 6px; padding: 2px 10px; margin: -2px -4px -2px 8px; font-weight: 700; cursor: pointer; }
        .menuwrap { position: relative; display: flex; justify-content: flex-end; margin: 0 0 14px; }
        .menuwrap .menubtn { margin: 0; }
        /* Large screens (landscape): a box under the button instead of a menu from the side; it scrolls if needed. */
        @media (min-width: 700px) and (orientation: landscape) {
          .scrim, .scrim.open { background: transparent; }
          .drawer { position: absolute; top: calc(100% + 6px); bottom: auto; right: 0; width: 320px; height: auto; max-height: 70vh; border-radius: 14px;
            box-shadow: 0 6px 24px rgba(0, 0, 0, .25); transform: translateY(-6px); opacity: 0; pointer-events: none;
            transition: opacity .15s, transform .15s; }
          .drawer.open { transform: none; opacity: 1; pointer-events: auto; }
          .drawer .mi.close { margin-top: 8px; }
        }
        .menubtn.alt { margin-right: 8px; background: var(--card-background-color, #fff); color: inherit; border: 2px solid var(--divider-color, #ddd); }
        .mi.chk { display: flex; align-items: center; gap: 8px; cursor: pointer; }
        .mi.chk input { width: 20px; height: 20px; }
        .mi.play { margin-top: 10px; background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff); border-color: transparent; font-weight: 700; }
        .mi.play:disabled, .mi:disabled { opacity: .4; }
        .mi.recb { cursor: pointer; } .mi.recb.on { border-color: #c62828; color: #c62828; font-weight: 700; }
        .rechint { font-size: 13px; margin: 2px 2px 4px; }
        .recbox { display: flex; flex-direction: column; gap: 6px; }
        .recbox audio { width: 100%; }
        .recname { font: inherit; font-size: 16px; padding: 9px 10px; border-radius: 10px; border: 2px solid var(--divider-color, #ddd);
          background: var(--card-background-color, #fff); color: inherit; }
        .recrow { display: flex; flex-wrap: wrap; gap: 6px; } .recrow .mi { flex: 1 1 auto; text-align: center; padding: 8px 10px; }
        .mi.close { margin-top: auto; background: #c62828; color: #fff; border-color: #c62828; font-weight: 700; }
        h2 .pot { font-size: 15px; margin-left: 6px; white-space: nowrap; }
        .pgh { display: flex; align-items: baseline; gap: 8px; margin-bottom: 4px; font-size: 17px; font-weight: 600; }
        .pgn { flex: 1; min-width: 0; overflow-wrap: anywhere; }
        .pgt { flex: 0 0 auto; }
        .pgl { display: flex; align-items: center; gap: 10px; }
        .pgb { flex: 1; display: flex; height: 26px; border-radius: 8px; overflow: hidden; border: 2px solid var(--divider-color, #ccc);
          background: var(--secondary-background-color, #eee); }
        .pgb i { flex: 1 1 0; border-left: 2px solid var(--divider-color, #ccc); }
        .pgb i:first-child { border-left: 0; }
        .pgb i.f { background: #2e7d32; }
        .pgb.full i.f { background: #f9a825; }
        .pm { flex: 0 0 48px; height: 44px; border-radius: 10px; font-size: 24px; font-weight: 700; line-height: 1;
          border: 2px solid var(--divider-color, #ddd); background: var(--card-background-color, #fff); }
        .pm:disabled { opacity: .35; cursor: default; }
      </style>
      ${this._error ? `<p class="err">${esc(f(t.error, this._error))}</p>` : ""}${body}`;
      // Asked every few seconds: only redrawn when something changed (else the pictures flicker).
      if (html === this._html) return;
      // Not while a name is being typed (drawn at the next change after): a new page would close the phone's keyboard.
      if (this.shadowRoot.activeElement?.dataset?.recname !== undefined) return;
      this._html = html;
      // Drawn again (every few seconds when something changed): the open menu keeps where it was scrolled to, and the
      // name being typed keeps the keyboard (it went back to the top / the keyboard closed).
      const root = this.shadowRoot, scrolls = [...root.querySelectorAll(".drawer")].map((d) => d.scrollTop);
      const act = root.activeElement, typing = act?.dataset?.recname !== undefined ? [act.selectionStart, act.selectionEnd] : null;
      root.innerHTML = html;
      root.querySelectorAll(".drawer").forEach((d, i) => { if (scrolls[i]) d.scrollTop = scrolls[i]; });
      const inp = typing && root.querySelector("[data-recname]");
      if (inp) { inp.focus({ preventScroll: true }); try { inp.setSelectionRange(typing[0], typing[1]); } catch (_e) { /* (not a text field) */ } }
    }
  }

  customElements.define("bildschema-remote", BildschemaRemote);
})();
