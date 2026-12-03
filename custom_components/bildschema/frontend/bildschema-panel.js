/* Bildschema – sidebar panel for Home Assistant (plain web component, no build step). */

const VERSION = "0.1.0";
const SUPPORT = { name: "SERVAND.se", email: "support@servand.se" };

/* ---------------------------------------------------------------- i18n
 * Swedish is the source language. T(swedishText, ...args) returns English
 * unless Home Assistant's language is Swedish. {0}, {1} … are filled from args. */
let LANG = "en";
const EN = {
  "Bildschema": "Visual schedule",
  "Rutiner": "Routines",
  "Kalender": "Calendar",
  "Visning": "Display",
  "Ny rutin": "New routine",
  "Inga rutiner ännu.": "No routines yet.",
  "Namn": "Name",
  "Moment": "Steps",
  "Rubrik": "Title",
  "Minuter": "Minutes",
  "+ Lägg till moment": "+ Add step",
  "Totalt {0}": "Total {0}",
  "Spara": "Save",
  "Ångra ändringar": "Undo changes",
  "Visa på skärmen nu": "Show on the display now",
  "Ta bort rutin": "Delete routine",
  "Ta bort rutinen \"{0}\"?": "Delete the routine \"{0}\"?",
  "Sparat.": "Saved.",
  "Osparade ändringar": "Unsaved changes",
  "Flytta upp": "Move up",
  "Flytta ner": "Move down",
  "Ta bort": "Remove",
  "Välj bild": "Choose picture",
  "Ingen bild": "No picture",
  "Ladda upp bilder": "Upload pictures",
  "Laddar upp …": "Uploading …",
  "Ta bort bilden från biblioteket? Den tas också bort från alla moment.": "Delete the picture from the library? It is also removed from every step.",
  "Inga bilder ännu – ladda upp några.": "No pictures yet – upload some.",
  "Stäng": "Close",
  "Förhandsvisning": "Preview",
  "Rutinen startar när en händelse i kalendern som heter <b>{0}</b> börjar.": "The routine starts when an event in the calendar called <b>{0}</b> begins.",
  "Rutinen måste ha ett namn.": "The routine needs a name.",
  "Välj kalender": "Choose calendar",
  "– ingen –": "– none –",
  "Inga kalendrar hittades. Lägg till t.ex. Google Kalender under Inställningar → Enheter och tjänster.": "No calendars found. Add e.g. Google Calendar under Settings → Devices & services.",
  "Händelser med samma namn som en rutin visar den rutinen. Rutinen startar när händelsen börjar och momentens längd bestämmer när den slutar. Heldagshändelser används inte.": "Events with the same name as a routine show that routine. The routine starts when the event begins and the steps' lengths decide when it ends. All-day events are not used.",
  "Kommande 14 dagar": "Next 14 days",
  "Uppdatera": "Refresh",
  "Inga händelser.": "No events.",
  "heldag – används inte": "all day – not used",
  "ingen rutin heter så": "no routine has this name",
  "Lägg in i kalendern": "Add to the calendar",
  "Rutin": "Routine",
  "Datum": "Date",
  "Starttid": "Start time",
  "Händelsen är inlagd.": "The event has been added.",
  "Upprepade händelser (t.ex. varje vardag) skapar du direkt i Google Kalender.": "Make repeating events (e.g. every weekday) directly in Google Calendar.",
  "Helskärmssidan": "The full-screen page",
  "Sidan har en egen webbserver och kräver ingen inloggning i Home Assistant. Öppna adressen i webbläsaren på surfplattan, mobilen eller tv:n och tryck en gång för helskärm.": "The page has its own web server and needs no Home Assistant login. Open the address in the browser on the tablet, phone or TV and tap once for full screen.",
  "Webbservern är igång.": "The web server is running.",
  "Webbservern är inte igång.": "The web server is not running.",
  "Öppna": "Open",
  "Kopiera adress": "Copy address",
  "Kopierat.": "Copied.",
  "Använd Home Assistant-datorns adress i ditt lokala nätverk (inte Nabu Casa-adressen).": "Use the Home Assistant computer's address on your local network (not the Nabu Casa address).",
  "Webbserver": "Web server",
  "Port": "Port",
  "Använd HTTPS": "Use HTTPS",
  "Certifikatfil": "Certificate file",
  "Nyckelfil": "Key file",
  "Kräv åtkomstnyckel i adressen": "Require an access key in the address",
  "Utan nyckel kan alla i nätverket som når porten se sidan.": "Without a key, anyone on the network who can reach the port can see the page.",
  "Ny nyckel": "New key",
  "Skapa en ny nyckel? Skärmar med den gamla adressen slutar fungera.": "Make a new key? Displays with the old address stop working.",
  "Utseende": "Appearance",
  "Tema": "Theme",
  "Mörkt": "Dark",
  "Ljust": "Light",
  "Visa sekunder på klockan": "Show seconds on the clock",
  "Visa rutinen så här många minuter före start": "Show the routine this many minutes before it starts",
  "Visa rutinen så här många minuter efter att den är klar": "Show the routine this many minutes after it is done",
  "Spara inställningar": "Save settings",
  "Just nu": "Right now",
  "Startad för hand: <b>{0}</b>": "Started by hand: <b>{0}</b>",
  "Stoppa": "Stop",
  "Ingen rutin är startad för hand. Kalendern styr.": "No routine is started by hand. The calendar is in control.",
  "Support": "Support",
  "idag": "today",
  "i morgon": "tomorrow",
  "Bilden kunde inte läsas.": "The picture could not be read.",
  "Spara rutinerna först?": "Save the routines first?",
};
function T(sv, ...args) {
  const s = LANG === "sv" ? sv : (EN[sv] ?? sv);
  return s.replace(/\{(\d)\}/g, (_, i) => args[i]);
}
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const uid = () => Math.random().toString(16).slice(2, 14);
const clone = (o) => JSON.parse(JSON.stringify(o));

