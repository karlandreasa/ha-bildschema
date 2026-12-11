/* Bildschema – card for ticking off the steps of an agenda (a routine without times).
 * On a dashboard:  type: custom:bildschema-agenda-card   (optional: agenda: <name>, title: <text>)
 * Also used inside the Bildschema panel. */

(() => {
  if (customElements.get("bildschema-agenda-card")) return;

  const SV = {
    none: "Ingen rutin utan tid pågår just nu.",
    close: "✕ Stäng rutinen utan tid",
    closeHint: "Allt är avbockat.",
    starts: "Börjar {0}",
    title: "Rutin utan tid",
    error: "Kunde inte nå Bildschema: {0}",
  };
  const EN = {
    none: "No untimed routine is on right now.",
    close: "✕ Close the untimed routine",
    closeHint: "Everything is ticked off.",
    starts: "Starts {0}",
    title: "Untimed routine",
    error: "Could not reach Bildschema: {0}",
  };
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  class BildschemaAgendaCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._agendas = null;
      this._error = null;
      this._busy = false;
      this.shadowRoot.addEventListener("click", (e) => this._click(e));
    }

    setConfig(config) {
      this._config = config || {};
      this._render();
    }

    set hass(hass) {
      const first = !this._hass;
      this._hass = hass;
      if (first) this._load();
    }

    get _t() { return (this._hass?.language || "sv").startsWith("sv") ? SV : EN; }

    connectedCallback() {
      this._timer = setInterval(() => { if (!document.hidden) this._load(); }, 4000);
      if (this._hass) this._load();
    }

    disconnectedCallback() { clearInterval(this._timer); }

    getCardSize() { return 4; }

    static getStubConfig() { return {}; }

    async _load() {
      if (!this._hass || this._busy) return;
      try {
        const res = await this._hass.callWS({ type: "bildschema/agenda" });
        this._agendas = res.agendas || [];
        this._error = null;
      } catch (err) {
        this._error = err?.message || String(err);
      }
      this._render();
    }

    _mine() {
      const want = (this._config?.agenda || "").trim().toLowerCase();
      const list = this._agendas || [];
      return want ? list.filter((a) => a.id === want || a.name.trim().toLowerCase() === want) : list;
    }

    async _click(e) {
      const el = e.target.closest("[data-step],[data-close]");
      if (!el || this._busy) return;
      const a = (this._agendas || []).find((x) => x.key === el.dataset.key);
      if (!a) return;
      this._busy = true;
      try {
        let res;
        if (el.dataset.close !== undefined) {
          res = await this._hass.callWS({ type: "bildschema/agenda_close", key: a.key });
        } else {
          const st = a.steps.find((x) => x.id === el.dataset.step);
          st.done = !st.done;  // shown at once; the answer confirms it
          this._render();
          res = await this._hass.callWS({ type: "bildschema/agenda_check", key: a.key, step: st.id, done: st.done });
        }
        this._agendas = res.agendas || [];
        this._error = null;
      } catch (err) {
        this._error = err?.message || String(err);
      }
      this._busy = false;
      this._render();
    }

    _time(iso) {
      try { return new Date(iso).toLocaleTimeString(this._hass?.language || "sv", { hour: "2-digit", minute: "2-digit" }); } catch (_e) { return ""; }
    }

    _render() {
      const t = this._t, list = this._mine(), embedded = this._config?.embedded;
      const body = this._agendas === null ? "" : !list.length ? `<p class="muted">${esc(t.none)}</p>` : list.map((a) => {
        const left = a.steps.filter((s) => !s.done).length;
        const pending = new Date(a.start) > new Date();
        return `<div class="ag">
          ${list.length > 1 || !this._config?.agenda ? `<div class="name">${esc(a.name)}${pending ? ` <span class="muted">· ${esc(t.starts.replace("{0}", this._time(a.start)))}</span>` : ""}</div>` : ""}
          <div class="grid">${a.steps.map((s) => `<button class="step ${s.done ? "done" : ""}" data-key="${esc(a.key)}" data-step="${esc(s.id)}">
              <span class="pic">${s.image ? `<img src="${esc(s.image)}" alt="">` : ""}${s.done ? '<span class="tick">✓</span>' : ""}</span>
              <span class="tt">${esc(s.title)}</span></button>`).join("")}</div>
          ${!left ? `<div class="all"><span class="muted">${esc(t.closeHint)}</span><button class="close" data-key="${esc(a.key)}" data-close>${esc(t.close)}</button></div>` : ""}
        </div>`;
      }).join("");
      const title = this._config?.title ?? (embedded ? "" : t.title);
      const html = `<style>
        :host { display: block; }
        ha-card { padding: 16px; }
        .hd { font-size: 20px; font-weight: 500; margin: 0 0 12px; }
        .muted { color: var(--secondary-text-color); }
        .err { color: var(--error-color, #c62828); }
        .ag + .ag { margin-top: 18px; }
        .name { font-weight: 600; margin-bottom: 8px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(110px, 1fr)); gap: 10px; }
        .step { display: flex; flex-direction: column; align-items: stretch; gap: 6px; padding: 8px; border-radius: 12px; cursor: pointer;
          border: 2px solid var(--divider-color); background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; text-align: center; }
        .step:hover { border-color: var(--primary-color); }
        .pic { position: relative; display: block; aspect-ratio: 16 / 10; border-radius: 8px; overflow: hidden; background: var(--secondary-background-color); }
        .pic img { width: 100%; height: 100%; object-fit: contain; display: block; }
        .tt { font-size: 14px; font-weight: 600; line-height: 1.2; overflow-wrap: anywhere; }
        .step.done { opacity: .45; border-style: dashed; }
        .step.done .tt { text-decoration: line-through; }
        .tick { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-size: 42px; font-weight: 800;
          color: #fff; background: rgba(46, 125, 50, .55); }
        .all { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-top: 12px; }
        .close { padding: 10px 16px; border-radius: 10px; border: 0; cursor: pointer; font: inherit; font-weight: 600;
          background: var(--primary-color); color: var(--text-primary-color, #fff); }
      </style>
      <${embedded ? "div" : "ha-card"}>${title ? `<div class="hd">${esc(title)}</div>` : ""}
        ${this._error ? `<p class="err">${esc(t.error.replace("{0}", this._error))}</p>` : ""}${body}
      </${embedded ? "div" : "ha-card"}>`;
      // Asked every few seconds: only redrawn when something changed (else the pictures flicker).
      if (html === this._html) return;
      this._html = html;
      this.shadowRoot.innerHTML = html;
    }
  }

  customElements.define("bildschema-agenda-card", BildschemaAgendaCard);
  window.customCards = window.customCards || [];
  const sv = /^sv/i.test(document.documentElement.lang || navigator.language || "");
  window.customCards.push({
    type: "bildschema-agenda-card",
    name: sv ? "Bildschema – rutin utan tid" : "Bildschema – untimed routine",
    description: sv ? "Bocka av moment i en rutin utan tid som visas på Bildschemas skärmar."
      : "Tick off the steps of an untimed routine shown on Bildschema's screens.",
  });
})();
