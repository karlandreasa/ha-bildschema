/* Bildschema – the remote control ("Fjärrkontroll"): tick off the agendas that are on and the checklists,
 * and fill in the progress boards (e.g. homework) part by part.
 * Used in the panel's tab and on the remote control web page. Give it `call` (async msg -> result) and `lang`. */

(() => {
  if (customElements.get("bildschema-remote")) return;

  const SV = {
    empty: "Inget att bocka av just nu.",
    close: "✕ Stäng bildordningen",
    allDone: "Allt är avbockat.",
    starts: "Börjar {0}",
    agendas: "Bildordning",
    checklists: "Checklistor",
    progress: "Läxor",
    fullPot: "Full pott!",
    less: "En del mindre",
    more: "En del till",
    error: "Något gick fel: {0}",
    count: "{0} av {1}",
  };
  const EN = {
    empty: "Nothing to tick off right now.",
    close: "✕ Close the agenda",
    allDone: "Everything is ticked off.",
    starts: "Starts {0}",
    agendas: "Agenda",
    checklists: "Checklists",
    progress: "Homework",
    fullPot: "Full house!",
    less: "One part less",
    more: "One part more",
    error: "Something went wrong: {0}",
    count: "{0} of {1}",
  };
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const f = (t, ...a) => a.reduce((s, v, i) => s.replace(`{${i}}`, v), t);

  class BildschemaRemote extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._data = null;
      this._error = null;
      this._busy = false;
      this.shadowRoot.addEventListener("click", (e) => this._click(e));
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

    disconnectedCallback() { clearInterval(this._timer); }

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

    async _send(msg, optimistic) {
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
      } else if (d.a === "pg") {
        const b = (this._data.progress || []).find((x) => x.id === d.board), r = b?.rows.find((x) => x.id === d.id), delta = Number(d.d);
        if (r) this._send({ type: "bildschema/remote_progress", board: b.id, row: r.id, delta },
          () => { r.filled = Math.max(0, Math.min(r.parts, r.filled + delta)); });
      }
    }

    _time(iso) {
      try { return new Date(iso).toLocaleTimeString(this._lang || "sv", { hour: "2-digit", minute: "2-digit" }); } catch (_e) { return ""; }
    }

    _render() {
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
            ${b.rows.map((r) => `<div class="pgr">
              <div class="pgh"><span class="pgn">${esc(r.name)}</span>${r.trophies ? `<span class="pgt">🏆${r.trophies > 1 ? ` x${r.trophies}` : ""}</span>` : ""}</div>
              <div class="pgl"><button class="pm" data-a="pg" data-board="${esc(b.id)}" data-id="${esc(r.id)}" data-d="-1" title="${esc(t.less)}" ${r.filled ? "" : "disabled"}>−</button>
                <span class="pgb ${r.filled >= r.parts ? "full" : ""}">${Array.from({ length: r.parts }, (_, k) => `<i class="${k < r.filled ? "f" : ""}"></i>`).join("")}</span>
                <button class="pm" data-a="pg" data-board="${esc(b.id)}" data-id="${esc(r.id)}" data-d="1" title="${esc(t.more)}" ${r.filled < r.parts ? "" : "disabled"}>+</button></div>
            </div>`).join("")}</section>`).join("");
        body = agendas + lists + progress || `<p class="muted empty">${esc(t.empty)}</p>`;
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
      this._html = html;
      this.shadowRoot.innerHTML = html;
    }
  }

  customElements.define("bildschema-remote", BildschemaRemote);
})();