function dur(min) {
  min = Number(min) || 0;
  if (min < 1) return `${Math.round(min * 60)} s`;
  const h = Math.floor(min / 60), m = Math.round(min % 60);
  if (!h) return `${m} min`;
  return m ? `${h} h ${m} min` : `${h} h`;
}

/** Shrinks a picture so it fits in maxSide pixels and returns a data URL. */
async function shrink(file, maxSide = 1024) {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = url; });
    const scale = Math.min(1, maxSide / Math.max(img.naturalWidth, img.naturalHeight));
    const w = Math.max(1, Math.round(img.naturalWidth * scale)), h = Math.max(1, Math.round(img.naturalHeight * scale));
    const c = document.createElement("canvas"); c.width = w; c.height = h;
    c.getContext("2d").drawImage(img, 0, 0, w, h);
    let data = c.toDataURL("image/webp", 0.85);
    if (!data.startsWith("data:image/webp")) data = c.toDataURL("image/png");
    return data;
  } finally { URL.revokeObjectURL(url); }
}

const CSS = `
:host { display: block; height: 100%; background: var(--primary-background-color); color: var(--primary-text-color);
  font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif); }
* { box-sizing: border-box; }
.top { display: flex; align-items: center; gap: 8px; height: 56px; padding: 0 12px; background: var(--app-header-background-color, var(--primary-color));
  color: var(--app-header-text-color, #fff); }
.top h1 { font-size: 20px; font-weight: 400; margin: 0 16px 0 4px; white-space: nowrap; }
.tabs { display: flex; gap: 2px; overflow-x: auto; }
.tabs button { background: none; border: 0; color: inherit; opacity: .75; font: inherit; font-size: 15px; padding: 16px 14px; cursor: pointer;
  border-bottom: 3px solid transparent; white-space: nowrap; }
.tabs button.on { opacity: 1; border-bottom-color: currentColor; }
main { padding: 16px; max-width: 1200px; margin: 0 auto; }
.card { background: var(--card-background-color, #fff); border-radius: var(--ha-card-border-radius, 12px);
  box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.15)); border: 1px solid var(--divider-color, transparent); padding: 16px; margin-bottom: 16px; }
.card h2 { font-size: 18px; font-weight: 500; margin: 0 0 12px; }
.muted { color: var(--secondary-text-color); font-size: 14px; }
.cols { display: grid; grid-template-columns: 240px 1fr; gap: 16px; align-items: start; }
:host([narrow]) .cols { grid-template-columns: 1fr; }
.list button.item { display: block; width: 100%; text-align: left; padding: 10px 12px; border: 0; background: none; color: inherit;
  font: inherit; border-radius: 8px; cursor: pointer; }
.list button.item.on { background: color-mix(in srgb, var(--primary-color) 16%, transparent); font-weight: 600; }
.list button.item small { display: block; color: var(--secondary-text-color); font-weight: 400; }
button.btn { font: inherit; font-size: 14px; padding: 8px 14px; border-radius: 8px; border: 1px solid var(--divider-color); cursor: pointer;
  background: var(--card-background-color); color: var(--primary-text-color); }
button.btn.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); border-color: var(--primary-color); }
button.btn.danger { color: var(--error-color, #c62828); }
button.btn:disabled { opacity: .45; cursor: default; }
button.icon { border: 0; background: none; color: inherit; cursor: pointer; padding: 6px; border-radius: 6px; font-size: 16px; line-height: 1; }
button.icon:hover { background: color-mix(in srgb, var(--primary-text-color) 10%, transparent); }
button.icon:disabled { opacity: .25; cursor: default; }
input, select { font: inherit; font-size: 15px; padding: 8px 10px; border-radius: 8px; border: 1px solid var(--divider-color);
  background: var(--card-background-color); color: var(--primary-text-color); min-width: 0; }
label.field { display: flex; flex-direction: column; gap: 4px; font-size: 13px; color: var(--secondary-text-color); margin-bottom: 12px; }
label.check { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; }
.row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.actions { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 16px; align-items: center; }
.steps { display: flex; flex-direction: column; gap: 6px; }
.step { display: grid; grid-template-columns: 56px 1fr 90px auto; gap: 8px; align-items: center; }
.thumb { width: 56px; height: 56px; border-radius: 8px; border: 1px dashed var(--divider-color); background: center / contain no-repeat;
  cursor: pointer; display: flex; align-items: center; justify-content: center; color: var(--secondary-text-color); font-size: 22px; }
.thumb.has { border-style: solid; }
.preview { display: flex; gap: 4px; margin-top: 8px; }
.preview > div { min-width: 0; display: flex; flex-direction: column; gap: 3px; }
.preview .pbox { height: 64px; border-radius: 6px; border: 1px solid var(--divider-color); background: center / contain no-repeat; position: relative; }
.preview .pbox span { position: absolute; bottom: 2px; left: 0; right: 0; text-align: center; font-size: 11px; font-weight: 700; }
.preview .ptitle { font-size: 11px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.preview .pbar { height: 6px; background: var(--divider-color); }
.dirty { color: var(--warning-color, #f57c00); font-size: 14px; }
.modal { position: fixed; inset: 0; background: rgba(0,0,0,.5); display: flex; align-items: center; justify-content: center; z-index: 10; padding: 16px; }
.modal .card { width: min(760px, 100%); max-height: 90vh; overflow: auto; margin: 0; }
.gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(110px, 1fr)); gap: 10px; margin: 12px 0; }
.tile { position: relative; border: 2px solid var(--divider-color); border-radius: 10px; height: 110px; background: center / contain no-repeat;
  background-origin: content-box; padding: 6px; cursor: pointer; }
.tile.on { border-color: var(--primary-color); }
.tile .del { position: absolute; top: 2px; right: 2px; background: var(--card-background-color); border-radius: 50%; }
.tile .name { position: absolute; left: 4px; right: 4px; bottom: 2px; font-size: 11px; text-align: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  background: color-mix(in srgb, var(--card-background-color) 80%, transparent); }
.events { display: flex; flex-direction: column; }
.ev { display: grid; grid-template-columns: 150px 1fr auto; gap: 8px; padding: 8px 0; border-bottom: 1px solid var(--divider-color); align-items: center; }
:host([narrow]) .ev { grid-template-columns: 1fr; gap: 2px; }
.badge { font-size: 12px; padding: 2px 8px; border-radius: 10px; white-space: nowrap; }
.badge.ok { background: color-mix(in srgb, var(--success-color, #43a047) 20%, transparent); }
.badge.no { background: color-mix(in srgb, var(--secondary-text-color) 15%, transparent); color: var(--secondary-text-color); }
.url { font-family: monospace; font-size: 15px; padding: 10px; border-radius: 8px; background: color-mix(in srgb, var(--primary-text-color) 6%, transparent);
  word-break: break-all; }
.err { color: var(--error-color, #c62828); }
.ok { color: var(--success-color, #2e7d32); }
.toast { position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%); background: #323232; color: #fff; padding: 10px 18px; border-radius: 8px;
  z-index: 20; font-size: 14px; }
footer { text-align: center; padding: 8px 0 24px; }
footer a { color: inherit; }
`;

class BildschemaPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "routines";
    this._data = null;
    this._routines = [];
    this._dirty = false;
    this._sel = null;
    this._picker = null; // { step: index }
    this._events = null;
    this._eventsErr = null;
    this._settings = null;
    this._busy = false;
    this.shadowRoot.addEventListener("click", (e) => this._click(e));
    this.shadowRoot.addEventListener("input", (e) => this._input(e));
    this.shadowRoot.addEventListener("change", (e) => this._change(e));
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    const lang = (hass.language || hass.locale?.language || "en").toLowerCase().startsWith("sv") ? "sv" : "en";
    if (lang !== LANG) { LANG = lang; if (!first) this._render(); }
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) menu.hass = hass;
    if (first) this._load();
  }
  set narrow(v) { this._narrow = v; this.toggleAttribute("narrow", !!v); const m = this.shadowRoot.querySelector("ha-menu-button"); if (m) m.narrow = v; }
  set panel(_v) {}

  async _ws(type, extra = {}) { return this._hass.callWS({ type: `bildschema/${type}`, ...extra }); }

  async _load() {
    try {
      this._apply(await this._ws("get"), true);
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._render();
  }

  _apply(data, routinesToo) {
    this._data = data;
    if (routinesToo) {
      this._routines = clone(data.routines);
      this._dirty = false;
      if (!this._routines.find((r) => r.id === this._sel)) this._sel = this._routines[0]?.id ?? null;
    }
    this._settings = clone(data.settings);
  }

  _toast(text, err = false) {
    const t = document.createElement("div");
    t.className = "toast"; if (err) t.style.background = "#b71c1c";
    t.textContent = text;
    this.shadowRoot.appendChild(t);
    setTimeout(() => t.remove(), err ? 6000 : 2500);
  }

  async _do(fn) {
    if (this._busy) return;
    this._busy = true;
    try { return await fn(); } catch (err) { this._toast(err.message || String(err), true); } finally { this._busy = false; }
  }

  _img(id) { return this._data?.images.find((i) => i.id === id); }
  get _routine() { return this._routines.find((r) => r.id === this._sel); }

  // ------------------------------------------------------------ render
  _render() {
    const root = this.shadowRoot;
    if (!this._hass) return;
    const tabs = [["routines", T("Rutiner")], ["calendar", T("Kalender")], ["display", T("Visning")]];
    let body = "";
    if (this._error) body = `<div class="card err">${esc(this._error)}</div>`;
    else if (!this._data) body = `<div class="card muted">…</div>`;
    else body = this._tab === "routines" ? this._renderRoutines() : this._tab === "calendar" ? this._renderCalendar() : this._renderDisplay();
    root.innerHTML = `<style>${CSS}</style>
      <div class="top"><ha-menu-button></ha-menu-button><h1>${esc(T("Bildschema"))}</h1>
        <nav class="tabs">${tabs.map(([k, l]) => `<button data-act="tab" data-tab="${k}" class="${this._tab === k ? "on" : ""}">${esc(l)}</button>`).join("")}</nav></div>
      <main>${body}
        <footer class="muted">Bildschema ${VERSION} · ${esc(T("Support"))}: <a href="https://servand.se" target="_blank" rel="noreferrer">${SUPPORT.name}</a> · <a href="mailto:${SUPPORT.email}">${SUPPORT.email}</a></footer>
      </main>
      ${this._picker ? this._renderPicker() : ""}`;
    const menu = root.querySelector("ha-menu-button");
    if (menu) { menu.hass = this._hass; menu.narrow = this._narrow; }
  }

  _renderRoutines() {
    const list = this._routines.map((r) => {
      const total = r.steps.reduce((a, s) => a + (Number(s.minutes) || 0), 0);
      return `<button class="item ${r.id === this._sel ? "on" : ""}" data-act="select" data-id="${r.id}">${esc(r.name || "…")}<small>${r.steps.length} · ${esc(dur(total))}</small></button>`;
    }).join("");
    const r = this._routine;
    let editor = `<div class="card muted">${esc(T("Inga rutiner ännu."))}</div>`;
    if (r) {
      const steps = r.steps.map((s, i) => {
        const img = this._img(s.image);
        return `<div class="step" data-i="${i}">
          <div class="thumb ${img ? "has" : ""}" data-act="pick" data-i="${i}" title="${esc(T("Välj bild"))}" ${img ? `style="background-image:url('${esc(img.url)}')"` : ""}>${img ? "" : "🖼"}</div>
          <input data-f="title" data-i="${i}" value="${esc(s.title)}" placeholder="${esc(T("Rubrik"))}">
          <input data-f="minutes" data-i="${i}" type="number" min="0.5" step="0.5" value="${esc(s.minutes)}" title="${esc(T("Minuter"))}">
          <div class="row" style="flex-wrap:nowrap">
            <button class="icon" data-act="up" data-i="${i}" title="${esc(T("Flytta upp"))}" ${i === 0 ? "disabled" : ""}>▲</button>
            <button class="icon" data-act="down" data-i="${i}" title="${esc(T("Flytta ner"))}" ${i === r.steps.length - 1 ? "disabled" : ""}>▼</button>
            <button class="icon" data-act="remove" data-i="${i}" title="${esc(T("Ta bort"))}">✕</button>
          </div></div>`;
      }).join("");
      const running = this._data.override?.routine === r.id;
      editor = `<div class="card">
        <label class="field">${esc(T("Namn"))}<input data-f="name" value="${esc(r.name)}"></label>
        <div class="muted" id="hintname" style="margin:-4px 0 14px">${T("Rutinen startar när en händelse i kalendern som heter <b>{0}</b> börjar.", esc(r.name))}</div>
        <h2>${esc(T("Moment"))}</h2>
        <div class="step muted" style="font-size:12px"><span></span><span>${esc(T("Rubrik"))}</span><span>${esc(T("Minuter"))}</span><span></span></div>
        <div class="steps">${steps}</div>
        <div class="actions" style="margin-top:8px"><button class="btn" data-act="addstep">${esc(T("+ Lägg till moment"))}</button>
          <span class="muted" id="total">${esc(T("Totalt {0}", dur(this._total(r))))}</span></div>
        <h2 style="margin-top:20px">${esc(T("Förhandsvisning"))}</h2>
        <div class="preview" id="preview">${this._previewHtml(r)}</div>
        <div class="actions">
          <button class="btn primary" data-act="save" ${this._dirty ? "" : "disabled"}>${esc(T("Spara"))}</button>
          <button class="btn" data-act="revert" ${this._dirty ? "" : "disabled"}>${esc(T("Ångra ändringar"))}</button>
          <button class="btn" data-act="startnow">${esc(running ? "▶ " : "")}${esc(T("Visa på skärmen nu"))}</button>
          <span style="flex:1"></span>
          <button class="btn danger" data-act="delroutine">${esc(T("Ta bort rutin"))}</button>
        </div>
        ${this._dirty ? `<div class="dirty" style="margin-top:8px">● ${esc(T("Osparade ändringar"))}</div>` : ""}
      </div>`;
    }
    return `<div class="cols">
      <div class="card list">${list}<div class="actions"><button class="btn" data-act="newroutine">+ ${esc(T("Ny rutin"))}</button></div></div>
      <div>${editor}</div></div>`;
  }

  _total(r) { return r.steps.reduce((a, s) => a + (Number(s.minutes) || 0), 0); }

  _previewHtml(r) {
    return r.steps.filter((s) => Number(s.minutes) > 0).map((s) => {
      const img = this._img(s.image);
      return `<div style="flex:${Number(s.minutes)} 1 0"><div class="pbox" ${img ? `style="background-image:url('${esc(img.url)}')"` : ""}><span>${esc(dur(s.minutes))}</span></div>
        <div class="ptitle">${esc(s.title)}</div><div class="pbar"></div></div>`;
    }).join("");
  }

  _renderPicker() {
    const r = this._routine;
    const cur = r?.steps[this._picker.step]?.image;
    const tiles = this._data.images.map((img) => `
      <div class="tile ${img.id === cur ? "on" : ""}" data-act="choose" data-id="${img.id}" style="background-image:url('${esc(img.url)}')">
        <button class="icon del" data-act="delimg" data-id="${img.id}" title="${esc(T("Ta bort"))}">✕</button>
        ${img.name ? `<div class="name">${esc(img.name)}</div>` : ""}</div>`).join("");
    return `<div class="modal" data-act="closepicker"><div class="card" data-stop="1">
      <h2>${esc(T("Välj bild"))}</h2>
      <div class="row">
        <label class="btn primary" style="display:inline-block">${esc(this._uploading ? T("Laddar upp …") : T("Ladda upp bilder"))}
          <input type="file" accept="image/*" multiple data-f="upload" style="display:none"></label>
        <button class="btn" data-act="choose" data-id="">${esc(T("Ingen bild"))}</button>
        <span style="flex:1"></span><button class="btn" data-act="closepicker">${esc(T("Stäng"))}</button>
      </div>
      ${tiles ? `<div class="gallery">${tiles}</div>` : `<p class="muted">${esc(T("Inga bilder ännu – ladda upp några."))}</p>`}
    </div></div>`;
  }

  _renderCalendar() {
    const cals = Object.values(this._hass.states).filter((s) => s.entity_id.startsWith("calendar."));
    const cur = this._settings.calendar || "";
    const opts = [`<option value="">${esc(T("– ingen –"))}</option>`]
      .concat(cals.map((c) => `<option value="${esc(c.entity_id)}" ${c.entity_id === cur ? "selected" : ""}>${esc(c.attributes.friendly_name || c.entity_id)}</option>`))
      .join("");
    const names = Object.fromEntries(this._data.routines.map((r) => [r.id, r.name]));
    let events = "";
    if (cur) {
      if (this._eventsErr) events = `<p class="err">${esc(this._eventsErr)}</p>`;
      else if (!this._events) events = `<p class="muted">…</p>`;
      else if (!this._events.length) events = `<p class="muted">${esc(T("Inga händelser."))}</p>`;
      else events = `<div class="events">${this._events.map((e) => {
        const when = e.all_day ? esc(this._day(e.date)) : `${esc(this._day(e.start))} ${esc(this._time(e.start))}`;
        const badge = e.all_day ? `<span class="badge no">${esc(T("heldag – används inte"))}</span>`
          : e.routine ? `<span class="badge ok">✓ ${esc(names[e.routine] || "")}</span>`
          : `<span class="badge no">${esc(T("ingen rutin heter så"))}</span>`;
        return `<div class="ev"><span>${when}</span><span>${esc(e.summary)}</span>${badge}</div>`;
      }).join("")}</div>`;
    }
    const today = new Date(); const pad = (n) => String(n).padStart(2, "0");
    const dateVal = `${today.getFullYear()}-${pad(today.getMonth() + 1)}-${pad(today.getDate())}`;
    const routineOpts = this._data.routines.map((r) => `<option value="${r.id}">${esc(r.name)}</option>`).join("");
    return `
      <div class="card"><h2>${esc(T("Välj kalender"))}</h2>
        ${cals.length ? `<select data-f="calendar">${opts}</select>` : `<p class="muted">${esc(T("Inga kalendrar hittades. Lägg till t.ex. Google Kalender under Inställningar → Enheter och tjänster."))}</p>`}
        <p class="muted">${esc(T("Händelser med samma namn som en rutin visar den rutinen. Rutinen startar när händelsen börjar och momentens längd bestämmer när den slutar. Heldagshändelser används inte."))}</p>
      </div>
      ${cur ? `<div class="card"><h2>${esc(T("Lägg in i kalendern"))}</h2>
        <div class="row">
          <label class="field">${esc(T("Rutin"))}<select id="addroutine">${routineOpts}</select></label>
          <label class="field">${esc(T("Datum"))}<input id="adddate" type="date" value="${dateVal}"></label>
          <label class="field">${esc(T("Starttid"))}<input id="addtime" type="time" value="07:00"></label>
          <button class="btn primary" data-act="addevent" ${routineOpts ? "" : "disabled"} style="margin-top:6px">${esc(T("Lägg in i kalendern"))}</button>
        </div>
        <p class="muted">${esc(T("Upprepade händelser (t.ex. varje vardag) skapar du direkt i Google Kalender."))}</p></div>
      <div class="card"><div class="row"><h2 style="flex:1;margin:0">${esc(T("Kommande 14 dagar"))}</h2><button class="btn" data-act="events">${esc(T("Uppdatera"))}</button></div>${events}</div>` : ""}`;
  }

  _day(iso) {
    const d = new Date(iso.length === 10 ? iso + "T12:00:00" : iso);
    const key = (x) => x.toDateString();
    const now = new Date(), tom = new Date(Date.now() + 864e5);
    if (key(d) === key(now)) return T("idag");
    if (key(d) === key(tom)) return T("i morgon");
    return d.toLocaleDateString(LANG === "sv" ? "sv-SE" : undefined, { weekday: "short", day: "numeric", month: "short" });
  }
  _time(iso) { return new Date(iso).toLocaleTimeString(LANG === "sv" ? "sv-SE" : undefined, { hour: "2-digit", minute: "2-digit" }); }

  _displayUrl() {
    const s = this._data.settings;
    const proto = s.https ? "https" : "http";
    const host = location.hostname;
    const key = s.require_key ? `?k=${encodeURIComponent(s.key)}` : "";
    return `${proto}://${host.includes(":") ? `[${host}]` : host}:${s.port}/${key}`;
  }

  _renderDisplay() {
    const s = this._settings, srv = this._data.server || {};
    const url = this._displayUrl();
    const ov = this._data.override;
    const ovName = ov ? this._data.routines.find((r) => r.id === ov.routine)?.name : null;
    const chk = (f, label) => `<label class="check"><input type="checkbox" data-s="${f}" ${s[f] ? "checked" : ""}>${esc(T(label))}</label>`;
    return `
      <div class="card"><h2>${esc(T("Helskärmssidan"))}</h2>
        <p class="muted">${esc(T("Sidan har en egen webbserver och kräver ingen inloggning i Home Assistant. Öppna adressen i webbläsaren på surfplattan, mobilen eller tv:n och tryck en gång för helskärm."))}</p>
        <p class="${srv.running ? "ok" : "err"}">${esc(srv.running ? T("Webbservern är igång.") : T("Webbservern är inte igång."))} ${srv.error ? esc(srv.error) : ""}</p>
        <div class="url">${esc(url)}</div>
        <div class="actions"><a class="btn primary" style="text-decoration:none;display:inline-block;padding:8px 14px;border-radius:8px;background:var(--primary-color);color:var(--text-primary-color,#fff)" href="${esc(url)}" target="_blank" rel="noreferrer">${esc(T("Öppna"))}</a>
          <button class="btn" data-act="copy">${esc(T("Kopiera adress"))}</button></div>
        <p class="muted">${esc(T("Använd Home Assistant-datorns adress i ditt lokala nätverk (inte Nabu Casa-adressen)."))}</p>
      </div>
      <div class="card"><h2>${esc(T("Just nu"))}</h2>
        ${ov ? `<div class="row"><span>${T("Startad för hand: <b>{0}</b>", esc(ovName || "?"))}</span><button class="btn" data-act="stopnow">${esc(T("Stoppa"))}</button></div>`
             : `<p class="muted" style="margin:0">${esc(T("Ingen rutin är startad för hand. Kalendern styr."))}</p>`}
      </div>
      <div class="card"><h2>${esc(T("Utseende"))}</h2>
        <label class="field">${esc(T("Tema"))}<select data-s="theme"><option value="dark" ${s.theme === "dark" ? "selected" : ""}>${esc(T("Mörkt"))}</option><option value="light" ${s.theme === "light" ? "selected" : ""}>${esc(T("Ljust"))}</option></select></label>
        ${chk("show_seconds", "Visa sekunder på klockan")}
        <label class="field">${esc(T("Visa rutinen så här många minuter före start"))}<input type="number" min="0" data-s="lead_minutes" value="${esc(s.lead_minutes)}"></label>
        <label class="field">${esc(T("Visa rutinen så här många minuter efter att den är klar"))}<input type="number" min="0" data-s="linger_minutes" value="${esc(s.linger_minutes)}"></label>
      </div>
      <div class="card"><h2>${esc(T("Webbserver"))}</h2>
        <label class="field">${esc(T("Port"))}<input type="number" min="1024" max="65535" data-s="port" value="${esc(s.port)}"></label>
        ${chk("https", "Använd HTTPS")}
        ${s.https ? `<label class="field">${esc(T("Certifikatfil"))}<input data-s="cert_file" value="${esc(s.cert_file)}"></label>
          <label class="field">${esc(T("Nyckelfil"))}<input data-s="key_file" value="${esc(s.key_file)}"></label>` : ""}
        ${chk("require_key", "Kräv åtkomstnyckel i adressen")}
        ${s.require_key ? `<div class="row"><button class="btn" data-act="newkey">${esc(T("Ny nyckel"))}</button></div>` : `<p class="muted">${esc(T("Utan nyckel kan alla i nätverket som når porten se sidan."))}</p>`}
      </div>
      <div class="actions"><button class="btn primary" data-act="savesettings">${esc(T("Spara inställningar"))}</button></div>`;
  }

  // ------------------------------------------------------------ events
  _click(e) {
    const el = e.target.closest("[data-act]");
    if (!el) return;
    if (el.dataset.act === "closepicker" && e.target.closest("[data-stop]") && !el.matches("button")) return;
    const act = el.dataset.act, i = Number(el.dataset.i);
    const r = this._routine;
    const changed = () => { this._dirty = true; this._render(); };
    switch (act) {
      case "tab":
        this._tab = el.dataset.tab;
        if (this._tab === "calendar") this._loadEvents();
        this._render(); break;
      case "select": this._sel = el.dataset.id; this._render(); break;
      case "newroutine": {
        const nr = { id: uid(), name: T("Ny rutin"), steps: [{ id: uid(), title: "", minutes: 5, image: null }] };
        this._routines.push(nr); this._sel = nr.id; changed(); break;
      }
      case "addstep": r.steps.push({ id: uid(), title: "", minutes: 5, image: null }); changed(); break;
      case "remove": r.steps.splice(i, 1); changed(); break;
      case "up": [r.steps[i - 1], r.steps[i]] = [r.steps[i], r.steps[i - 1]]; changed(); break;
      case "down": [r.steps[i + 1], r.steps[i]] = [r.steps[i], r.steps[i + 1]]; changed(); break;
      case "delroutine":
        if (!confirm(T("Ta bort rutinen \"{0}\"?", r.name))) return;
        this._routines = this._routines.filter((x) => x !== r); this._sel = this._routines[0]?.id ?? null; changed(); break;
      case "revert": this._routines = clone(this._data.routines); this._dirty = false;
        if (!this._routine) this._sel = this._routines[0]?.id ?? null; this._render(); break;
      case "save": this._saveRoutines(); break;
      case "startnow": this._startNow(); break;
      case "stopnow": this._do(async () => { this._apply(await this._ws("stop_now"), false); this._render(); }); break;
      case "pick": this._picker = { step: i }; this._render(); break;
      case "closepicker": this._picker = null; this._render(); break;
      case "choose": {
        e.stopPropagation();
        if (e.target.closest(".del")) return;
        r.steps[this._picker.step].image = el.dataset.id || null;
        this._picker = null; changed(); break;
      }
      case "delimg":
        e.stopPropagation();
        if (!confirm(T("Ta bort bilden från biblioteket? Den tas också bort från alla moment."))) return;
        this._do(async () => {
          const id = el.dataset.id;
          this._apply(await this._ws("delete_image", { image_id: id }), false);
          for (const rt of this._routines) for (const s of rt.steps) if (s.image === id) s.image = null;
          this._render();
        });
        break;
      case "events": this._loadEvents(); break;
      case "addevent": this._addEvent(); break;
      case "copy":
        navigator.clipboard?.writeText(this._displayUrl()).then(() => this._toast(T("Kopierat.")), () => {});
        break;
      case "newkey":
        if (!confirm(T("Skapa en ny nyckel? Skärmar med den gamla adressen slutar fungera."))) return;
        this._do(async () => { this._apply(await this._ws("new_key"), false); this._render(); });
        break;
      case "savesettings": this._saveSettings(); break;
    }
  }

  _input(e) {
    const t = e.target, f = t.dataset.f;
    const r = this._routine;
    if (!f || !r || f === "upload" || f === "calendar") return;
    if (f === "name") {
      r.name = t.value;
      const h = this.shadowRoot.getElementById("hintname");
      if (h) h.innerHTML = T("Rutinen startar när en händelse i kalendern som heter <b>{0}</b> börjar.", esc(r.name));
      const item = this.shadowRoot.querySelector(`.item[data-id="${r.id}"]`);
      if (item?.firstChild) item.firstChild.textContent = r.name || "…";
    } else if (f === "title") r.steps[Number(t.dataset.i)].title = t.value;
    else if (f === "minutes") r.steps[Number(t.dataset.i)].minutes = t.value === "" ? 0 : Number(t.value);
    if (!this._dirty) {
      this._dirty = true;
      // Enable the buttons without re-rendering (keeps focus in the field).
      for (const b of this.shadowRoot.querySelectorAll('[data-act="save"],[data-act="revert"]')) b.disabled = false;
    }
    const total = this.shadowRoot.getElementById("total");
    if (total) total.textContent = T("Totalt {0}", dur(this._total(r)));
    const prev = this.shadowRoot.getElementById("preview");
    if (prev) prev.innerHTML = this._previewHtml(r);
  }

  _change(e) {
    const t = e.target;
    if (t.dataset.f === "upload") { this._upload([...t.files]); return; }
    if (t.dataset.f === "calendar") {
      this._do(async () => {
        this._apply(await this._ws("save_settings", { settings: { calendar: t.value || null } }), false);
        this._events = null; this._render(); this._loadEvents();
      });
      return;
    }
    if (t.dataset.s) {
      const k = t.dataset.s;
      this._settings[k] = t.type === "checkbox" ? t.checked : t.type === "number" ? Number(t.value) : t.value;
      if (k === "https" || k === "require_key") this._render();
    }
  }

  // ------------------------------------------------------------ actions
  _clean() {
    return this._routines.map((r) => ({
      id: r.id, name: (r.name || "").trim(),
      steps: r.steps.map((s) => ({ id: s.id, title: s.title || "", minutes: Number(s.minutes) || 0, image: s.image || null })),
    }));
  }

  async _saveRoutines() {
    if (this._routines.some((r) => !(r.name || "").trim())) { this._toast(T("Rutinen måste ha ett namn."), true); return false; }
    return this._do(async () => {
      this._apply(await this._ws("save_routines", { routines: this._clean() }), true);
      this._toast(T("Sparat.")); this._render();
      return true;
    });
  }

  async _startNow() {
    if (this._dirty && !(await this._saveRoutines())) return;
    const id = this._sel;
    this._do(async () => { this._apply(await this._ws("start_now", { routine_id: id }), false); this._toast(T("Sparat.")); this._render(); });
  }

  async _saveSettings() {
    const s = this._settings;
    const send = { theme: s.theme, show_seconds: !!s.show_seconds, lead_minutes: Number(s.lead_minutes) || 0, linger_minutes: Number(s.linger_minutes) || 0,
      port: Number(s.port), https: !!s.https, cert_file: s.cert_file || "", key_file: s.key_file || "", require_key: !!s.require_key };
    this._do(async () => { this._apply(await this._ws("save_settings", { settings: send }), false); this._toast(T("Sparat.")); this._render(); });
  }

  async _upload(files) {
    if (!files.length) return;
    this._uploading = true; this._render();
    let last = null;
    for (const file of files) {
      try {
        const data = await shrink(file);
        const res = await this._ws("upload_image", { name: file.name.replace(/\.[^.]+$/, ""), data });
        this._apply(res, false);
        last = res.image.id;
      } catch (err) {
        this._toast(`${file.name}: ${err.message || T("Bilden kunde inte läsas.")}`, true);
      }
    }
    this._uploading = false;
    // A single upload goes straight onto the step.
    if (files.length === 1 && last && this._picker && this._routine) {
      this._routine.steps[this._picker.step].image = last;
      this._picker = null; this._dirty = true;
    }
    this._render();
  }

  async _loadEvents() {
    if (!this._settings?.calendar) return;
    try {
      const res = await this._ws("events", { days: 14 });
      this._events = res.events; this._eventsErr = null;
    } catch (err) { this._eventsErr = err.message || String(err); }
    if (this._tab === "calendar") this._render();
  }

  async _addEvent() {
    const root = this.shadowRoot;
    const routine = root.getElementById("addroutine").value, date = root.getElementById("adddate").value, time = root.getElementById("addtime").value;
    if (!routine || !date || !time) return;
    if (this._dirty && confirm(T("Spara rutinerna först?"))) { if (!(await this._saveRoutines())) return; }
    this._do(async () => {
      await this._ws("add_event", { routine_id: routine, start: `${date}T${time}:00` });
      this._toast(T("Händelsen är inlagd."));
      await this._loadEvents();
    });
  }
}

customElements.define("bildschema-panel", BildschemaPanel);
