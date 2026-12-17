/* Bildschema – the aquarium board: a screensaver with memory (the fish, their looks and ages come from the server).
 * Written for old browsers too (smart TVs, Raspberry Pi kiosks): ES5 only, one 2D canvas, at most 30 frames a second,
 * the still parts (water, sand, stones, corals) drawn once. Original code – SERVAND.se
 *
 * BildschemaAquarium.start(element, board, { now, low }) -> { id, update(board), stop() }
 * BildschemaAquarium.drawFish(canvas, fish)  – a still picture of one fish (the panel's list) */
(function () {
  "use strict";
  if (window.BildschemaAquarium) return;

  var TAU = Math.PI * 2;
  var SPEEDS = { slow: 0.55, normal: 1, fast: 1.7 };   // the eel's and the catfish's speed (settings)
  var ALGAE = { off: 0, little: 0.5, normal: 1, much: 2.2 };  // how much film grows on the glass
  // len: length (share of the tank's height); h: height of the body (share of its length); peak: where it is tallest;
  // speed: cruising speed (tank heights per second); wave: how much the body bends; top/bottom: shape above/below
  var KINDS = {
    tetra:   { len: 0.15, h: 0.2,  peak: 0.32, speed: 0.11, wave: 0.07, tail: "fork", school: true },
    angel:   { len: 0.17, h: 0.62, peak: 0.36, speed: 0.05, wave: 0.05, tail: "lyre", fins: "angel" },
    guppy:   { len: 0.12,  h: 0.24, peak: 0.3,  speed: 0.12, wave: 0.08, tail: "fan" },
    discus:  { len: 0.2,   h: 0.82, peak: 0.45, speed: 0.045, wave: 0.04, tail: "round", fins: "fringe", mouth: "round" },
    sword:   { len: 0.18,  h: 0.27, peak: 0.33, speed: 0.1, wave: 0.07, tail: "sword" },
    eel:     { len: 0.3,   h: 0.055, peak: 0.08, speed: 0.2, wave: 0.22, tail: "none", fins: "eel", bottom: true, hides: true, segs: 22 },
    catfish: { len: 0.117, h: 0.2,  peak: 0.25, speed: 0.035, wave: 0.05, tail: "fork", bottom: true, top: 1.15, under: 0.55, whiskers: true },
    // The crayfish crawls on the bottom (drawn by paintCrayfish), hops backwards now and then and digs itself down.
    crayfish: { len: 0.22, h: 0.3, peak: 0.3, speed: 0.035, wave: 0, tail: "none", bottom: true, crawl: true }
  };

  /* ---------------------------------------------------------- small helpers */
  function rng(seed) {  // mulberry32: the same layout every time from the same seed
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul ? Math.imul(t ^ (t >>> 15), t | 1) : ((t ^ (t >>> 15)) * (t | 1)) >>> 0;
      t ^= t + (Math.imul ? Math.imul(t ^ (t >>> 7), t | 61) : ((t ^ (t >>> 7)) * (t | 61)) >>> 0);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function hash(s) { var h = 2166136261; s = String(s); for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = (h * 16777619) >>> 0; } return h; }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function rgb(hex) { var n = parseInt(String(hex || "#888888").slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
  function mix(c, d, k) { return [c[0] + (d[0] - c[0]) * k, c[1] + (d[1] - c[1]) * k, c[2] + (d[2] - c[2]) * k]; }
  function css(c, a) { return "rgba(" + Math.round(c[0]) + "," + Math.round(c[1]) + "," + Math.round(c[2]) + "," + (a == null ? 1 : a) + ")"; }
  function hsl(h, s, l, a) { return "hsla(" + Math.round(h) + "," + Math.round(s) + "%," + Math.round(l) + "%," + (a == null ? 1 : a) + ")"; }
  var raf = window.requestAnimationFrame || window.webkitRequestAnimationFrame || function (cb) { return setTimeout(function () { cb(Date.now()); }, 33); };
  var caf = window.cancelAnimationFrame || window.webkitCancelAnimationFrame || clearTimeout;

  /** How far grown (0.35 … 1) after `ms` with `weeks` to full size. */
  function growth(ms, weeks) { return weeks <= 0 ? 1 : clamp(0.35 + 0.65 * ms / (weeks * 7 * 864e5), 0.35, 1); }

  /* ---------------------------------------------------------- the look of a fish */
  function look(f) {
    var k = KINDS[f.kind] || KINDS.tetra, r = rng(hash(f.id || f.kind)), c1 = rgb(f.c1), c2 = rgb(f.c2), c3 = rgb(f.c3), i;
    var marks = [];  // dots and spots: where on the body (t along it, v across it), how big
    var n = f.pattern === 3 ? 12 : f.pattern === 4 ? 5 : 0;
    for (i = 0; i < n; i++) marks.push([0.15 + r() * 0.72, r() * 1.6 - 0.8, f.pattern === 3 ? 0.07 + r() * 0.05 : 0.16 + r() * 0.16]);
    return { k: k, pattern: f.pattern || 0, c1: c1, c2: c2, c3: c3, marks: marks,
      body: css(c1), pat: css(c2, 0.92), fin: css(f.pattern === 7 ? c2 : c3, 0.78), edge: css(f.pattern === 7 ? c3 : mix(c3, [0, 0, 0], 0.3), 0.9),
      dark: css(mix(c1, [0, 0, 0], 0.45)), light: css(mix(c1, [255, 255, 255], 0.45)) };
  }

  /** Half the body's height at t (0 = nose, 1 = tail root), as a share of the fish's length. */
  function halfH(k, t) {
    var p = k.peak, w = t < p ? Math.sqrt(t / p) : Math.pow((1 - t) / (1 - p), 1.1);
    return Math.max(k.h * 0.5 * w, k.h * (k.fins === "eel" ? 0.12 : 0.07));
  }

  /** The body's outline along a bending spine: arrays of x, y (centre) and half height, nose first. */
  function spine(k, L, phase, amp) {
    var n = k.segs || 12, xs = [], ys = [], hs = [], i, t;
    for (i = 0; i <= n; i++) {
      t = i / n;
      xs.push(L * (0.5 - t));
      ys.push(Math.sin(phase - t * (k.fins === "eel" ? 9 : 4)) * amp * L * Math.pow(t, k.fins === "eel" ? 1 : 1.6));
      hs.push(halfH(k, t) * L);
    }
    return { x: xs, y: ys, h: hs, n: n };
  }

  function bodyPath(ctx, s, k, grow) {
    var i, top = (k.top || 1) * grow, under = (k.under || 1) * grow;
    ctx.beginPath();
    ctx.moveTo(s.x[0], s.y[0]);
    for (i = 1; i <= s.n; i++) ctx.lineTo(s.x[i], s.y[i] - s.h[i] * top);
    for (i = s.n; i >= 1; i--) ctx.lineTo(s.x[i], s.y[i] + s.h[i] * under);
    ctx.closePath();
  }

  /** One fish in its own coordinates: nose to the right at (L/2, 0). */
  function paintFish(ctx, lk, L, phase, amp, flap, simple) {
    var k = lk.k, s = spine(k, L, phase, amp), n = s.n, tx = s.x[n], ty = s.y[n], i;
    var ang = Math.atan2(s.y[n] - s.y[n - 1], s.x[n] - s.x[n - 1]);  // the direction the tail points
    ctx.fillStyle = lk.fin;
    ctx.strokeStyle = lk.edge;
    ctx.lineWidth = Math.max(1, L * 0.012);
    // Fins behind the body.
    if (k.fins === "fringe" || k.fins === "eel") {  // all around (discus) / along the back and belly (eel)
      bodyPath(ctx, s, k, k.fins === "eel" ? 1.9 : 1.2);
      ctx.fill();
    }
    if (k.fins === "angel") {  // tall sail above and below
      var a = Math.round(n * 0.2), b = Math.round(n * 0.62);
      ctx.beginPath();
      ctx.moveTo(s.x[a], s.y[a] - s.h[a]);
      ctx.quadraticCurveTo(s.x[b] + L * 0.05, s.y[b] - L * 0.75, s.x[n] - L * 0.12, s.y[n] - L * 0.62 + flap * L * 0.04);
      ctx.lineTo(s.x[b + 1] || tx, s.y[b + 1] - s.h[b + 1]);
      ctx.closePath(); ctx.fill();
      ctx.beginPath();
      ctx.moveTo(s.x[a + 1], s.y[a + 1] + s.h[a + 1]);
      ctx.quadraticCurveTo(s.x[b] + L * 0.05, s.y[b] + L * 0.72, s.x[n] - L * 0.12, s.y[n] + L * 0.6 - flap * L * 0.04);
      ctx.lineTo(s.x[b + 1] || tx, s.y[b + 1] + s.h[b + 1]);
      ctx.closePath(); ctx.fill();
    } else if (k.fins !== "fringe" && k.fins !== "eel") {  // a small dorsal fin
      var d = Math.round(n * 0.38);
      ctx.beginPath();
      ctx.moveTo(s.x[d], s.y[d] - s.h[d] * (k.top || 1) * 0.9);
      ctx.lineTo(s.x[d + 2] - L * 0.04, s.y[d + 2] - s.h[d] * (k.top || 1) - L * 0.09);
      ctx.lineTo(s.x[d + 3], s.y[d + 3] - s.h[d + 3] * (k.top || 1) * 0.9);
      ctx.closePath(); ctx.fill();
    }
    // The tail.
    ctx.save();
    ctx.translate(tx, ty);
    ctx.rotate(ang);
    var T = L * (k.tail === "fan" ? 0.42 : k.tail === "lyre" ? 0.34 : k.tail === "round" ? 0.16 : 0.22), wag = flap * 0.25;
    ctx.beginPath();
    if (k.tail === "fan") {
      ctx.moveTo(0, 0);
      ctx.quadraticCurveTo(T * 0.6, -T * 0.9 - wag * T, T * 1.05, -T * 0.55);
      ctx.quadraticCurveTo(T * 1.25, wag * T, T * 1.05, T * 0.55);
      ctx.quadraticCurveTo(T * 0.6, T * 0.9 - wag * T, 0, 0);
    } else if (k.tail === "round") {
      ctx.moveTo(0, -T * 0.4); ctx.quadraticCurveTo(T * 1.3, wag * T, 0, T * 0.4);
    } else if (k.tail === "lyre") {
      ctx.moveTo(0, 0); ctx.lineTo(T * 1.1, -T * 0.75 + wag * T); ctx.quadraticCurveTo(T * 0.45, 0, T * 1.1, T * 0.75 + wag * T); ctx.closePath();
    } else if (k.tail === "sword") {
      ctx.moveTo(0, 0); ctx.lineTo(T, -T * 0.55 + wag * T); ctx.lineTo(T * 0.8, T * 0.1);
      ctx.lineTo(T * 2.4, T * 0.45 + wag * T); ctx.lineTo(T * 0.9, T * 0.55); ctx.closePath();
    } else if (k.tail !== "none") {  // forked
      ctx.moveTo(0, 0); ctx.lineTo(T, -T * 0.7 + wag * T); ctx.lineTo(T * 0.55, wag * T * 0.5); ctx.lineTo(T, T * 0.7 + wag * T); ctx.closePath();
    }
    ctx.fill();
    if (!simple && k.tail !== "none") ctx.stroke();
    if (k.tail === "sword") { ctx.fillStyle = lk.pat; ctx.beginPath(); ctx.moveTo(T * 0.85, T * 0.2); ctx.lineTo(T * 2.4, T * 0.45 + wag * T); ctx.lineTo(T * 0.9, T * 0.5); ctx.fill(); }
    ctx.restore();
    // The body and its pattern.
    bodyPath(ctx, s, k, 1);
    ctx.fillStyle = lk.body;
    ctx.fill();
    if (lk.pattern && lk.pattern !== 7) {
      ctx.save();
      bodyPath(ctx, s, k, 1);
      ctx.clip();
      ctx.fillStyle = lk.pat;
      ctx.strokeStyle = lk.pat;
      var H = L * k.h;
      if (lk.pattern === 1 || lk.pattern === 6) {  // stripes across / tiger stripes (slanted, uneven)
        for (i = 2; i < n - 1; i += lk.pattern === 1 ? Math.max(2, Math.round(n / 5)) : Math.max(1, Math.round(n / 8))) {
          var w = L * (lk.pattern === 1 ? 0.07 : 0.035 + 0.02 * ((i * 7) % 3)), sl = lk.pattern === 6 ? H * 0.35 : 0;
          ctx.beginPath();
          ctx.moveTo(s.x[i] - w / 2 + sl, s.y[i] - H); ctx.lineTo(s.x[i] + w / 2 + sl, s.y[i] - H);
          ctx.lineTo(s.x[i] + w / 2 - sl, s.y[i] + H); ctx.lineTo(s.x[i] - w / 2 - sl, s.y[i] + H);
          ctx.fill();
        }
      } else if (lk.pattern === 2) {  // a long stripe from the eye to the tail
        ctx.lineWidth = Math.max(1.5, L * k.h * 0.22);
        ctx.beginPath();
        ctx.moveTo(s.x[1], s.y[1] - s.h[1] * 0.15);
        for (i = 2; i <= n; i++) ctx.lineTo(s.x[i], s.y[i] - s.h[i] * 0.15);
        ctx.stroke();
      } else if (lk.pattern === 3 || lk.pattern === 4) {  // dots / spots
        for (i = 0; i < lk.marks.length; i++) {
          var m = lk.marks[i], j = Math.round(m[0] * n);
          ctx.beginPath();
          ctx.arc(s.x[j], s.y[j] + m[1] * s.h[j] * 0.7, Math.max(1, m[2] * H * (k.fins === "eel" ? 2.2 : 1)), 0, TAU);
          ctx.fill();
        }
      } else if (lk.pattern === 5) {  // nose in one colour, tail in the other
        var g = ctx.createLinearGradient(s.x[0], 0, s.x[n], 0);
        g.addColorStop(0.15, css(lk.c1, 0)); g.addColorStop(0.85, lk.pat);
        ctx.fillStyle = g;
        ctx.fillRect(s.x[n] - L, -L, L * 2, L * 2);
      }
      ctx.restore();
    }
    if (!simple) {  // darker back, lighter belly
      var sh = ctx.createLinearGradient(0, -L * k.h * 0.5, 0, L * k.h * 0.5);
      sh.addColorStop(0, "rgba(0,0,0,0.3)"); sh.addColorStop(0.55, "rgba(255,255,255,0.12)"); sh.addColorStop(1, "rgba(0,0,0,0.12)");
      bodyPath(ctx, s, k, 1);
      ctx.fillStyle = sh;
      ctx.fill();
    }
    // The mouth at the tip of the nose: closed it is a short line, open a dark wedge with lips around it.
    if (!k.whiskers) {
      var mo = lk.mouth || 0, nx = s.x[0], ny = s.y[0] + s.h[1] * 0.12, md = L * (k.fins === "eel" ? 0.04 : 0.11), mh = L * (k.fins === "eel" ? 0.018 : 0.06) * mo;
      ctx.strokeStyle = lk.dark; ctx.lineWidth = Math.max(0.8, L * 0.012); ctx.lineCap = "round";
      var ms = lk.mouthStyle || k.mouth;
      if (ms === "round" || ms === "lips") {
        // Pursed lips just under the forehead: a ring that opens to an "o" (round) or a small lip pad (lips).
        var cx = nx - L * 0.022, cy = ny + L * 0.01, rx = L * 0.022, ry = L * (0.009 + 0.026 * mo);
        if (ms === "lips" || (mo >= 0.15 && mo < 0.75)) { cx = nx - L * 0.012; rx = L * 0.016; }
        ctx.fillStyle = lk.light; ctx.beginPath(); ctx.ellipse(cx, cy, rx + L * 0.01, ry + L * 0.01, 0, 0, 6.2832); ctx.fill();
        ctx.fillStyle = "rgba(25,10,10,0.9)";
        if (mo < 0.15) { ctx.strokeStyle = "rgba(25,10,10,0.9)"; ctx.lineWidth = Math.max(0.8, L * 0.008); ctx.beginPath(); ctx.moveTo(cx - rx, cy); ctx.lineTo(cx + rx * 0.9, cy); ctx.stroke(); }
        else { ctx.beginPath(); ctx.ellipse(cx, cy, rx * 0.75, ry * 0.8, 0, 0, 6.2832); ctx.fill(); }
      } else if (mo < 0.15) { ctx.beginPath(); ctx.moveTo(nx - L * 0.004, ny); ctx.lineTo(nx - md, ny + L * 0.006); ctx.stroke(); }
      else {
        ctx.fillStyle = "rgba(25,10,10,0.9)";
        ctx.beginPath(); ctx.moveTo(nx + L * 0.006, ny - mh); ctx.lineTo(nx - md, ny); ctx.lineTo(nx + L * 0.006, ny + mh); ctx.closePath(); ctx.fill();
        ctx.strokeStyle = lk.light; ctx.lineWidth = Math.max(0.8, L * 0.014);
        ctx.beginPath(); ctx.moveTo(nx + L * 0.006, ny - mh); ctx.lineTo(nx - md, ny); ctx.lineTo(nx + L * 0.006, ny + mh); ctx.stroke();
      }
    }
    // A pectoral fin that flaps, the eye, whiskers.
    var p = Math.round(n * 0.25);
    ctx.fillStyle = lk.fin;
    ctx.beginPath();
    ctx.ellipse ? ctx.ellipse(s.x[p] - L * 0.04, s.y[p] + s.h[p] * 0.35, L * 0.07, L * 0.025, 0.5 + flap * 0.4, 0, TAU)
      : ctx.arc(s.x[p] - L * 0.04, s.y[p] + s.h[p] * 0.35, L * 0.035, 0, TAU);
    ctx.fill();
    var ex = L * (k.fins === "eel" ? 0.465 : 0.37), ey = s.y[1] - s.h[1] * 0.25 * (k.top || 1), er = Math.max(1.2, L * (k.fins === "eel" ? 0.012 : 0.045));
    ctx.fillStyle = "#f4f4ef"; ctx.beginPath(); ctx.arc(ex, ey, er, 0, TAU); ctx.fill();
    ctx.fillStyle = "#111"; ctx.beginPath(); ctx.arc(ex + er * 0.2, ey, er * 0.6, 0, TAU); ctx.fill();
    if (k.whiskers) {
      // A big sucker mouth under the nose that chews its way along: its shape keeps changing.
      var ch = lk.chew || 0, mx = L * 0.47, my = s.y[0] + L * 0.05;
      ctx.fillStyle = lk.dark;
      ctx.beginPath(); ctx.ellipse ? ctx.ellipse(mx, my, L * 0.075 * (1 + 0.25 * ch), L * 0.05 * (1 - 0.3 * ch), -0.5, 0, TAU) : ctx.arc(mx, my, L * 0.06, 0, TAU); ctx.fill();
      ctx.fillStyle = "rgba(25,12,8,0.9)";
      ctx.beginPath(); ctx.ellipse ? ctx.ellipse(mx + L * 0.01, my + L * 0.005, L * 0.045 * (0.4 + 0.6 * (1 - ch)), L * 0.03 * (0.3 + 0.7 * ch), -0.5, 0, TAU) : ctx.arc(mx, my, L * 0.03, 0, TAU); ctx.fill();
      ctx.strokeStyle = lk.dark; ctx.lineWidth = Math.max(1, L * 0.012);
      for (i = -1; i <= 1; i += 2) {
        ctx.beginPath(); ctx.moveTo(L * 0.48, s.y[0] + L * 0.02);
        ctx.quadraticCurveTo(L * 0.62, L * (0.03 + 0.05 * i) + flap * L * 0.02, L * 0.66, L * (0.09 + 0.06 * i));
        ctx.stroke();
      }
    }
  }

  /** The catfish seen from below while it cleans the glass: a round sucker mouth, broad fins spread out. */
  function paintBelly(ctx, lk, L, flap, suck) {
    var W = L * 0.2, i, j;
    function fan(x, y, len, a0, a1, rays) {  // a fin with rays, fanning out from (x, y)
      ctx.beginPath(); ctx.moveTo(x, y);
      for (j = 0; j <= 8; j++) { var a = a0 + (a1 - a0) * j / 8; ctx.lineTo(x + Math.cos(a) * len, y + Math.sin(a) * len * (0.9 + 0.1 * Math.sin(j * 1.7))); }
      ctx.closePath(); ctx.fillStyle = lk.fin; ctx.fill();
      ctx.strokeStyle = lk.dark; ctx.lineWidth = Math.max(0.6, L * 0.006);
      for (j = 1; j < rays; j++) { var b = a0 + (a1 - a0) * j / rays; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + Math.cos(b) * len * 0.95, y + Math.sin(b) * len * 0.95); ctx.stroke(); }
    }
    fan(-L * 0.42, 0, L * 0.2, Math.PI * 0.82 + flap * 0.05, Math.PI * 1.18 + flap * 0.05, 6);  // the tail
    for (i = -1; i <= 1; i += 2) {
      fan(L * 0.16, i * W * 0.7, L * 0.24, i * (0.35 + flap * 0.06), i * (1.9 + flap * 0.06), 7);   // pectoral fins, spread wide
      fan(-L * 0.12, i * W * 0.45, L * 0.14, i * 1.2, i * 2.4, 5);                                 // pelvic fins
    }
    ctx.beginPath();  // the body: a wide flat head, narrowing to the tail
    ctx.moveTo(L * 0.4, 0);
    ctx.bezierCurveTo(L * 0.4, -W * 1.25, L * 0.05, -W * 1.05, -L * 0.44, -W * 0.18);
    ctx.lineTo(-L * 0.44, W * 0.18);
    ctx.bezierCurveTo(L * 0.05, W * 1.05, L * 0.4, W * 1.25, L * 0.4, 0);
    ctx.fillStyle = css(mix(lk.c1, [255, 255, 255], 0.18)); ctx.fill();
    ctx.fillStyle = lk.dark;
    for (i = 0; i < lk.marks.length; i++) { ctx.beginPath(); ctx.arc(-L * 0.3 + lk.marks[i][0] * L * 0.45, lk.marks[i][1] * W * 0.55, Math.max(1, W * 0.07), 0, TAU); ctx.fill(); }
    // The big sucker mouth, chewing: the lips stretch one way and then the other, the opening goes round to slit.
    var mx = L * 0.28, mr = W * 0.72;
    ctx.fillStyle = lk.body;
    ctx.beginPath(); ctx.ellipse ? ctx.ellipse(mx, 0, mr * (1 + 0.18 * (suck - 0.5)), mr * (1 - 0.18 * (suck - 0.5)), 0, 0, TAU) : ctx.arc(mx, 0, mr, 0, TAU); ctx.fill();
    ctx.strokeStyle = lk.dark; ctx.lineWidth = Math.max(1, L * 0.012);
    ctx.beginPath(); ctx.ellipse ? ctx.ellipse(mx, 0, mr * 0.8 * (1 + 0.18 * (suck - 0.5)), mr * 0.8 * (1 - 0.18 * (suck - 0.5)), 0, 0, TAU) : ctx.arc(mx, 0, mr * 0.8, 0, TAU); ctx.stroke();
    ctx.fillStyle = "rgba(40,18,12,0.92)";
    ctx.beginPath(); ctx.ellipse ? ctx.ellipse(mx + mr * 0.08, 0, mr * (0.15 + 0.35 * suck), mr * (0.55 - 0.3 * suck), 0, 0, TAU) : ctx.arc(mx, 0, mr * 0.4, 0, TAU); ctx.fill();
    ctx.strokeStyle = lk.dark; ctx.lineWidth = Math.max(1, L * 0.01);
    for (i = -1; i <= 1; i += 2) { ctx.beginPath(); ctx.moveTo(mx + mr * 0.7, i * mr * 0.7); ctx.quadraticCurveTo(mx + mr * 1.3, i * mr * 1.1, mx + mr * 1.4, i * mr * (1.6 + flap * 0.1)); ctx.stroke(); }
  }

  /* ---------------------------------------------------------- the crayfish */
  // The crayfish crawls a bit down in the sand (not on its back edge), where the items stand too – so the mound it
  // digs and the sand it whirls up are on the bottom, not above it.
  var CRAWL = 0.022;
  /** The crayfish facing right; the origin is the ground under its body, S its length. step: the legs and antennae,
      curl: the tail folded under (0 … 1, the hop backwards), open: the claws. */
  function paintCrayfish(ctx, lk, S, step, curl, open) {
    var C1 = lk.body, C2 = lk.dark, C3 = css(mix(lk.c1, [255, 255, 255], 0.25)), i, j;
    ctx.lineCap = "round";
    ctx.strokeStyle = C2; ctx.lineWidth = S * 0.025;
    for (i = 0; i < 4; i++) {  // four pairs of legs, behind
      var lx = S * (0.12 - i * 0.09), kk = Math.sin(step + i * 1.3) * S * 0.03;
      ctx.beginPath(); ctx.moveTo(lx, -S * 0.12); ctx.lineTo(lx + S * 0.05 + kk, -S * 0.05); ctx.lineTo(lx + S * 0.07 + kk, 0); ctx.stroke();
    }
    // The tail: six segments (curling under when it hops) and the fan.
    var tx = -S * 0.08, ty = -S * 0.15, a = Math.PI - 0.12, segs = [];
    for (i = 0; i < 6; i++) { var len = S * 0.07, w = S * (0.1 - i * 0.009); a += curl * 0.28 - 0.05; segs.push([tx, ty, a, len, w]); tx += Math.cos(a) * len; ty += Math.sin(a) * len; }
    for (i = segs.length - 1; i >= 0; i--) {
      var g = segs[i];
      ctx.save(); ctx.translate(g[0], g[1]); ctx.rotate(-g[2] + Math.PI);
      ctx.fillStyle = lgrad(ctx, 0, -g[4], 0, g[4] * 0.4, C3, C1);
      ctx.beginPath(); ctx.moveTo(0, -g[4] * 0.9); ctx.lineTo(-g[3] * 1.1, -g[4] * 0.8); ctx.lineTo(-g[3] * 1.1, g[4] * 0.3); ctx.lineTo(0, g[4] * 0.35); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = C2; ctx.lineWidth = Math.max(1, S * 0.008); ctx.beginPath(); ctx.moveTo(0, -g[4] * 0.9); ctx.lineTo(0, g[4] * 0.35); ctx.stroke();
      ctx.restore();
    }
    var e = segs[5];
    ctx.save(); ctx.translate(e[0] + Math.cos(e[2]) * e[3] * 1.1, e[1] + Math.sin(e[2]) * e[3] * 1.1); ctx.rotate(-e[2] + Math.PI);
    ctx.fillStyle = C1;
    for (j = -2; j <= 2; j++) { ctx.beginPath(); ctx.moveTo(0, -S * 0.02); ctx.lineTo(-S * 0.12, -S * 0.05 + j * S * 0.035); ctx.lineTo(-S * 0.1, j * S * 0.04 + S * 0.02); ctx.closePath(); ctx.fill(); }
    ctx.restore();
    // The shell over the front of the body, the eye and the long antennae.
    ctx.fillStyle = lgrad(ctx, 0, -S * 0.28, 0, -S * 0.06, C3, C1);
    ctx.beginPath(); ctx.moveTo(-S * 0.1, -S * 0.24); ctx.quadraticCurveTo(S * 0.12, -S * 0.32, S * 0.3, -S * 0.2); ctx.lineTo(S * 0.38, -S * 0.17); ctx.lineTo(S * 0.3, -S * 0.12);
    ctx.quadraticCurveTo(S * 0.1, -S * 0.05, -S * 0.1, -S * 0.07); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = C2; ctx.lineWidth = Math.max(1, S * 0.008);
    ctx.beginPath(); ctx.moveTo(S * 0.08, -S * 0.29); ctx.quadraticCurveTo(S * 0.12, -S * 0.18, S * 0.08, -S * 0.08); ctx.stroke();
    ctx.fillStyle = "#111"; ctx.beginPath(); ctx.arc(S * 0.3, -S * 0.23, S * 0.022, 0, TAU); ctx.fill();
    ctx.strokeStyle = C2; ctx.lineWidth = Math.max(1, S * 0.01);
    for (i = 0; i < 2; i++) {
      ctx.beginPath(); ctx.moveTo(S * 0.36, -S * 0.19);
      ctx.bezierCurveTo(S * 0.6, -S * (0.4 + i * 0.1), S * 0.8, -S * (0.25 + i * 0.15) + Math.sin(step * 0.7 + i) * S * 0.03, S * 1.0, -S * (0.45 + i * 0.1) + Math.sin(step * 0.5 + i * 2) * S * 0.04);
      ctx.stroke();
    }
    // The two big claws, forward.
    for (i = 0; i < 2; i++) {
      ctx.save(); ctx.translate(S * 0.26, -S * 0.11 + (i ? S * 0.05 : 0)); ctx.scale(1.5, 1.5); if (i) ctx.globalAlpha *= 0.85;
      ctx.strokeStyle = C1; ctx.lineWidth = S * 0.04;
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(S * 0.12, S * 0.03); ctx.lineTo(S * 0.2, -S * 0.04); ctx.stroke();
      ctx.translate(S * 0.2, -S * 0.04); ctx.fillStyle = lgrad(ctx, 0, -S * 0.06, 0, S * 0.06, C3, C1);
      ctx.beginPath(); ctx.moveTo(0, -S * 0.03); ctx.quadraticCurveTo(S * 0.12, -S * 0.08, S * 0.24, -S * 0.04 - open * S * 0.05); ctx.quadraticCurveTo(S * 0.12, -S * 0.005, S * 0.02, S * 0.01); ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.moveTo(S * 0.02, S * 0.02); ctx.quadraticCurveTo(S * 0.13, S * 0.05, S * 0.22, S * 0.01 + open * S * 0.04); ctx.quadraticCurveTo(S * 0.12, 0, S * 0.02, -S * 0.005); ctx.closePath(); ctx.fill();
      ctx.restore();
    }
  }

  /** The sand over a crayfish that has dug itself down: a mound (grow 0 … 1) with an antenna sticking out. */
  function paintMound(ctx, lk, S, grow, t, lamp) {
    if (grow <= 0) return;
    var w = S * 0.6, h = S * 0.22 * grow;
    ctx.fillStyle = lgrad(ctx, 0, -h, 0, S * 0.03, lamp ? "#e2cc98" : "#454031", lamp ? "#c4a874" : "#2c281e");
    ctx.beginPath(); ctx.moveTo(-w, S * 0.03); ctx.bezierCurveTo(-w * 0.75, -h * 1.25, w * 0.75, -h * 1.3, w, S * 0.03); ctx.closePath(); ctx.fill();
    ctx.fillStyle = "rgba(0,0,0," + (lamp ? 0.12 : 0.2) + ")";
    for (var i = 0; i < 14; i++) ctx.fillRect(-w * 0.7 + ((i * 37) % 14) / 14 * w * 1.4, -h * 0.8 + ((i * 53) % 9) / 9 * h * 0.8, Math.max(1, S * 0.012), Math.max(1, S * 0.012));
    if (grow < 0.6) return;
    ctx.strokeStyle = lk.dark; ctx.lineWidth = Math.max(1, S * 0.012); ctx.lineCap = "round";
    var wig = Math.sin(t / 900) * S * 0.04;
    ctx.beginPath(); ctx.moveTo(w * 0.45, -h * 0.7); ctx.bezierCurveTo(w * 0.7, -h * 1.8, w * 0.95, -h * 1.6 + wig, w * 1.2, -h * 2.4 + wig); ctx.stroke();
  }

  /** The half-eaten cinnamon bun on the sand (drawn once, into the still background). side: where the bite is. */
  function makeBun(g, lamp) {
    var sp = document.createElement("canvas"), px = Math.ceil(g.r * 1.7), py = Math.ceil(g.r * 1.2);
    sp.width = px * 2; sp.height = py * 2;
    paintBun(sp.getContext("2d"), { x: px, y: py, r: g.r, side: g.side }, lamp);
    return { img: sp, x: Math.round(g.x - px), y: Math.round(g.y - py) };
  }

  function paintBun(ctx, g, lamp) {
    var r = g.r, o = document.createElement("canvas"), pad = Math.ceil(r * 1.2);
    o.width = o.height = pad * 2;
    var y = o.getContext("2d"), i;
    y.translate(pad, pad); y.scale(g.side, 1);
    var body = function () { y.beginPath(); y.ellipse(0, 0, r, r * 0.62, 0, 0, TAU); };
    var bg = y.createRadialGradient(-r * 0.2, -r * 0.26, r * 0.1, 0, 0, r);
    bg.addColorStop(0, "#e7a967"); bg.addColorStop(1, "#a8622c");
    body(); y.fillStyle = bg; y.fill();
    y.save(); body(); y.clip();
    y.strokeStyle = "#6b3410"; y.lineWidth = r * 0.074; y.lineCap = "round"; y.beginPath();
    for (var t = 0; t < 5.2 * Math.PI; t += 0.1) { var rr = r * (0.063 + t * 0.056), px = Math.cos(t) * rr, py = Math.sin(t) * rr * 0.62; if (t) y.lineTo(px, py); else y.moveTo(px, py); }
    y.stroke();
    y.fillStyle = "#fbf7ee";
    var sug = [[-0.42, -0.21], [-0.1, -0.37], [0.21, -0.32], [-0.58, 0.05], [-0.32, 0.26], [0, 0.1], [0.16, 0.32], [-0.16, -0.05]];
    for (i = 0; i < sug.length; i++) { y.beginPath(); y.arc(sug[i][0] * r, sug[i][1] * r, r * 0.053, 0, TAU); y.fill(); }
    y.restore();
    // The bite: scallops cut away, with the lighter inside along their edge.
    var bites = [[0.76, -0.15, 0.36], [0.61, 0.25, 0.3], [0.97, 0.19, 0.27], [0.44, -0.42, 0.23]];
    y.fillStyle = "#f3d3a0";
    for (i = 0; i < bites.length; i++) { y.beginPath(); y.arc(bites[i][0] * r, bites[i][1] * r, (bites[i][2] + 0.06) * r, 0, TAU); y.fill(); }
    y.globalCompositeOperation = "destination-out";
    for (i = 0; i < bites.length; i++) { y.beginPath(); y.arc(bites[i][0] * r, bites[i][1] * r, bites[i][2] * r, 0, TAU); y.fill(); }
    y.globalCompositeOperation = "destination-in"; body(); y.fill();
    if (!lamp) { y.globalCompositeOperation = "source-atop"; y.fillStyle = "rgba(10,14,30,0.7)"; y.fillRect(-pad, -pad, pad * 2, pad * 2); }
    ctx.drawImage(o, g.x - pad, g.y - pad);
    ctx.fillStyle = lamp ? "#c98a4b" : "#3c2c1c";  // crumbs
    var cr = [[1.15, 0.5], [1.3, 0.55], [1.03, 0.6], [1.45, 0.45]];
    for (i = 0; i < cr.length; i++) { ctx.beginPath(); ctx.arc(g.x + g.side * cr[i][0] * r, g.y + cr[i][1] * r, r * 0.04, 0, TAU); ctx.fill(); }
  }

  /** Where the bun lies (pixels): centre, size, the bitten side and the spot the fish nibble at. */
  function bunGeom(L, W, H) {
    if (!L.bun) return null;
    var x = L.bun.x * W, r = H * 0.09 * L.bun.s, y = sandY(L, x, W, H) - r * 0.45, side = L.bun.x > 0.6 ? -1 : 1;
    return { x: x, y: y, r: r, side: side, bx: x + side * r * 0.62, by: y - r * 0.02 };
  }

  /** Kelp-like plant: a thin wavy stalk in segments, broad wavy leaves alternately to each side, a little bulb at
      the base of each leaf. Up to 70 % of the tank's height. */
  function paintKelp(ctx, p, W, H, L, t, grow, lamp) {
    var x0 = p.x * W, y0 = sandY(L, x0, W, H) + H * 0.01, h = p.h * H * grow, n = Math.max(4, Math.round(h / (H * 0.045))), pts = [], i;
    for (i = 0; i <= n; i++) {
      var k = i / n, sw = Math.sin(t * 0.0006 + p.ph + k * 2.4) * H * 0.03 * k + Math.sin(t * 0.0011 + k * 4) * H * 0.006 * k;
      pts.push([x0 + Math.sin(k * 3 + p.ph) * H * 0.02 * k + sw, y0 - k * h]);
    }
    ctx.strokeStyle = lamp ? hsl(p.hue, 55, 26) : hsl(p.hue, 25, 10); ctx.lineWidth = Math.max(1.5, H * 0.007); ctx.lineCap = "round";
    ctx.beginPath(); for (i = 0; i <= n; i++) { if (i) ctx.lineTo(pts[i][0], pts[i][1]); else ctx.moveTo(pts[i][0], pts[i][1]); } ctx.stroke();
    for (i = 1; i < n; i++) {
      var px = pts[i][0], py = pts[i][1], s = i % 2 ? 1 : -1, kk = i / n, len = H * (0.055 + 0.012 * Math.sin(i * 1.7)) * (0.6 + 0.4 * grow);
      var fl = Math.sin(t * 0.0012 + i + p.ph) * len * 0.15;
      ctx.fillStyle = lamp ? hsl(p.hue + (i % 3) * 6, 60, 32 + kk * 14) : hsl(p.hue, 25, 11 + kk * 4);
      ctx.beginPath(); ctx.moveTo(px, py);
      ctx.bezierCurveTo(px + s * len * 0.4, py - len * 0.3, px + s * len * 0.9, py - len * 0.1 + fl, px + s * len, py - len * 0.4 + fl);
      ctx.bezierCurveTo(px + s * len * 0.8, py + len * 0.1 + fl, px + s * len * 0.4, py + len * 0.2, px, py + len * 0.1); ctx.fill();
      if (lamp) {
        ctx.strokeStyle = hsl(p.hue, 50, 22, 0.6); ctx.lineWidth = Math.max(1, H * 0.002);
        ctx.beginPath(); ctx.moveTo(px, py + 1); ctx.quadraticCurveTo(px + s * len * 0.5, py - len * 0.1, px + s * len * 0.95, py - len * 0.35 + fl); ctx.stroke();
      }
      ctx.fillStyle = lamp ? hsl(p.hue + 20, 70, 45 + kk * 10) : hsl(p.hue, 25, 14);
      ctx.beginPath(); ctx.arc(px + s * H * 0.007, py - H * 0.003, H * 0.006, 0, TAU); ctx.fill();
    }
  }

  /* ---------------------------------------------------------- the diver and the shark */
  /** The diver facing right (centre at the origin, S his size): wetsuit with a red stripe, yellow tank, mask, kicking fins. */
  function paintDiver(ctx, S, kick) {
    var i, rr = function (x, y, w, h, r) { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.quadraticCurveTo(x + w, y, x + w, y + r); ctx.lineTo(x + w, y + h - r); ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h); ctx.lineTo(x + r, y + h); ctx.quadraticCurveTo(x, y + h, x, y + h - r); ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.closePath(); };
    for (i = 0; i < 2; i++) {  // legs and fins, kicking in turn
      ctx.save(); ctx.translate(-S * 0.2, i ? S * 0.02 : -S * 0.02); ctx.rotate(Math.sin(kick + i * Math.PI) * 0.25);
      ctx.fillStyle = i ? "#1b1b22" : "#26262e"; rr(-S * 0.32, -S * 0.035, S * 0.33, S * 0.07, S * 0.03); ctx.fill();
      ctx.fillStyle = i ? "#d9a400" : "#ffc400";
      ctx.beginPath(); ctx.moveTo(-S * 0.3, -S * 0.03); ctx.lineTo(-S * 0.52, -S * 0.07); ctx.lineTo(-S * 0.55, S * 0.06); ctx.lineTo(-S * 0.3, S * 0.035); ctx.closePath(); ctx.fill();
      ctx.restore();
    }
    ctx.fillStyle = lgrad(ctx, 0, -S * 0.16, 0, -S * 0.06, "#ffd84a", "#c99400"); rr(-S * 0.22, -S * 0.16, S * 0.34, S * 0.08, S * 0.04); ctx.fill();
    ctx.fillStyle = "#555"; ctx.fillRect(S * 0.11, -S * 0.14, S * 0.03, S * 0.04);
    ctx.fillStyle = lgrad(ctx, 0, -S * 0.08, 0, S * 0.07, "#2b2f3a", "#111318"); rr(-S * 0.24, -S * 0.075, S * 0.42, S * 0.14, S * 0.07); ctx.fill();
    ctx.fillStyle = "#e8442a"; ctx.fillRect(-S * 0.2, -S * 0.01, S * 0.36, S * 0.02);
    ctx.strokeStyle = "#1d2029"; ctx.lineWidth = S * 0.045; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(S * 0.1, 0); ctx.lineTo(S * 0.22, S * 0.05 + Math.sin(kick * 0.5) * S * 0.01); ctx.lineTo(S * 0.3, S * 0.03); ctx.stroke();
    ctx.fillStyle = "#1a1d25"; ctx.beginPath(); ctx.arc(S * 0.25, -S * 0.03, S * 0.07, 0, TAU); ctx.fill();
    ctx.fillStyle = "#ffb300"; rr(S * 0.27, -S * 0.075, S * 0.07, S * 0.055, S * 0.015); ctx.fill();
    ctx.fillStyle = "#9fe3ff"; rr(S * 0.281, -S * 0.066, S * 0.05, S * 0.037, S * 0.01); ctx.fill();
    ctx.fillStyle = "#f2c7a5"; ctx.beginPath(); ctx.arc(S * 0.3, -S * 0.048, S * 0.008, 0, TAU); ctx.fill();
    ctx.fillStyle = "#333"; ctx.beginPath(); ctx.arc(S * 0.31, 0, S * 0.018, 0, TAU); ctx.fill();
    ctx.strokeStyle = "#333"; ctx.lineWidth = S * 0.012;
    ctx.beginPath(); ctx.moveTo(S * 0.3, S * 0.01); ctx.quadraticCurveTo(S * 0.2, S * 0.05, S * 0.12, -S * 0.1); ctx.stroke();
  }

  /** The shark facing right (centre at the origin, S its length), the jaws open (0 … 1) with lots of teeth. */
  function paintShark(ctx, S, jaw, wag, hat) {
    var top = "#6d7f8f", bot = "#e9eef2", i;
    // The open mouth is see-through: everything of the shark is drawn around it (a hole in the clip –
    // the triangle runs the other way round from the big rectangle, so the default rule leaves it out).
    var cx = S * 0.29, cy = S * 0.045, a = 0.15 + jaw * 0.7, ux = S * 0.485, uy = S * 0.022, ll = S * 0.17;
    var lx = cx + Math.cos(a) * ll, ly = cy + Math.sin(a) * ll, tri = [[cx, cy], [ux, uy], [lx + S * 0.01, ly]];
    if ((tri[1][0] - tri[0][0]) * (tri[2][1] - tri[0][1]) - (tri[1][1] - tri[0][1]) * (tri[2][0] - tri[0][0]) > 0) tri.reverse();
    ctx.save();
    ctx.beginPath(); ctx.moveTo(-S, -S); ctx.lineTo(S, -S); ctx.lineTo(S, S); ctx.lineTo(-S, S); ctx.closePath();
    ctx.moveTo(tri[0][0], tri[0][1]); ctx.lineTo(tri[1][0], tri[1][1]); ctx.lineTo(tri[2][0], tri[2][1]); ctx.closePath();
    ctx.clip();
    ctx.fillStyle = top;  // the tail, wagging
    ctx.beginPath(); ctx.moveTo(-S * 0.42, 0); ctx.lineTo(-S * 0.62, -S * 0.2 + wag * S * 0.04); ctx.lineTo(-S * 0.55, wag * S * 0.02); ctx.lineTo(-S * 0.6, S * 0.12 + wag * S * 0.03); ctx.closePath(); ctx.fill();
    ctx.fillStyle = lgrad(ctx, 0, -S * 0.12, 0, S * 0.1, top, "#55636f");
    ctx.beginPath(); ctx.moveTo(S * 0.5, S * 0.01); ctx.bezierCurveTo(S * 0.42, -S * 0.1, S * 0.15, -S * 0.13, -S * 0.1, -S * 0.08); ctx.bezierCurveTo(-S * 0.3, -S * 0.05, -S * 0.4, -S * 0.02, -S * 0.45, 0);
    ctx.bezierCurveTo(-S * 0.35, S * 0.04, -S * 0.1, S * 0.08, S * 0.15, S * 0.08); ctx.bezierCurveTo(S * 0.35, S * 0.08, S * 0.46, S * 0.05, S * 0.5, S * 0.01); ctx.fill();
    ctx.fillStyle = bot;
    ctx.beginPath(); ctx.moveTo(S * 0.46, S * 0.03); ctx.bezierCurveTo(S * 0.3, S * 0.06, 0, S * 0.08, -S * 0.3, S * 0.03); ctx.bezierCurveTo(-S * 0.05, S * 0.085, S * 0.3, S * 0.085, S * 0.46, S * 0.03); ctx.fill();
    ctx.fillStyle = top; ctx.beginPath(); ctx.moveTo(S * 0.08, -S * 0.11); ctx.lineTo(-S * 0.04, -S * 0.27); ctx.lineTo(-S * 0.1, -S * 0.085); ctx.closePath(); ctx.fill();
    ctx.fillStyle = "#5b6a77"; ctx.beginPath(); ctx.moveTo(S * 0.2, S * 0.06); ctx.lineTo(S * 0.05, S * 0.2); ctx.lineTo(S * 0.08, S * 0.07); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = "rgba(30,40,50,0.6)"; ctx.lineWidth = Math.max(1, S * 0.005);
    for (i = 0; i < 4; i++) { ctx.beginPath(); ctx.moveTo(S * (0.24 - i * 0.025), -S * 0.03); ctx.quadraticCurveTo(S * (0.23 - i * 0.025), S * 0.01, S * (0.24 - i * 0.025), S * 0.045); ctx.stroke(); }
    ctx.fillStyle = "#111"; ctx.beginPath(); ctx.arc(S * 0.4, -S * 0.035, S * 0.012, 0, TAU); ctx.fill();
    ctx.restore();
    if (hat) paintSantaHat(ctx, S, wag);
    // The jaws: the lower one swings down from the corner of the mouth; rows of white teeth (see-through between them).
    ctx.fillStyle = "#fff";
    var tooth = function (x0, y0, x1, y1, n, nx, ny) {  // a row of teeth from (x0, y0) to (x1, y1), pointing (nx, ny)
      for (var j = 0; j < n; j++) {
        var k0 = j / n, k1 = (j + 1) / n, ax = x0 + (x1 - x0) * k0, ay = y0 + (y1 - y0) * k0, bx = x0 + (x1 - x0) * k1, by = y0 + (y1 - y0) * k1;
        ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.lineTo((ax + bx) / 2 + nx * S * 0.022, (ay + by) / 2 + ny * S * 0.022); ctx.closePath(); ctx.fill();
      }
    };
    tooth(cx + S * 0.01, cy - S * 0.002, ux - S * 0.005, uy, 9, Math.sin(a * 0.5), Math.cos(a * 0.5));
    // The chin joins the lower jaw softly (no hinge showing).
    var jbx = cx + Math.cos(a) * S * 0.06 - Math.sin(a) * S * 0.02, jby = cy + Math.sin(a) * S * 0.06 + Math.cos(a) * S * 0.02;
    ctx.fillStyle = "#5f707e";
    ctx.beginPath(); ctx.moveTo(cx - S * 0.05, cy + S * 0.01); ctx.lineTo(cx + S * 0.02, cy);
    ctx.lineTo(cx + Math.cos(a) * S * 0.07, cy + Math.sin(a) * S * 0.07); ctx.lineTo(jbx, jby);
    ctx.quadraticCurveTo(cx - S * 0.01, cy + S * 0.035, cx - S * 0.05, cy + S * 0.02); ctx.closePath(); ctx.fill();
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(a);
    ctx.fillStyle = "#5f707e";  // the lower jaw: thin, the shark's own colour
    ctx.beginPath(); ctx.moveTo(S * 0.045, 0); ctx.lineTo(ll + S * 0.012, 0); ctx.quadraticCurveTo(ll + S * 0.01, S * 0.018, ll * 0.7, S * 0.024);
    ctx.quadraticCurveTo(ll * 0.35, S * 0.028, S * 0.06, S * 0.02); ctx.quadraticCurveTo(S * 0.03, S * 0.014, S * 0.045, 0); ctx.closePath(); ctx.fill();  // rounded at the back
    ctx.fillStyle = "#fff"; tooth(S * 0.05, 0, ll, 0, 7, 0, -1);
    ctx.restore();
  }

  /** A Santa hat on the shark's head (behind the eye), pulled down a little at the front, its tip and bobble flopping
      back in the water. */
  function paintSantaHat(ctx, S, wag) {
    var flap = wag * S * 0.012;
    ctx.save();
    // the red cap: up the front from the brim, a round crown, the tip flopping back and down, back to the brim
    ctx.fillStyle = lgrad(ctx, S * 0.12, -S * 0.25, S * 0.4, -S * 0.08, "#b3131c", "#e0262b");
    ctx.beginPath(); ctx.moveTo(S * 0.38, -S * 0.075);
    ctx.bezierCurveTo(S * 0.37, -S * 0.15, S * 0.34, -S * 0.205, S * 0.28, -S * 0.215);   // up the front to the crown
    ctx.bezierCurveTo(S * 0.22, -S * 0.225, S * 0.16, -S * 0.21, S * 0.11, -S * 0.165 + flap);  // over and back to the tip
    ctx.bezierCurveTo(S * 0.15, -S * 0.175, S * 0.19, -S * 0.17, S * 0.215, -S * 0.15);   // under the tip, back to the cap
    ctx.bezierCurveTo(S * 0.205, -S * 0.13, S * 0.205, -S * 0.115, S * 0.21, -S * 0.098);  // down the back to the brim
    ctx.closePath(); ctx.fill();
    ctx.strokeStyle = "rgba(90,0,0,0.35)"; ctx.lineWidth = Math.max(1, S * 0.004); ctx.stroke();
    // a fold where the tip bends over
    ctx.strokeStyle = "rgba(90,0,0,0.3)"; ctx.beginPath(); ctx.moveTo(S * 0.3, -S * 0.2); ctx.quadraticCurveTo(S * 0.25, -S * 0.19, S * 0.215, -S * 0.15); ctx.stroke();
    // the white fur brim, lying on the head (sloping down to the front)
    ctx.fillStyle = "#f4f1ea";
    ctx.beginPath(); ctx.moveTo(S * 0.198, -S * 0.118);
    ctx.quadraticCurveTo(S * 0.3, -S * 0.12, S * 0.395, -S * 0.086);
    ctx.quadraticCurveTo(S * 0.408, -S * 0.066, S * 0.392, -S * 0.054);
    ctx.quadraticCurveTo(S * 0.3, -S * 0.086, S * 0.2, -S * 0.088);
    ctx.quadraticCurveTo(S * 0.186, -S * 0.103, S * 0.198, -S * 0.118); ctx.fill();
    ctx.fillStyle = "rgba(0,0,0,0.08)";
    for (var i = 0; i < 6; i++) { var fx = 0.225 + i * 0.03; ctx.beginPath(); ctx.arc(S * fx, -S * (0.104 - (fx - 0.2) * 0.22 + (i % 2) * 0.005), S * 0.006, 0, TAU); ctx.fill(); }
    // the bobble
    var bx = S * 0.1, by = -S * 0.158 + flap;
    var g = ctx.createRadialGradient(bx - S * 0.008, by - S * 0.008, 0, bx, by, S * 0.028);
    g.addColorStop(0, "#ffffff"); g.addColorStop(1, "#dcd8cf");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(bx, by, S * 0.026, 0, TAU); ctx.fill();
    ctx.restore();
  }

  /* ---------------------------------------------------------- the still parts */
  function layout(b) {
    var r = rng(b.seed || 1), items = [], i;
    var pumpX = b.pump === "right" ? 0.955 : 0.045;
    // Places along the bottom for the larger things, away from the pump.
    var slots = [0.17, 0.36, 0.55, 0.74, 0.87], pick = function () { var j = Math.floor(r() * slots.length); return slots.splice(j, 1)[0]; };
    if (b.castle) items.push({ type: "castle", x: pick() + (r() - 0.5) * 0.04, s: 0.9 + r() * 0.25, hue: 40, seed: Math.floor(r() * 1e9), xmas: !!b.xmas });
    if (b.cap) items.push({ type: "cap", x: pick() + (r() - 0.5) * 0.04, s: 0.9 + r() * 0.2, hue: [215, 0, 140, 30, 270][Math.floor(r() * 5)] });
    if (b.shoe) items.push({ type: "shoe", x: pick() + (r() - 0.5) * 0.04, s: 0.9 + r() * 0.2, hue: [4, 215, 150, 45, 300][Math.floor(r() * 5)] });
    var br = rng((b.seed || 1) + 11), bun = b.bun !== false && slots.length ? { x: slots[Math.floor(br() * slots.length)] + (br() - 0.5) * 0.04, s: 0.9 + br() * 0.2 } : null;
    var corals = [], stones = [], plants = [];
    if (b.corals) for (i = 0; i < 3; i++) corals.push({ x: 0.08 + r() * 0.84, s: 0.6 + r() * 0.6, kind: i % 3, hue: [330, 15, 280, 45, 0][Math.floor(r() * 5)], seed: Math.floor(r() * 1e9) });
    if (b.stones) for (i = 0; i < 5; i++) stones.push({ x: 0.05 + r() * 0.9, s: 0.4 + r() * 0.8, seed: Math.floor(r() * 1e9), tone: r() });
    var np = b.plants === "few" ? 6 : b.plants === "many" ? 16 : 10;
    for (i = 0; i < np; i++) {
      plants.push({ x: (i + 0.2 + r() * 0.6) / np, kind: Math.floor(r() * 4), h: 0.3 + r() * 0.35, n: 4 + Math.floor(r() * 5),
        hue: 95 + r() * 40, ph: r() * TAU, front: r() < 0.25, seed: Math.floor(r() * 1e9) });
    }
    // "New place" for one thing (the panel's button per thing: b.moves[type] counts the presses): a random spot
    // along the bottom, as far as it gets from the others (the rest of the layout stays).
    var mv = b.moves || {}, all = items.slice(), lo = b.pump === "right" ? 0.1 : 0.16, hi = b.pump === "right" ? 0.84 : 0.9;
    if (bun) all.push({ type: "bun", ref: bun });
    for (i = 0; i < all.length; i++) {
      var it = all[i], n = mv[it.type] || 0;
      if (!n) continue;
      var mr = rng((b.seed || 1) * 7 + hash(it.type) + n * 7919), bx = null, bd = -1;
      for (var tr = 0; tr < 40 && bd < 0.16; tr++) {
        var cx = lo + mr() * (hi - lo), md = 9;
        for (var o2 = 0; o2 < all.length; o2++) if (o2 !== i) md = Math.min(md, Math.abs((all[o2].ref || all[o2]).x - cx));
        if (md > bd) { bd = md; bx = cx; }
      }
      (it.ref || it).x = bx;
    }
    // Some of them tall (up to 70 % of the tank), and kelp – with their own random numbers, so nothing else moves.
    for (i = 0; i < plants.length; i++) if (plants[i].seed % 3 === 0) plants[i].h = 0.55 + (plants[i].seed % 1000) / 1000 * 0.15;
    var kr = rng((b.seed || 1) + 13), nk = b.plants === "few" ? 1 : b.plants === "many" ? 3 : 2;
    for (i = 0; i < nk; i++) plants.push({ x: (i + 0.15 + kr() * 0.7) / nk, kind: 4, h: 0.55 + kr() * 0.15, hue: 95 + kr() * 30, ph: kr() * TAU, front: false, seed: Math.floor(kr() * 1e9) });
    return { items: items, bun: bun, corals: corals, stones: stones, plants: plants, pumpX: pumpX, s1: r() * TAU, s2: r() * TAU };
  }

  function sandY(L, x, W, H) { return H * (0.87 + 0.012 * Math.sin(x / W * TAU * 1.3 + L.s1) + 0.008 * Math.sin(x / W * TAU * 3.1 + L.s2)); }

  function paintStill(cv, b, L, lamp, txt) {
    var ctx = cv.getContext("2d"), W = cv.width, H = cv.height, i, r, x;
    var hue = b.water == null ? 195 : b.water;
    var g = ctx.createLinearGradient(0, 0, 0, H);
    if (lamp) { g.addColorStop(0, hsl(hue, 55, 52)); g.addColorStop(0.55, hsl(hue, 62, 30)); g.addColorStop(1, hsl(hue, 70, 14)); }
    else { g.addColorStop(0, hsl(hue + 20, 45, 16)); g.addColorStop(1, hsl(hue + 20, 55, 6)); }
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    if (lamp) {  // light from above
      r = rng((b.seed || 1) + 7);
      for (i = 0; i < 6; i++) {
        x = r() * W; var w = W * (0.03 + r() * 0.06), sl = W * 0.08;
        var lg = ctx.createLinearGradient(0, 0, 0, H * 0.85);
        lg.addColorStop(0, "rgba(255,255,240,0.16)"); lg.addColorStop(1, "rgba(255,255,240,0)");
        ctx.fillStyle = lg;
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x + w, 0); ctx.lineTo(x + w + sl, H * 0.85); ctx.lineTo(x + sl - w * 0.5, H * 0.85); ctx.fill();
      }
    }
    // Far-away hills of sand and dark water at the back.
    ctx.fillStyle = lamp ? hsl(hue, 40, 22, 0.5) : hsl(hue, 30, 8, 0.6);
    ctx.beginPath(); ctx.moveTo(0, H);
    for (i = 0; i <= 24; i++) { x = W * i / 24; ctx.lineTo(x, H * (0.78 + 0.03 * Math.sin(x / W * 9 + L.s2))); }
    ctx.lineTo(W, H); ctx.fill();
    // Corals and stones at the back.
    for (i = 0; i < L.corals.length; i++) paintCoral(ctx, L.corals[i], W, H, L, lamp);
    // The sand.
    var sg = ctx.createLinearGradient(0, H * 0.84, 0, H);
    if (lamp) { sg.addColorStop(0, "#d8c28e"); sg.addColorStop(1, "#8c7550"); } else { sg.addColorStop(0, "#3a3528"); sg.addColorStop(1, "#1c1912"); }
    ctx.fillStyle = sg;
    ctx.beginPath(); ctx.moveTo(0, H);
    for (i = 0; i <= 60; i++) { x = W * i / 60; ctx.lineTo(x, sandY(L, x, W, H)); }  // (to the very edge on both sides)
    ctx.lineTo(W, H); ctx.fill();
    r = rng((b.seed || 1) + 3);
    for (i = 0; i < 260; i++) {  // grains
      x = r() * W; var y = sandY(L, x, W, H) + r() * H * 0.13;
      ctx.fillStyle = r() < 0.5 ? "rgba(0,0,0," + (lamp ? 0.12 : 0.2) + ")" : "rgba(255,255,255," + (lamp ? 0.18 : 0.05) + ")";
      ctx.fillRect(x, y, Math.max(1, H * 0.003), Math.max(1, H * 0.003));
    }
    for (i = 0; i < L.stones.length; i++) paintStone(ctx, L.stones[i], W, H, L, lamp);
    // The pump: an internal filter on the side glass – a long box with suction cups, slots at the bottom, the motor
    // head at the top with a nozzle that blows water and air bubbles out sideways, and the air tube to the surface.
    if (b.pump !== "off") paintFilter(ctx, W, H, b.pump === "right" ? -1 : 1, lamp, txt);
  }

  /** The filter's parts (from the top): a round outlet like a little hat on the black lid, the big green filter,
      the black intake part with slots (and a red text in its top left corner). The nozzle blows the bubbles sideways. */
  function filterGeom(W, H, side) {
    var w = H * 0.16, x = side > 0 ? W * 0.012 : W * 0.988 - w, hat = w * 0.2, lid = w * 0.28, filt = w * 0.79, intake = w * 0.96;
    var top = H * 0.03 + hat;  // the lid's top
    return { x: x, w: w, top: top, hat: hat, lid: lid, filt: filt, intake: intake, h: lid + filt + intake, side: side,
      nx: side > 0 ? x + w * 0.92 : x + w * 0.08, ny: top - hat * 0.55,
      tx: x + w * 0.1, ty: top + lid + filt + w * 0.06, th: w * 0.2 };  // where the text goes
  }

  function paintFilter(ctx, W, H, side, lamp, txt) {
    var g = filterGeom(W, H, side), x = g.x, w = g.w, top = g.top, i;
    var k0 = lamp ? "#3a3f44" : "#15181a", k1 = lamp ? "#141618" : "#070809", slot = lamp ? "#08090a" : "#030303";
    var gr0 = lamp ? "#5cb85c" : "#1d3f20", gr1 = lamp ? "#2b7a34" : "#10260f";
    function rr(x0, y0, ww, hh, rad) {
      ctx.beginPath(); ctx.moveTo(x0 + rad, y0); ctx.lineTo(x0 + ww - rad, y0); ctx.quadraticCurveTo(x0 + ww, y0, x0 + ww, y0 + rad);
      ctx.lineTo(x0 + ww, y0 + hh - rad); ctx.quadraticCurveTo(x0 + ww, y0 + hh, x0 + ww - rad, y0 + hh); ctx.lineTo(x0 + rad, y0 + hh);
      ctx.quadraticCurveTo(x0, y0 + hh, x0, y0 + hh - rad); ctx.lineTo(x0, y0 + rad); ctx.quadraticCurveTo(x0, y0, x0 + rad, y0); ctx.closePath();
    }
    // The black cable from the middle of the back, up to the surface (a little bent).
    ctx.strokeStyle = lamp ? "#111" : "#050505"; ctx.lineWidth = Math.max(2, w * 0.07); ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(x + w * 0.5, top + g.lid); ctx.bezierCurveTo(x + w * 0.5, top - H * 0.02, x + w * 0.5 + side * w * 0.25, H * 0.01, x + w * 0.5 + side * w * 0.3, -2); ctx.stroke();
    // The intake part, almost as tall as the filter, with slots all the way up except where the text is.
    var iy = top + g.lid + g.filt;
    rr(x, iy, w, g.intake, w * 0.04); ctx.fillStyle = lgrad(ctx, x, 0, x + w, 0, k0, k1); ctx.fill();
    var n = 7, sw = w * 0.07, gap = (w * 0.84 - n * sw) / (n - 1), txtRight = txt ? textLayout(ctx, g, txt).right : null;
    ctx.fillStyle = slot;
    for (i = 0; i < n; i++) {
      var sx = x + w * 0.08 + i * (sw + gap), under = txtRight !== null && sx < txtRight;  // under the text: start below it
      var sy = under ? g.ty + g.th * 1.15 : iy + w * 0.06;
      ctx.fillRect(sx, sy, sw, iy + g.intake - w * 0.07 - sy);
    }
    // The big green filter.
    rr(x + w * 0.025, top + g.lid, w * 0.95, g.filt, w * 0.02); ctx.fillStyle = lgrad(ctx, x, 0, x + w, 0, gr0, gr1); ctx.fill();
    ctx.strokeStyle = lamp ? "rgba(0,40,0,0.35)" : "rgba(0,0,0,0.3)"; ctx.lineWidth = Math.max(1, w * 0.015);
    for (i = 1; i < 5; i++) { var ly = top + g.lid + g.filt * i / 5; ctx.beginPath(); ctx.moveTo(x + w * 0.05, ly); ctx.lineTo(x + w * 0.95, ly); ctx.stroke(); }
    ctx.fillStyle = lamp ? "rgba(255,255,255,0.18)" : "rgba(255,255,255,0.05)"; ctx.fillRect(x + w * 0.1, top + g.lid + w * 0.05, w * 0.06, g.filt - w * 0.1);
    // The black lid, nearly square corners.
    rr(x - w * 0.03, top, w * 1.06, g.lid, w * 0.04); ctx.fillStyle = lgrad(ctx, x, 0, x + w, 0, k0, k1); ctx.fill();
    ctx.fillStyle = lamp ? "rgba(255,255,255,0.1)" : "rgba(255,255,255,0.03)"; ctx.fillRect(x + w * 0.03, top + g.lid * 0.12, w * 0.94, g.lid * 0.08);
    // The round outlet on top, like a little hat, and its nozzle out to the side.
    var hw = w * 0.45, hx = x + w * 0.5 - hw / 2;
    ctx.fillStyle = k1; ctx.fillRect(hx, top - g.hat, hw, g.hat + 1);
    ctx.fillStyle = k0; ctx.beginPath(); ctx.ellipse ? ctx.ellipse(hx + hw / 2, top - g.hat, hw / 2, g.hat * 0.22, 0, 0, TAU) : ctx.fillRect(hx, top - g.hat - 2, hw, 4); ctx.fill();
    var n0 = side > 0 ? hx + hw : hx, nh = g.hat * 0.5;
    ctx.fillStyle = k1; ctx.fillRect(Math.min(n0, g.nx), g.ny - nh / 2, Math.abs(g.nx - n0), nh);
    ctx.fillStyle = slot; ctx.beginPath(); ctx.ellipse ? ctx.ellipse(g.nx, g.ny, nh * 0.25, nh * 0.55, 0, 0, TAU) : ctx.arc(g.nx, g.ny, nh / 2, 0, TAU); ctx.fill();
  }

  /** The red text on the intake part: the date (11DEC), the time or one's own (redrawn every frame – the time moves). */
  function filterText(b, now, lang) {
    var mode = b.pump_text || "date";
    if (mode === "none") return "";
    if (mode === "custom") return String(b.pump_label || "").toUpperCase().slice(0, 6);
    var d = new Date(now);
    if (mode === "clock") return (d.getHours() < 10 ? "0" : "") + d.getHours() + ":" + (d.getMinutes() < 10 ? "0" : "") + d.getMinutes();
    var mon = (lang === "sv" ? "JAN FEB MAR APR MAJ JUN JUL AUG SEP OKT NOV DEC" : "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC").split(" ");
    return d.getDate() + mon[d.getMonth()];
  }

  /** How the red text sits: its font (bold if it fits), squeeze, width, and which slots it covers. The text is
      centred between the filter's left edge and the first slot to the right of it. */
  function textLayout(ctx, g, txt) {
    // The text always ends before the last two slots (they go all the way up – the same on every screen, whatever
    // fonts the browser has): a wider text is squeezed.
    var n = 7, sw = g.w * 0.07, gap = (g.w * 0.84 - n * sw) / (n - 1), right = g.x + g.w * 0.08 + (n - 2) * (sw + gap);
    var max = right - g.x - g.w * 0.06, bold = "900 " + Math.round(g.th) + "px \"Arial Black\", \"Arial\", Helvetica, sans-serif";
    ctx.save();
    if ("letterSpacing" in ctx) ctx.letterSpacing = -Math.round(g.th * 0.06) + "px";
    ctx.font = bold;
    var tw = ctx.measureText(txt).width, isBold = tw <= max;
    if (!isBold) { ctx.font = "400 " + Math.round(g.th) + "px Arial, Helvetica, sans-serif"; tw = ctx.measureText(txt).width; }
    var font = ctx.font;
    ctx.restore();
    var slant = g.th * 0.2, sq = tw + slant > max ? Math.max(0.1, (max - slant) / tw) : 1, width = tw * sq + slant;
    return { font: font, bold: isBold, sq: sq, width: width, right: right, left: g.x + (right - g.x - width) / 2 };
  }

  function paintFilterText(ctx, W, H, b, now, lamp, lang) {
    var txt = filterText(b, now, lang);
    if (!txt) return;
    var g = filterGeom(W, H, b.pump === "right" ? -1 : 1), t = textLayout(ctx, g, txt);
    ctx.save();
    ctx.translate(t.left + g.th * 0.1, g.ty);
    ctx.transform(1, 0, -0.18, 1, 0, 0);
    if (t.sq < 1) ctx.scale(t.sq, 1);  // a long text is squeezed, never larger than the place
    ctx.textBaseline = "top";
    if ("letterSpacing" in ctx) ctx.letterSpacing = -Math.round(g.th * 0.06) + "px";
    ctx.font = t.font;
    ctx.fillStyle = ctx.strokeStyle = lamp ? "#e0262b" : "#6e1416";
    ctx.fillText(txt, 0, 0);
    if (t.bold) { ctx.lineWidth = g.th * 0.07; ctx.lineJoin = "round"; ctx.strokeText(txt, 0, 0); }  // a little bolder still
    ctx.restore();
  }

  function paintStone(ctx, st, W, H, L, lamp) {
    var r = rng(st.seed), x = st.x * W, y = sandY(L, x, W, H) + H * 0.01, R = H * 0.04 * st.s, n = 9, i, pts = [];
    for (i = 0; i < n; i++) { var a = Math.PI + i / (n - 1) * Math.PI; pts.push([x + Math.cos(a) * R * (1.2 + r() * 0.4), y + Math.sin(a) * R * (0.6 + r() * 0.35)]); }
    var t = 90 + st.tone * 60, g = ctx.createLinearGradient(0, y - R, 0, y);
    g.addColorStop(0, lamp ? "rgb(" + (t + 30) + "," + (t + 25) + "," + (t + 15) + ")" : "rgb(" + (t / 3) + "," + (t / 3) + "," + (t / 3.4) + ")");
    g.addColorStop(1, lamp ? "rgb(" + (t - 40) + "," + (t - 42) + "," + (t - 48) + ")" : "rgb(" + (t / 6) + "," + (t / 6) + "," + (t / 6) + ")");
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
    for (i = 1; i < n; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    ctx.closePath(); ctx.fill();
  }

  function paintCoral(ctx, c, W, H, L, lamp) {
    var r = rng(c.seed), x = c.x * W, y = sandY(L, x, W, H) + H * 0.005, S = H * 0.16 * c.s, col = lamp ? hsl(c.hue, 70, 62) : hsl(c.hue, 30, 24), i;
    ctx.fillStyle = col; ctx.strokeStyle = col;
    if (c.kind === 0) {  // branching
      ctx.lineCap = "round";
      var branch = function (bx, by, len, ang, w, depth) {
        var ex = bx + Math.cos(ang) * len, ey = by + Math.sin(ang) * len;
        ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(bx, by); ctx.lineTo(ex, ey); ctx.stroke();
        if (depth > 0) {
          branch(ex, ey, len * (0.62 + r() * 0.2), ang - 0.35 - r() * 0.3, w * 0.7, depth - 1);
          branch(ex, ey, len * (0.62 + r() * 0.2), ang + 0.35 + r() * 0.3, w * 0.7, depth - 1);
        }
      };
      branch(x, y, S * 0.38, -Math.PI / 2 + (r() - 0.5) * 0.3, S * 0.09, 3);
    } else if (c.kind === 1) {  // brain coral
      ctx.beginPath(); ctx.arc(x, y, S * 0.32, Math.PI, 0); ctx.fill();
      ctx.strokeStyle = lamp ? hsl(c.hue, 60, 42) : hsl(c.hue, 30, 14); ctx.lineWidth = Math.max(1, S * 0.02);
      for (i = 1; i < 5; i++) { ctx.beginPath(); ctx.arc(x + (r() - 0.5) * S * 0.1, y, S * 0.32 * i / 5, Math.PI * 1.05, -Math.PI * 0.05); ctx.stroke(); }
    } else {  // sea fan
      ctx.lineWidth = Math.max(1, S * 0.025); ctx.globalAlpha = 0.85;
      for (i = 0; i < 9; i++) {
        var a = -Math.PI / 2 + (i - 4) * 0.17;
        ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo(x + Math.cos(a) * S * 0.3, y + Math.sin(a) * S * 0.45, x + Math.cos(a) * S * 0.55, y + Math.sin(a) * S * 0.8); ctx.stroke();
      }
      ctx.globalAlpha = 1;
    }
  }

  /* The cap, the shoe and the sand castle. Each is drawn once into its own small picture with a see-through hole
     (the way in); the dark inside is part of the still background, so a fish that swims in is seen through the hole. */
  var DARK = "rgba(15,12,10,0.94)";
  function lgrad(ctx, x0, y0, x1, y1, a, b) { var g = ctx.createLinearGradient(x0, y0, x1, y1); g.addColorStop(0, a); g.addColorStop(1, b); return g; }
  /** The sand heaped round an object's foot: the same soft gradient as the crayfish's mound (light on top, darker
      down into the sand), with a few grains. h: how high (a part of w). */
  function mound(ctx, w, h, S) {
    var top = w * h, bot = S * 0.03;
    ctx.beginPath(); ctx.moveTo(-w, bot); ctx.bezierCurveTo(-w * 0.7, -top * 1.2, w * 0.7, -top * 1.25, w, bot); ctx.closePath();
    ctx.fillStyle = lgrad(ctx, 0, -top, 0, bot, "#e2cc98", "#c4a874"); ctx.fill();
    ctx.fillStyle = "rgba(0,0,0,0.12)";
    for (var i = 0; i < 18; i++) ctx.fillRect(-w * 0.8 + ((i * 37) % 18) / 18 * w * 1.6, -top * 0.7 + ((i * 53) % 9) / 9 * top * 0.9, Math.max(1, S * 0.01), Math.max(1, S * 0.01));
  }
  // Each: the way it is placed (offset and tilt) and its hole, in its own coordinates (size S, standing on y = 0).
  var DECOR = {
    cap: {
      w: 1.25, h: 0.75, tx: 0, ty: -0.12, rot: -0.2,
      hole: function (S) { var R = S * 0.44, cx = -S * 0.1, b = S * 0.06; return { x: cx - R * 0.74, y: b - R * 0.17, rx: R * 0.22, ry: R * 0.22 }; },
      holePath: function (ctx, S) {
        var R = S * 0.44, cx = -S * 0.1, b = S * 0.06;
        ctx.beginPath(); ctx.moveTo(cx - R * 0.98, b); ctx.quadraticCurveTo(cx - R * 0.98, b - R * 0.42, cx - R * 0.72, b - R * 0.42);
        ctx.quadraticCurveTo(cx - R * 0.52, b - R * 0.4, cx - R * 0.5, b); ctx.closePath();
      },
      body: function (ctx, S, hue) {
        var R = S * 0.44, cx = -S * 0.1, b = S * 0.06;
        ctx.beginPath(); ctx.ellipse(cx, b, R, R * 0.95, 0, Math.PI, 0); ctx.closePath();
        var rg = ctx.createRadialGradient(cx - R * 0.4, b - R * 0.65, R * 0.05, cx, b, R * 1.3);
        rg.addColorStop(0, hsl(hue, 100, 76)); rg.addColorStop(0.45, hsl(hue, 70, 52)); rg.addColorStop(1, hsl(hue, 76, 30)); ctx.fillStyle = rg; ctx.fill();
      },
      over: function (ctx, S, hue) {
        var R = S * 0.44, cx = -S * 0.1, b = S * 0.06, i, k;
        ctx.fillStyle = hsl(hue, 74, 36); ctx.fillRect(cx - R * 0.99, b - R * 0.12, R * 0.5, R * 0.11);  // the strap
        ctx.fillStyle = "#c9ced4"; ctx.fillRect(cx - R * 0.8, b - R * 0.15, R * 0.12, R * 0.17);       // the buckle
        ctx.fillStyle = "#7d858e"; ctx.fillRect(cx - R * 0.77, b - R * 0.12, R * 0.06, R * 0.11);
        ctx.strokeStyle = hsl(hue, 76, 20, 0.5); ctx.lineWidth = Math.max(1, S * 0.012);
        var ks = [-0.35, 0.15, 0.6];
        for (i = 0; i < 3; i++) { k = ks[i]; ctx.beginPath(); ctx.moveTo(cx, b - R * 0.95); ctx.quadraticCurveTo(cx + k * R * 0.7, b - R * 0.5, cx + k * R * 1.05, b); ctx.stroke(); }
        ctx.fillStyle = hsl(hue, 76, 30); ctx.beginPath(); ctx.ellipse(cx, b - R * 0.95, S * 0.045, S * 0.022, 0, 0, TAU); ctx.fill();
        // The peak grows out of the crown's front edge.
        ctx.beginPath(); ctx.moveTo(cx + R * 0.1, b); ctx.bezierCurveTo(cx + R * 0.6, b - R * 0.12, cx + R * 1.35, b - R * 0.02, cx + R * 1.75, b + R * 0.2);
        ctx.bezierCurveTo(cx + R * 1.4, b + R * 0.34, cx + R * 0.7, b + R * 0.3, cx + R * 0.1, b + R * 0.16); ctx.closePath();
        ctx.fillStyle = lgrad(ctx, 0, b - R * 0.1, 0, b + R * 0.3, hsl(hue, 66, 48), hsl(hue, 76, 30)); ctx.fill();
        ctx.strokeStyle = "rgba(255,255,255,0.3)"; ctx.beginPath(); ctx.moveTo(cx + R * 0.2, b + R * 0.07); ctx.bezierCurveTo(cx + R * 0.7, b - R * 0.03, cx + R * 1.3, b + R * 0.04, cx + R * 1.62, b + R * 0.2); ctx.stroke();
        ctx.strokeStyle = hsl(hue, 76, 30); ctx.lineWidth = Math.max(1.5, S * 0.015); ctx.beginPath(); ctx.moveTo(cx - R * 0.5, b); ctx.lineTo(cx + R, b); ctx.stroke();
      }
    },
    shoe: {
      w: 1.9, h: 0.9, tx: 0, ty: 0.02, rot: -0.07,
      hole: function (S) { return { x: -S * 0.32, y: -S * 0.6, rx: S * 0.18, ry: S * 0.045 }; },
      holePath: function (ctx, S) { ctx.beginPath(); ctx.ellipse(-S * 0.32, -S * 0.6, S * 0.18, S * 0.045, 0.05, 0, TAU); },
      body: function (ctx, S, hue) {
        var red = hsl(hue, 70, 59), deep = hsl(hue, 58, 42), white = "#f4f1e8";
        ctx.beginPath(); ctx.moveTo(-S * 0.72, -S * 0.08); ctx.bezierCurveTo(-S * 0.78, -S * 0.4, -S * 0.68, -S * 0.62, -S * 0.5, -S * 0.62);
        ctx.lineTo(-S * 0.1, -S * 0.58); ctx.quadraticCurveTo(S * 0.2, -S * 0.48, S * 0.45, -S * 0.32); ctx.quadraticCurveTo(S * 0.8, -S * 0.22, S * 0.8, -S * 0.08); ctx.closePath();
        ctx.fillStyle = lgrad(ctx, 0, -S * 0.62, 0, -S * 0.1, red, deep); ctx.fill();
        ctx.beginPath(); ctx.moveTo(-S * 0.73, -S * 0.12); ctx.quadraticCurveTo(-S * 0.76, -S * 0.42, -S * 0.62, -S * 0.55); ctx.lineTo(-S * 0.56, -S * 0.12); ctx.closePath();
        ctx.fillStyle = white; ctx.fill();
        ctx.beginPath(); ctx.ellipse(-S * 0.32, -S * 0.6, S * 0.22, S * 0.07, 0.05, 0, TAU); ctx.fillStyle = hsl(hue, 60, 30); ctx.fill();  // the collar
      },
      over: function (ctx, S, hue) {
        var i, white = "#f4f1e8", line = hsl(hue, 60, 50);
        // The tongue: under all the laces and sticking up above them, darker red, light from above.
        ctx.beginPath(); ctx.moveTo(-S * 0.14, -S * 0.56); ctx.quadraticCurveTo(-S * 0.08, -S * 0.8, S * 0.1, -S * 0.73);
        ctx.quadraticCurveTo(S * 0.17, -S * 0.64, S * 0.12, -S * 0.56); ctx.lineTo(S * 0.5, -S * 0.36); ctx.lineTo(S * 0.38, -S * 0.3); ctx.closePath();
        ctx.fillStyle = lgrad(ctx, 0, -S * 0.8, S * 0.15, -S * 0.32, hsl(hue, 62, 52), hsl(hue, 66, 26)); ctx.fill();
        ctx.strokeStyle = hsl(hue, 70, 22, 0.6); ctx.lineWidth = Math.max(1, S * 0.008); ctx.stroke();
        ctx.fillStyle = "#e8e8e8";
        for (i = 0; i < 5; i++) { ctx.beginPath(); ctx.arc(-S * 0.06 + i * S * 0.11, -S * (0.55 - i * 0.055), S * 0.016, 0, TAU); ctx.fill(); }
        ctx.strokeStyle = "#fff"; ctx.lineWidth = Math.max(1.5, S * 0.02); ctx.lineCap = "round";
        for (i = 0; i < 4; i++) {
          var lx = i * S * 0.11, ly = -S * (0.52 - i * 0.055);
          ctx.beginPath(); ctx.moveTo(lx - S * 0.05, ly - S * 0.035); ctx.lineTo(lx + S * 0.06, ly + S * 0.035); ctx.stroke();
          ctx.beginPath(); ctx.moveTo(lx - S * 0.05, ly + S * 0.035); ctx.lineTo(lx + S * 0.06, ly - S * 0.035); ctx.stroke();
        }
        // The sole wraps the bottom of the shoe, with a rubber toe.
        ctx.beginPath(); ctx.moveTo(-S * 0.76, -S * 0.16); ctx.lineTo(S * 0.5, -S * 0.16); ctx.quadraticCurveTo(S * 0.72, -S * 0.3, S * 0.84, -S * 0.12);
        ctx.quadraticCurveTo(S * 0.88, 0, S * 0.74, 0); ctx.lineTo(-S * 0.72, 0); ctx.quadraticCurveTo(-S * 0.8, -S * 0.08, -S * 0.76, -S * 0.16); ctx.closePath();
        ctx.fillStyle = white; ctx.fill();
        ctx.strokeStyle = line; ctx.lineWidth = Math.max(1.5, S * 0.02); ctx.beginPath(); ctx.moveTo(-S * 0.75, -S * 0.08); ctx.lineTo(S * 0.8, -S * 0.08); ctx.stroke();
        ctx.strokeStyle = "rgba(0,0,0,0.15)"; ctx.lineWidth = Math.max(1, S * 0.01); ctx.beginPath(); ctx.moveTo(S * 0.5, -S * 0.16); ctx.quadraticCurveTo(S * 0.7, -S * 0.28, S * 0.82, -S * 0.14); ctx.stroke();
      }
    },
    castle: {
      w: 1.8, h: 1.25, tx: 0, ty: 0, rot: 0,
      hole: function (S) { return { x: 0, y: -S * 0.1, rx: S * 0.1, ry: S * 0.12 }; },
      holePath: function (ctx, S) { ctx.beginPath(); ctx.moveTo(-S * 0.1, 0); ctx.lineTo(-S * 0.1, -S * 0.14); ctx.arc(0, -S * 0.14, S * 0.1, Math.PI, 0); ctx.lineTo(S * 0.1, 0); ctx.closePath(); },
      body: function (ctx, S, hue, seed, it) {
        var sand1 = "#d9be86", sand2 = "#b99a62", r = rng(seed || 5), i;
        function crenels(x0, top, w, n) { var cw = w / (n * 2 - 1); for (var j = 0; j < n; j++) ctx.fillRect(x0 + j * 2 * cw, top - cw * 0.9, cw, cw * 0.9 + 1); }
        function tower(tx, w, h, cone) {
          var top = -h;
          ctx.fillStyle = lgrad(ctx, tx - w / 2, 0, tx + w / 2, 0, sand1, sand2); ctx.fillRect(tx - w / 2, top, w, h);
          if (cone) { ctx.beginPath(); ctx.moveTo(tx - w * 0.62, top); ctx.lineTo(tx, top - w * 1.1); ctx.lineTo(tx + w * 0.62, top); ctx.closePath(); ctx.fillStyle = lgrad(ctx, tx - w / 2, 0, tx + w / 2, 0, "#e3c991", sand2); ctx.fill(); }
          else { ctx.fillStyle = sand2; ctx.fillRect(tx - w * 0.6, top - w * 0.08, w * 1.2, w * 0.12); ctx.fillStyle = lgrad(ctx, tx - w * 0.6, 0, tx + w * 0.6, 0, sand1, sand2); crenels(tx - w * 0.6, top - w * 0.08, w * 1.2, 3); }
          ctx.fillStyle = DARK;  // windows
          for (var k = 0; k < 6; k++) {
            var wy = top + w * 0.45 + k * w * 1.2;
            if (wy > -w * 0.9) break;
            ctx.beginPath(); ctx.moveTo(tx - w * 0.13, wy + w * 0.3); ctx.lineTo(tx - w * 0.13, wy); ctx.arc(tx, wy, w * 0.13, Math.PI, 0); ctx.lineTo(tx + w * 0.13, wy + w * 0.3); ctx.fill();
          }
        }
        for (i = 0; i < 3; i++) tower(CASTLE_TOWERS[i][0] * S, CASTLE_TOWERS[i][1] * S, CASTLE_TOWERS[i][2] * S, CASTLE_TOWERS[i][3]);
        ctx.fillStyle = lgrad(ctx, -S * 0.6, 0, S * 0.6, 0, sand1, sand2); ctx.fillRect(-S * 0.6, -S * 0.36, S * 1.2, S * 0.36);
        ctx.fillStyle = sand1; crenels(-S * 0.6, -S * 0.36, S * 1.2, 9);
        for (i = 3; i < CASTLE_TOWERS.length; i++) tower(CASTLE_TOWERS[i][0] * S, CASTLE_TOWERS[i][1] * S, CASTLE_TOWERS[i][2] * S, CASTLE_TOWERS[i][3]);
        ctx.fillStyle = "rgba(120,90,50,0.35)";
        for (i = 0; i < 220; i++) ctx.fillRect(-S * 0.75 + r() * S * 1.5, -r() * S * 0.95, Math.max(1, S * 0.01), Math.max(1, S * 0.01));
        ctx.fillStyle = "#f3e2d0"; ctx.beginPath(); ctx.arc(-S * 0.3, -S * 0.4, S * 0.025, Math.PI, 0); ctx.fill(); ctx.beginPath(); ctx.arc(S * 0.4, -S * 0.39, S * 0.02, Math.PI, 0); ctx.fill();
      },
      over: function () {}
    }
  };

  /* The Christmas lights on the sand castle (b.xmas), hung up by someone: ONE string from the left tower to the right,
     sagging in swags from corner to corner – across the battlements and the roofs of the towers at the back, down
     behind a tower to the wall, and along the towers and the gate in front. Where it runs behind something it does not
     show. The sags are a little different on every castle (its seed); it sways slowly in the water. Warm white bulbs,
     lit also when the tank's light is off. */
  // The towers: [x, width, height, cone] (shares of S); the first three stand behind the wall.
  var CASTLE_TOWERS = [[-0.42, 0.2, 0.6, true], [0.45, 0.18, 0.55, true], [0.05, 0.22, 0.85, true],
                       [-0.66, 0.24, 0.55, false], [0.66, 0.24, 0.5, false], [-0.22, 0.16, 0.48, true], [0.28, 0.16, 0.44, true]];

  /** A hook on a tower: a lower corner of its roof, or a corner of its battlements (side -1 / 1). */
  function towerHook(t, S, side) {
    var tw = CASTLE_TOWERS[t], tx = tw[0] * S, w = tw[1] * S, h = tw[2] * S;
    return tw[3] ? { x: tx + side * w * 0.6, y: -h } : { x: tx + side * w * 0.58, y: -h - w * 0.08 };
  }

  /** Is (x, y) behind the wall or one of the front towers (for a string at the back)? */
  function castleFront(x, y, S) {
    if (x > -S * 0.6 && x < S * 0.6 && y > -S * 0.36) return true;
    var cw = S * 1.2 / 17;
    if (y > -S * 0.36 - cw * 0.9 && x > -S * 0.6 && x < S * 0.6 && Math.floor((x + S * 0.6) / cw) % 2 === 0) return true;
    for (var i = 3; i < CASTLE_TOWERS.length; i++) {
      var tw = CASTLE_TOWERS[i], tx = tw[0] * S, w = tw[1] * S, h = tw[2] * S, dx = Math.abs(x - tx);
      if (dx < w / 2 && y > -h) return true;
      if (tw[3]) { if (y > -h - w * 1.1 && dx < w * 0.62 * (1 - (-h - y) / (w * 1.1))) return true; }
      else if (dx < w * 0.6 && y > -h - w * 0.08 - w * 0.1) return true;
    }
    return false;
  }

  function castleLights(S, seed) {
    var r = rng((seed || 1) + 4242), out = [], i, H = function (t, s) { return towerHook(t, S, s); };
    // The string's way, hook to hook (back = runs at the back, hidden where something is in front of it).
    var way = [
      [H(3, -1)], [H(3, 1)], [H(0, -1), 1], [H(0, 1), 1], [H(2, -1), 1], [H(2, 1), 1], [H(1, -1), 1], [H(1, 1), 1],
      [H(4, -1), 1], [H(4, 1)],
      [{ x: S * 0.5, y: -S * 0.39 }, 1],  // down behind the right tower to the wall
      [H(6, 1)], [H(6, -1)], [{ x: S * 0.15, y: -S * 0.37 }], [{ x: -S * 0.15, y: -S * 0.37 }], [H(5, 1)], [H(5, -1)]
    ];
    for (i = 1; i < way.length; i++) {
      var a = way[i - 1][0], b = way[i][0], span = Math.hypot(b.x - a.x, b.y - a.y), back = !!way[i][1];
      // (the drop behind the tower hangs almost straight)
      var sag = i === 10 ? S * 0.01 : Math.max(S * 0.03, span * (0.18 + r() * 0.22));
      out.push({ a: a, b: b, sag: sag, back: back, ph: r() * TAU, sp: 0.0005 + r() * 0.0006 });
    }
    // The bulbs along it, evenly spaced (each its own breath).
    for (i = 0; i < out.length; i++) {
      var st = out[i], len = Math.hypot(st.b.x - st.a.x, st.b.y - st.a.y) + st.sag, n = Math.max(2, Math.round(len / (S * 0.045)));
      st.bulbs = [];
      for (var k = 1; k < n; k++) st.bulbs.push({ u: k / n, ph: r() * TAU, sp: 0.0006 + r() * 0.0012, tw: r(), s: 0.85 + r() * 0.3 });
      if (i < out.length - 1) st.bulbs.push({ u: 1, ph: r() * TAU, sp: 0.0006 + r() * 0.0012, tw: r(), s: 0.85 + r() * 0.3 });  // one on each hook
    }
    return out;
  }

  /** A point on a string at u (0–1): a sagging curve between its hooks (a loose end: hanging, curling a little),
      swaying with the water – most in the middle (the end, for a loose end). */
  function strandAt(st, u, now) {
    var sw = Math.sin(now * st.sp + st.ph), m = 4 * u * (1 - u);
    return { x: st.a.x + (st.b.x - st.a.x) * u + sw * st.sag * 0.25 * m,
             y: st.a.y + (st.b.y - st.a.y) * u + st.sag * (0.9 + 0.1 * Math.cos(now * st.sp * 1.3 + st.ph)) * m };
  }

  var glowSprite = null;
  function bulbGlow() {
    if (glowSprite) return glowSprite;
    var c = document.createElement("canvas"), n = 64; c.width = c.height = n;
    var x = c.getContext("2d"), g = x.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2);
    g.addColorStop(0, "rgba(255,248,230,1)"); g.addColorStop(0.12, "rgba(255,236,190,0.95)");
    g.addColorStop(0.3, "rgba(255,206,130,0.35)"); g.addColorStop(1, "rgba(255,190,110,0)");
    x.fillStyle = g; x.fillRect(0, 0, n, n);
    return (glowSprite = c);
  }

  /** The bulbs: each glows with a slow breath, a few twinkle quicker; a bigger glow in the dark (the tank's light
      off). Drawn into a picture of their own about 8 times a second; each frame only lays that picture over. */
  function paintBulbs(ctx, g, now, lamp, low) {
    var L = g.lights;
    if (!g.bulbCv) {
      var pad = g.S * 0.3;
      g.bulbCv = document.createElement("canvas"); g.bulbBox = { x: g.ix - pad, y: g.iy - pad };
      g.bulbCv.width = Math.ceil(g.img.width + pad * 2); g.bulbCv.height = Math.ceil(g.img.height + pad * 2);
    }
    if (!g.bulbAt || now - g.bulbAt > 90 || g.bulbLamp !== lamp) {
      g.bulbAt = now; g.bulbLamp = lamp;
      var c = g.bulbCv.getContext("2d");
      c.clearRect(0, 0, g.bulbCv.width, g.bulbCv.height);
      c.save(); c.translate(-g.bulbBox.x, -g.bulbBox.y); drawBulbs(c, g, L, now, lamp, low); c.restore();
    }
    ctx.drawImage(g.bulbCv, g.bulbBox.x, g.bulbBox.y);
  }

  /** The string's light on the castle: soft warm pools round the bulbs that show, cut to the castle's shape. */
  function castleGlow(g) {
    var c = document.createElement("canvas"); c.width = g.img.width; c.height = g.img.height;
    var x = c.getContext("2d"), S = g.S, ox = g.lx - g.ix, oy = g.ly - g.iy, R = S * 0.32, i, k;
    x.globalCompositeOperation = "lighter";
    for (i = 0; i < g.lights.length; i++) for (k = 0; k < g.lights[i].bulbs.length; k++) {
      var q = strandAt(g.lights[i], g.lights[i].bulbs[k].u, 0);
      if (g.lights[i].back && castleFront(q.x, q.y + S * 0.01, S)) continue;
      var gr = x.createRadialGradient(ox + q.x, oy + q.y, 0, ox + q.x, oy + q.y, R);
      gr.addColorStop(0, "rgba(255,190,110,0.22)"); gr.addColorStop(0.45, "rgba(255,170,90,0.09)"); gr.addColorStop(1, "rgba(255,160,80,0)");
      x.fillStyle = gr; x.fillRect(ox + q.x - R, oy + q.y - R, R * 2, R * 2);
    }
    x.globalCompositeOperation = "destination-in"; x.drawImage(g.img, 0, 0);
    return c;
  }

  function drawBulbs(ctx, g, L, now, lamp, low) {
    var spr = bulbGlow(), S = g.S, i, k;
    ctx.save(); ctx.translate(g.lx, g.ly);
    // The wires (dark green, thin), then the bulbs on them.
    ctx.strokeStyle = lamp ? "#203c1c" : "#0e1a0c"; ctx.lineWidth = Math.max(1, S * 0.006); ctx.lineCap = "round";
    for (i = 0; i < L.length; i++) {
      ctx.beginPath();
      var pen = false;
      for (k = 0; k <= 24; k++) {
        var p = strandAt(L[i], k / 24, now);
        if (L[i].back && castleFront(p.x, p.y, S)) { pen = false; continue; }
        if (pen) ctx.lineTo(p.x, p.y); else ctx.moveTo(p.x, p.y);
        pen = true;
      }
      ctx.stroke();
    }
    for (i = 0; i < L.length; i++) {
      for (k = 0; k < L[i].bulbs.length; k++) {
        var b = L[i].bulbs[k], q = strandAt(L[i], b.u, now);
        if (L[i].back && castleFront(q.x, q.y + S * 0.01, S)) continue;
        var br = 0.78 + 0.22 * Math.sin(now * b.sp + b.ph);
        if (b.tw > 0.85) br *= 0.85 + 0.15 * Math.max(0, Math.sin(now * 0.004 + b.ph * 3));  // a few twinkle quicker
        var core = S * 0.011 * b.s, glow = core * (lamp ? 4.5 : 7);
        if (!low) { ctx.globalAlpha = br * (lamp ? 0.75 : 1); ctx.drawImage(spr, q.x - glow, q.y - glow, glow * 2, glow * 2); }
        ctx.globalAlpha = 1;
        ctx.fillStyle = "rgba(255," + Math.round(238 + 14 * br) + "," + Math.round(200 + 40 * br) + "," + (0.75 + 0.25 * br) + ")";
        ctx.beginPath(); ctx.arc(q.x, q.y + core * 0.6, core, 0, TAU); ctx.fill();  // (hanging just under the wire)
      }
    }
    ctx.restore();
  }

  /** Where an object's hole is in the tank (for the fish), from its place and tilt. */
  function caveGeom(it, W, H, L) {
    var d = DECOR[it.type], x = it.x * W, y = sandY(L, x, W, H) + H * 0.012, base = it.type === "castle" ? 0.2 : it.type === "cap" ? 0.19 : 0.15, S = H * base * it.s;
    var ox = x + d.tx * S, oy = y + d.ty * S, h = d.hole(S), c = Math.cos(d.rot), sn = Math.sin(d.rot);
    return { it: it, d: d, base: base, x: x, y: y, S: S, ox: ox, oy: oy, hx: ox + c * h.x - sn * h.y, hy: oy + sn * h.x + c * h.y, hrx: h.rx, hry: h.ry };
  }

  /** The dark inside, seen through the hole: drawn over whatever is behind (plants, fish), under the fish inside. */
  function paintInside(ctx, g) {
    ctx.save(); ctx.translate(g.x + g.d.tx * g.S, g.y + g.d.ty * g.S); ctx.rotate(g.d.rot);
    g.d.holePath(ctx, g.S); ctx.fillStyle = DARK; ctx.fill(); ctx.restore();
  }

  /** The object as a small picture (with the hole see-through), and the sand round its foot as another (drawn over a
      fish inside, which is behind that sand). */
  function makeDecor(g, still, lamp, low) {
    var d = g.d, S = g.S, pad = S * 0.15, w = Math.ceil(S * d.w * 2 + pad * 2), h = Math.ceil(S * d.h + S * 0.25);
    var cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    var ctx = cv.getContext("2d"), ax = w / 2, ay = h - S * 0.12;
    function place(c2) { c2.translate(ax + d.tx * S, ay + d.ty * S); c2.rotate(d.rot); }
    ctx.save(); place(ctx); d.body(ctx, S, g.it.hue, g.it.seed, g.it); ctx.restore();
    if (g.it.xmas) { g.lights = castleLights(S, g.it.seed); g.lx = g.x + d.tx * S; g.ly = g.y + d.ty * S; }
    ctx.save(); place(ctx); ctx.globalCompositeOperation = "destination-out"; d.holePath(ctx, S); ctx.fillStyle = "#000"; ctx.fill(); ctx.restore();
    ctx.save(); place(ctx); d.over(ctx, S, g.it.hue); ctx.restore();
    var mc = document.createElement("canvas"); mc.width = w; mc.height = h;
    var m2 = mc.getContext("2d");
    // (lower round the cap, so the strap and buckle show clear of it)
    m2.save(); m2.translate(ax, ay); mound(m2, S * (g.it.type === "castle" ? 0.85 : g.it.type === "cap" ? 0.6 : 0.7), g.it.type === "cap" ? 0.04 : 0.09, S); m2.restore();
    if (!lamp) {
      ctx.globalCompositeOperation = m2.globalCompositeOperation = "source-atop"; ctx.fillStyle = m2.fillStyle = "rgba(4,10,22,0.68)";
      ctx.fillRect(0, 0, w, h); m2.fillRect(0, 0, w, h);
    }
    g.img = cv; g.sand = mc; g.ix = g.x - ax; g.iy = g.y - ay;
    ctx.globalCompositeOperation = m2.globalCompositeOperation = "source-over";  // (after the darkening above)
    if (g.lights) {
      // The string's light on the castle, baked into its picture (no extra layer each frame).
      var lit = castleGlow(g);
      ctx.save(); ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = lamp ? 0.22 : 0.42; ctx.drawImage(lit, 0, 0); ctx.restore();
      // The simpler quality: the string and its bulbs too, still (nothing redrawn while the tank runs).
      if (low) { ctx.save(); ctx.translate(-g.ix, -g.iy); drawBulbs(ctx, g, g.lights, 0, lamp, false); ctx.restore(); g.baked = true; }
    }
  }

  /** Plants sway; they grow from small to full size over the weeks. */
  function paintPlant(ctx, p, W, H, L, t, grow, lamp) {
    if (p.kind === 4) { paintKelp(ctx, p, W, H, L, t, grow, lamp); return; }
    var x = p.x * W, y = sandY(L, x, W, H) + H * 0.01, h = p.h * H * grow, r = rng(p.seed), i;
    var col = lamp ? hsl(p.kind === 3 ? 8 : p.hue, 55, 36) : hsl(p.hue, 25, 12), col2 = lamp ? hsl(p.kind === 3 ? 14 : p.hue + 10, 60, 46) : hsl(p.hue, 25, 16);
    for (i = 0; i < p.n; i++) {
      var off = (r() - 0.5) * H * 0.05, hh = h * (0.6 + r() * 0.4), sway = Math.sin(t * 0.0007 + p.ph + i * 0.7) * hh * 0.12 + Math.sin(t * 0.0013 + i) * hh * 0.03;
      var bx = x + off, tx = bx + sway + (r() - 0.5) * hh * 0.3, ty = y - hh;
      ctx.fillStyle = i % 2 ? col : col2;
      if (p.kind === 0) {  // grass: thin blades
        var w0 = H * 0.006;
        ctx.beginPath(); ctx.moveTo(bx - w0, y); ctx.quadraticCurveTo(bx + sway * 0.3, y - hh * 0.55, tx, ty); ctx.quadraticCurveTo(bx + sway * 0.3 + w0 * 2, y - hh * 0.5, bx + w0, y); ctx.fill();
      } else if (p.kind === 1) {  // broad leaves from the base
        var lw = hh * 0.16, a = (i / Math.max(1, p.n - 1) - 0.5) * 1.2;
        var lx = bx + Math.sin(a) * hh * 0.6 + sway, ly = y - Math.cos(a) * hh * 0.85;
        ctx.beginPath(); ctx.moveTo(bx, y);
        ctx.quadraticCurveTo((bx + lx) / 2 - lw, (y + ly) / 2, lx, ly);
        ctx.quadraticCurveTo((bx + lx) / 2 + lw, (y + ly) / 2, bx, y);
        ctx.fill();
      } else {  // a stem with pairs of leaves (red for kind 3)
        if (i > 2) continue;
        ctx.strokeStyle = col; ctx.lineWidth = Math.max(1, H * 0.004);
        ctx.beginPath(); ctx.moveTo(bx, y); ctx.quadraticCurveTo(bx + sway * 0.4, y - hh * 0.5, tx, ty); ctx.stroke();
        for (var j = 1; j < 8; j++) {
          var k = j / 8, sx = bx + (tx - bx) * k * k, sy = y - hh * k, ll = H * 0.022 * (1 - k * 0.4);
          ctx.fillStyle = j % 2 ? col : col2;
          ctx.beginPath(); ctx.moveTo(sx, sy); ctx.quadraticCurveTo(sx - ll, sy - ll * 0.7, sx - ll * 1.6, sy - ll * 0.2); ctx.quadraticCurveTo(sx - ll, sy + ll * 0.2, sx, sy); ctx.fill();
          ctx.beginPath(); ctx.moveTo(sx, sy); ctx.quadraticCurveTo(sx + ll, sy - ll * 0.7, sx + ll * 1.6, sy - ll * 0.2); ctx.quadraticCurveTo(sx + ll, sy + ll * 0.2, sx, sy); ctx.fill();
        }
      }
    }
  }

  /* ---------------------------------------------------------- the tank */
  function Tank(el, b, opts) {
    this.el = el;
    this.opts = opts || {};
    this.cv = document.createElement("canvas");
    this.cv.style.cssText = "position:absolute;left:0;top:0;width:100%;height:100%;display:block";
    this.still = document.createElement("canvas");
    this.algae = document.createElement("canvas");  // the film on the glass (low resolution, drawn large and blurry)
    this.algae.width = 48; this.algae.height = 27;
    el.appendChild(this.cv);
    this.fish = {};
    this.food = [];
    this.bubbles = [];
    this.puffs = [];  // sand whirled up by the crayfish
    this.diver = null;  // a diver swimming past now and then (sometimes with a shark close behind)
    this.dbub = [];
    this.last = 0;
    this.nextFeed = 0;
    this.nextChase = 0;
    this.nextSwap = 0;
    this.dirtyAt = 0;
    this.stopped = false;
    this.update(b);
    var self = this;
    this.tick = function (ts) { self._frame(ts); };
    this.handle = raf(this.tick);
  }

  Tank.prototype.now = function () { return this.opts.now ? this.opts.now() : Date.now(); };

  Tank.prototype.update = function (b) {
    var lay = JSON.stringify([b.pump_text, b.pump_label, b.seed, b.pump, b.cap, b.shoe, b.castle, b.xmas, b.bun, b.moves, b.corals, b.stones, b.plants, b.water, b.lamp, b.algae]);
    this.b = b;
    this.id = b.id;
    if (lay !== this.layKey) { this.layKey = lay; this.L = layout(b); this.size = null; }
    var keep = {}, i, f, list = [];
    // "count" alike: copies with their own id and a slightly different size, so they don't swim as one.
    for (i = 0; i < (b.fish || []).length; i++) {
      var src = b.fish[i], n = Math.max(1, Math.min(30, src.count || 1));
      for (var c = 0; c < n; c++) {
        if (!c) { list.push(src); continue; }
        var cp = {}; for (var key in src) cp[key] = src[key];
        cp.id = src.id + "#" + c; cp.size = (src.size || 1) * (0.88 + (hash(cp.id) % 25) / 100);
        list.push(cp);
      }
    }
    for (i = 0; i < list.length; i++) {
      f = list[i];
      keep[f.id] = true;
      var old = this.fish[f.id];
      if (!old || old.key !== JSON.stringify(f)) this.fish[f.id] = this._newSim(f, old);
    }
    for (var id in this.fish) if (!keep[id]) delete this.fish[id];
    this.lamp = b.lamp !== false;
    var q = b.quality || "auto";
    this.low = q === "low" || (q === "auto" && !!this.opts.low) || !this.lamp;
  };

  Tank.prototype._newSim = function (f, old) {
    var k = KINDS[f.kind] || KINDS.tetra, z = (hash(f.id) % 1000) / 1000;
    var s = old || { x: 0.2 + Math.random() * 0.6, y: k.bottom ? 0.8 : 0.2 + Math.random() * 0.5, vx: 0, vy: 0, face: 1, ph: Math.random() * TAU,
      mode: "wander", until: 0, tx: 0.5, ty: 0.5 };
    // Into the freezer: a fish on screen swims out of sight; one never seen here (or gone) stays away. Back out of
    // it (a new arrive time): dropped in from above again.
    if (old && old.f.arrive !== f.arrive) s.dropped = false;
    s.gone = !!f.frozen && (!old || !!old.gone || !!old.waiting);
    if (!f.frozen && old && old.gone) { s.gone = false; s.mode = "wander"; }
    s.f = f; s.k = k; s.lk = look(f); s.z = k.bottom ? 0.55 : z; s.key = JSON.stringify(f);
    return s;
  };

  Tank.prototype.stop = function () { this.stopped = true; caf(this.handle); if (this.cv.parentNode) this.cv.parentNode.removeChild(this.cv); };

  Tank.prototype._resize = function () {
    var w = this.el.offsetWidth, h = this.el.offsetHeight;
    if (!w || !h) return false;
    var dpr = Math.min(window.devicePixelRatio || 1, this.b.quality === "high" ? 2 : 1);
    var max = this.low ? 960 : this.b.quality === "high" ? 2560 : 1600, k = Math.min(dpr, max / w);
    var key = w + "x" + h + ":" + k + ":" + this.layKey + ":" + this.low;
    if (key === this.size) return true;
    this.size = key;
    this.cv.width = Math.round(w * k); this.cv.height = Math.round(h * k);
    this.still.width = this.cv.width; this.still.height = this.cv.height;
    paintStill(this.still, this.b, this.L, this.lamp, filterText(this.b, this.now(), this.opts.lang));
    var W = this.cv.width, H = this.cv.height, L = this.L;
    this.bunG = bunGeom(L, W, H);
    this.bunS = this.bunG ? makeBun(this.bunG, this.lamp) : null;  // in front of the plants at the back
    this.caves = [];
    for (var i = 0; i < L.items.length; i++) { var cg = caveGeom(L.items[i], W, H, L); makeDecor(cg, this.still, this.lamp, this.low); cg.n = i; this.caves.push(cg); }
    // Drawn from the back to the front: the bigger kinds of things further back (the castle behind the cap, the cap
    // behind the shoe); a new kind just needs its size in caveGeom.
    this.caves.sort(function (a, c) { return (c.base - a.base) || (a.n - c.n); });
    // Plants in front of the things on the bottom: never in front of the cap, the shoe or the bun; in front of the
    // castle only at its sides (not its middle). Such a plant is drawn behind instead.
    this.plantFront = [];
    for (i = 0; i < L.plants.length; i++) {
      var pp = L.plants[i], pxx = pp.x * W, ok = !!pp.front, m = H * 0.04;
      for (var c2 = 0; ok && c2 < this.caves.length; c2++) {
        var cv2 = this.caves[c2], x0 = cv2.ix, x1 = cv2.ix + cv2.img.width;
        if (cv2.it.type === "castle") { if (Math.abs(pxx - (x0 + x1) / 2) < (x1 - x0) * 0.3) ok = false; }
        else if (pxx > x0 - m && pxx < x1 + m) ok = false;
      }
      if (ok && this.bunS && pxx > this.bunS.x - m && pxx < this.bunS.x + this.bunS.img.width + m) ok = false;
      this.plantFront.push(ok);
    }
    if (this.algaeOn !== this.b.algae) {  // a light film to begin with, in patches
      this.algaeOn = this.b.algae;
      var a = this.algae.getContext("2d"), r = rng(hash(this.b.id)), am = ALGAE[this.b.algae || "normal"];
      a.clearRect(0, 0, 48, 27);
      for (i = 0; i < 40 * am; i++) {
        a.fillStyle = "rgba(80,120,50," + (0.015 + r() * 0.03) + ")";
        a.beginPath(); a.arc(r() * 48, 10 + r() * 20, 2 + r() * 5, 0, TAU); a.fill();
      }
    }
    return true;
  };

  /** The tank's height in the units of the fish's size (portrait halves: by the width). */
  Tank.prototype._unit = function () { return Math.min(this.cv.height, this.cv.width * 0.62) * 1.35; };

  Tank.prototype._frame = function (ts) {
    if (this.stopped) return;
    if (!this.cv.parentNode || !document.documentElement.contains(this.cv)) { this.stop(); return; }
    this.handle = raf(this.tick);
    var fps = this.low ? 24 : this.b.quality === "high" ? 60 : 30;
    if (ts - this.last < 1000 / fps - 2) return;
    var dt = Math.min(0.1, (ts - this.last) / 1000 || 0.03);
    this.last = ts;
    try {
      if (!this._resize()) return;
      this._step(dt, this.now());
      this._draw(this.now());
    } catch (e) {
      // An error here must not reload the page (the aquarium just carries on with the next frame);
      // the message goes with the page's report so it shows in the panel.
      this.errors = (this.errors || 0) + 1;
      if (!window.bsLastError || this.errors === 1) window.bsLastError = "aquarium: " + String((e && (e.message || e)) || "?").slice(0, 110) + (e && e.stack ? " @" + String(e.stack).split("\n")[1] : "").slice(0, 80);
    }
  };

  /* ---------------------------------------------------------- behaviour */
  Tank.prototype._visible = function (now) {
    // Waiting fish are not in the tank yet; beyond "max_visible" the others hide (in the cap or the shoe, or out
    // of sight) and take turns: every few minutes one leaves and the one that has been away longest comes back.
    var list = [], id, s, max = this.b.max_visible || 12, i;
    for (id in this.fish) {
      s = this.fish[id];
      if (s.f.frozen) {
        if (s.gone || s.mode === "away") { s.gone = s.waiting = true; continue; }
        if (s.mode !== "leave") { this._leave(s, now); s.cave = null; s.tx = s.x < 0.5 ? -0.15 : 1.15; s.ty = s.y; }
        s.waiting = false; list.push(s); continue;
      }
      var arr = s.f.arrive;
      s.waiting = arr === "pending" || (typeof arr === "number" && now < arr);
      if (!s.waiting) list.push(s);
    }
    list.sort(function (a, b) { return (a.f.born || 0) - (b.f.born || 0); });
    var shown = [], away = [];
    for (i = 0; i < list.length; i++) {
      if (list[i].mode === "away") away.push(list[i]);
      else if (list[i].mode !== "leave") shown.push(list[i]);
    }
    if (away.length && shown.length >= max && now >= (this.nextTurn || 0)) {
      this.nextTurn = now + 120000 + Math.random() * 120000;
      var go = shown.filter(function (x) { return !x.k.bottom && x.mode === "wander"; });
      if (go.length) { this._leave(go[Math.floor(Math.random() * go.length)], now); shown.length--; }
    }
    for (i = 0; shown.length > max && i < list.length; i++) {
      if (list[i].mode !== "away" && list[i].mode !== "leave" && list[i].mode !== "glass") { this._leave(list[i], now); shown.length--; }
    }
    away.sort(function (a, b) { return (a.awaySince || 0) - (b.awaySince || 0); });
    for (i = 0; i < away.length && shown.length < max; i++) { this._enter(away[i]); shown.push(away[i]); }
    return list;
  };

  Tank.prototype._leave = function (s, now) {
    var cave = this._cave(s);
    s.mode = "leave"; s.awaySince = now; s.caveSince = now; s.sink = 0; s.mound = 0; s.nibAt = 0;
    if (cave) { s.cave = cave; s.tx = cave.hx / this.cv.width; s.ty = cave.hy / this.cv.height; }
    else { s.cave = null; s.tx = s.x < 0.5 ? -0.15 : 1.15; s.ty = s.y; }
  };

  Tank.prototype._enter = function (s) {
    s.mode = "wander"; s.until = 0;
    if (s.cave) { s.x = s.cave.hx / this.cv.width; s.y = s.cave.hy / this.cv.height; s.inCave = true; }
    else { s.x = Math.random() < 0.5 ? -0.1 : 1.1; s.y = 0.3 + Math.random() * 0.4; }
  };

  Tank.prototype._cave = function (s) {
    if (!this.caves || !this.caves.length) return null;
    return this.caves[Math.floor(Math.random() * this.caves.length)];
  };

  /** Sand whirled up at (x, y) (shares of the tank), n grains for an animal of length S (pixels). */
  Tank.prototype._puff = function (x, y, n, S) {
    var H = this.cv.height || 1;
    for (var i = 0; i < n && this.puffs.length < 260; i++) {
      this.puffs.push({ x: x + (Math.random() - 0.5) * 0.02, y: y - Math.random() * 0.01, vx: (Math.random() - 0.5) * 0.09, vy: -(0.03 + Math.random() * 0.09),
        r: S / H * (0.02 + Math.random() * 0.05), born: this.now(), life: 2500 + Math.random() * 2000 });
    }
  };

  /** The crayfish's own moves: a hop backwards, digging itself down, lying buried (a mound), coming up again.
      Returns true while one of them is going on (no ordinary steering then). */
  Tank.prototype._crayfish = function (s, now, dt, W, sand) {
    var g = sand(clamp(s.x, 0, 1)) + CRAWL, t;
    if (s.mode === "hop") {
      t = (now - s.hopT) / 800;
      if (t >= 1) { s.mode = "wander"; s.until = 0; s.curl = 0; s.y = g; this._puff(s.x, g + 0.004, 10, s.L); return true; }
      s.x = s.hx0 + (s.hx1 - s.hx0) * (1 - (1 - t) * (1 - t));
      s.y = sand(clamp(s.x, 0, 1)) + CRAWL - Math.sin(Math.PI * t) * 0.07;
      s.curl = Math.sin(Math.PI * Math.min(1, t * 1.6)); s.vx = s.vy = 0; s.speed = 0;
      return true;
    }
    if (s.mode === "dig") {
      t = (now - s.digT) / 2500;
      if (Math.random() < dt * 25) this._puff(s.x + (Math.random() - 0.5) * s.L / W * 0.8, g + 0.004, 2, s.L);
      s.ph += dt * 12; s.sink = clamp(t, 0, 1); s.mound = clamp((t - 0.4) / 0.6, 0, 1) * 0.6; s.speed = 0;
      if (t >= 1) { s.mode = "buried"; s.until = now + 20000 + Math.random() * 40000; s.mound0 = now; }
      return true;
    }
    if (s.mode === "buried") {  // the sand settles into a mound over it; an antenna sticks out
      s.sink = 1; s.mound = Math.min(1, 0.6 + (now - s.mound0) / 2500 * 0.4);
      if (now > s.until) { s.mode = "emerge"; s.digT = now; }
      return true;
    }
    if (s.mode === "emerge") {
      t = (now - s.digT) / 1500;
      if (Math.random() < dt * 20) this._puff(s.x + (Math.random() - 0.5) * s.L / W * 0.8, g + 0.004, 2, s.L);
      s.sink = 1 - clamp(t, 0, 1); s.mound = 1 - clamp(t * 1.5, 0, 1);
      if (t >= 1) { s.mode = "wander"; s.until = 0; s.sink = 0; s.mound = 0; }
      return true;
    }
    return false;
  };

  /** A diver across the tank (from either side); half the time a shark close behind him – then he kicks 2–4 times as fast. */
  Tank.prototype._spawnDiver = function (now, shark) {
    var W = this.cv.width, H = this.cv.height, U = this._unit(), dir = Math.random() < 0.5 ? 1 : -1;
    if (shark == null) shark = Math.random() < 0.5;
    var d = { dir: dir, S: U * 0.33, y: H * (0.25 + Math.random() * 0.3), mult: shark ? 2 + Math.random() * 2 : 1, shark: shark ? { S: U * 0.5, y: 0 } : null, kick: 0, t0: now };
    d.x = dir > 0 ? -d.S * 0.6 : W + d.S * 0.6;
    d.gap = d.S * 0.58 + (shark ? d.shark.S * 0.5 + W * 0.04 : 0);  // the shark's snout a little behind the tips of the fins
    if (d.shark) d.shark.y = d.y;
    this.diver = d;
    return d;
  };

  Tank.prototype._stepDiver = function (dt, now, list) {
    var W = this.cv.width, H = this.cv.height, b = this.b, d = this.diver, i;
    // The diver's bubbles rise to the surface also after he has gone (they stood still on the screen then).
    for (i = this.dbub.length - 1; i >= 0; i--) { var bb = this.dbub[i]; bb.y -= H * 0.12 * dt; bb.x += Math.sin(bb.ph + bb.y / H * 30) * H * 0.003 * dt; if (bb.y < H * 0.012) this.dbub.splice(i, 1); }
    if (!d) {
      if (b.diver === false) return;
      if (!this.nextDiver) this.nextDiver = now + 180000 + Math.random() * 300000;
      if (now >= this.nextDiver) { this.nextDiver = now + 900000 + Math.random() * 900000; d = this._spawnDiver(now); } else return;
    }
    var v = W / 14 * d.mult;  // across in about 14 s (with the shark: much faster)
    d.x += d.dir * v * dt; d.kick += dt * (5 + 4 * d.mult);
    d.y += Math.sin(now / 900) * H * 0.01 * dt;
    if (d.shark) {  // always a little behind, following the diver's depth with a lag; the jaws snapping
      var sh = d.shark;
      sh.x = d.x - d.dir * (d.gap + W * 0.015 * (1 + Math.sin(now / 500))); sh.y += (d.y - sh.y) * Math.min(1, dt * 2);
      sh.jaw = 0.65 + 0.35 * Math.sin(now / 220);
    }
    if (Math.random() < dt * 3) this.dbub.push({ x: d.x + d.dir * d.S * 0.31, y: d.y - d.S * 0.02, r: d.S * (0.008 + Math.random() * 0.012), ph: Math.random() * TAU });
    // The fish keep out of the way.
    for (i = 0; i < list.length; i++) {
      var s = list[i], ex = d.shark ? d.shark.x : d.x, ey = d.shark ? d.shark.y : d.y;
      if (s.k.bottom || s.inCave || (s.mode !== "wander" && s.mode !== "food" && s.mode !== "nibble")) continue;
      if (Math.abs(s.x * W - ex) < d.S * 1.3 && Math.abs(s.y * H - ey) < d.S * 0.8) { s.mode = "flee"; s.until = now + 2500; s.from = { x: ex / W, y: ey / H }; s.nibAt = 0; }
    }
    var tail = d.x - d.dir * (d.gap + (d.shark ? d.shark.S * 0.65 : 0));
    if ((d.dir > 0 && tail > W + d.S * 0.6) || (d.dir < 0 && tail < -d.S * 0.6)) this.diver = null;
  };

  Tank.prototype._step = function (dt, now) {
    var W = this.cv.width, H = this.cv.height, U = this._unit(), L = this.L, b = this.b, i, j, s, list = this._visible(now);
    var sand = function (x) { return sandY(L, x * W, W, H) / H; };
    this._stepDiver(dt, now, list);
    if (this.nibbler && (this.nibbler.mode !== "nibble" || this.fish[this.nibbler.f.id] !== this.nibbler)) this.nibbler = null;
    // The sand the crayfish whirls up: it drifts, sinks and settles.
    for (i = this.puffs.length - 1; i >= 0; i--) {
      var pf = this.puffs[i];
      pf.x += pf.vx * dt; pf.y += pf.vy * dt; pf.vx *= Math.max(0, 1 - 1.5 * dt); pf.vy = pf.vy * Math.max(0, 1 - 1.2 * dt) + 0.05 * dt;
      if (pf.y > sand(clamp(pf.x, 0, 1))) { pf.y = sand(clamp(pf.x, 0, 1)); pf.vy = 0; }
      if (now - pf.born > pf.life) this.puffs.splice(i, 1);
    }
    // Food now and then, from the surface; it sinks and lies on the bottom a while.
    if (b.feed > 0) {
      if (!this.nextFeed) this.nextFeed = now + 20000 + Math.random() * b.feed * 30000;
      if (now >= this.nextFeed) {
        this.nextFeed = now + b.feed * 60000 * (0.5 + Math.random());
        var fx = 0.15 + Math.random() * 0.7, n = 10 + Math.floor(Math.random() * 8);
        for (i = 0; i < n; i++) this.food.push({ x: fx + (Math.random() - 0.5) * 0.12, y: -Math.random() * 0.03, vy: 0.018 + Math.random() * 0.02, ph: Math.random() * TAU, rest: 0 });
        // Feeding time: the eel comes out of hiding, and now and then swims up in an arc to snap a piece on the way down.
        for (var e in this.fish) {
          var ee = this.fish[e];
          if (!ee.k.hides || ee.waiting || ee.mode === "away" || ee.mode === "leave") continue;
          ee.inCave = false; ee.cave = null; ee.until = 0; ee.mode = "wander";
          if (Math.random() < 0.5) { ee.mode = "snap"; ee.snapUp = true; ee.snapX = fx; ee.until = now + 15000; }
        }
      }
    }
    for (i = this.food.length - 1; i >= 0; i--) {
      var fd = this.food[i];
      if (fd.rest) { if (now - fd.rest > 90000) this.food.splice(i, 1); continue; }
      fd.y += fd.vy * dt; fd.x += Math.sin(fd.ph + fd.y * 20) * 0.01 * dt;
      if (fd.y >= sand(fd.x) - 0.005) { fd.y = sand(fd.x) - 0.005; fd.rest = now; }
    }
    // Bubbles from the filter's nozzle: blown out sideways with the water, then they rise.
    if (b.pump !== "off") {
      var fg = filterGeom(W, H, b.pump === "right" ? -1 : 1), rate = this.low ? 14 : 30;
      if (Math.random() < rate * dt) this.bubbles.push({ x: fg.nx / W, y: (fg.ny + (Math.random() - 0.5) * H * 0.02) / H, vx: fg.side * (0.25 + Math.random() * 0.25) * H / W,
        r: 0.0015 + Math.random() * 0.005, ph: Math.random() * TAU });
      for (i = this.bubbles.length - 1; i >= 0; i--) {
        var bb = this.bubbles[i];
        bb.x += bb.vx * dt; bb.vx *= Math.max(0, 1 - 1.6 * dt);
        bb.y -= (0.03 + bb.r * 9) * dt * (1 - Math.min(1, Math.abs(bb.vx) * W / H * 2)) + 0.01 * dt;
        bb.x += Math.sin(bb.ph + bb.y * 30) * 0.0015 * dt;
        if (bb.y < 0.012 || bb.x < 0 || bb.x > 1) this.bubbles.splice(i, 1);
      }
    }
    // Now and then one fish chases another for a while.
    if (b.chase !== "off" && now >= this.nextChase) {
      this.nextChase = now + (b.chase === "often" ? 15000 : 45000) * (0.5 + Math.random());
      var free = [];
      for (i = 0; i < list.length; i++) if (list[i].mode === "wander" && !list[i].k.bottom && !list[i].inCave) free.push(list[i]);
      if (free.length > 1) {
        var a = free[Math.floor(Math.random() * free.length)], c = free[Math.floor(Math.random() * free.length)];
        if (a !== c) { a.mode = "chase"; a.prey = c; a.until = now + 3000 + Math.random() * 3000; c.mode = "flee"; c.until = a.until; c.from = a; }
      }
    }
    // Every few minutes a fish takes a turn in the cap or the shoe.
    if (now >= this.nextSwap && this.caves && this.caves.length) {
      this.nextSwap = now + 40000 + Math.random() * 80000;
      var cand = [];
      for (i = 0; i < list.length; i++) if (list[i].mode === "wander" && !list[i].k.bottom && !list[i].k.school && list[i].f.kind !== "discus" && list[i].f.kind !== "angel") cand.push(list[i]);
      if (cand.length) { s = cand[Math.floor(Math.random() * cand.length)]; s.mode = "visit"; s.cave = this._cave(s); s.until = now + 30000; s.caveSince = now; s.stay = 6000 + Math.random() * 6000; }
    }
    for (i = 0; i < list.length; i++) {
      s = list[i];
      var k = s.k, Lf = k.len * U * growth(now - (s.f.born || now), b.grow_weeks == null ? 3 : b.grow_weeks) * (s.f.size || 1);
      s.L = Lf;
      var speed = k.speed * (s.mode === "chase" || s.mode === "flee" ? 2.4 : s.mode === "food" ? 1.6 : 1), tx = s.tx, ty = s.ty;
      if (k.whiskers && s.mode !== "visit") speed *= 0.15 + Math.max(0, Math.sin(now / 280 + s.ph)) * 1.8;  // chewing its way along
      if (k.hides) speed *= (SPEEDS[b.eel_speed] || 1) * (s.inCave ? 1 : 0.7 + 0.6 * (0.5 + 0.5 * Math.sin(now / 2300 + s.ph * 3)));
      if (k.whiskers) speed *= SPEEDS[b.catfish_speed] || 1;
      // Just dropped in: from the surface, with a splash.
      if (s.f.arrive && typeof s.f.arrive === "number" && now - s.f.arrive < 6000 && !s.dropped) { s.dropped = true; s.x = 0.3 + Math.random() * 0.4; s.y = -0.02; s.vy = 0.25; s.vx = 0; this.splash = { x: s.x, t: now }; }
      if (s.mode === "away") continue;
      if (k.crawl && this._crayfish(s, now, dt, W, sand)) continue;
      if ((s.mode === "chase" || s.mode === "flee") && now > s.until) s.mode = "wander";
      if (s.mode === "snap") {
        // Up in an arc towards the falling food, then down again; whatever piece comes within reach is eaten.
        if (s.snapUp) { tx = s.snapX + (s.x < s.snapX ? 0.05 : -0.05); ty = 0.35; if (s.y < 0.4 || now > s.until - 7000) s.snapUp = false; }
        else { tx = s.snapX + (s.x < s.snapX ? 0.12 : -0.12); ty = sand(clamp(s.x, 0, 1)) - 0.04; }
        speed *= 1.5;
        var hx2 = s.x + s.face * Lf * 0.5 / W;
        for (j = 0; j < this.food.length; j++) {
          var fp = this.food[j];
          if (Math.abs(hx2 - fp.x) * W < Lf * 0.12 && Math.abs(s.y - fp.y) * H < Lf * 0.12) { this.food.splice(j, 1); s.gulp = now; s.snapUp = false; break; }
        }
        if (now > s.until || (!s.snapUp && s.y > sand(clamp(s.x, 0, 1)) - 0.08)) s.mode = "wander";
      }
      if (s.mode === "chase") { tx = s.prey.x; ty = s.prey.y; }
      if (s.mode === "flee") { tx = s.x + (s.x - s.from.x) * 3; ty = s.y + (s.y - s.from.y) * 3; }
      if (s.mode === "wander" || s.mode === "food") {
        // Food? The nearest piece (bottom fish: pieces on the bottom or close to it).
        var best = null, bd = 1e9;
        for (j = 0; j < this.food.length; j++) {
          var fo = this.food[j];
          if (k.bottom && fo.y < 0.7) continue;
          if (!k.bottom && fo.rest) continue;
          var dd = (fo.x - s.x) * (fo.x - s.x) + (fo.y - s.y) * (fo.y - s.y);
          if (dd < bd) { bd = dd; best = fo; }
        }
        if (best) {
          s.mode = "food"; tx = best.x; ty = best.y;
          var hx = s.x + s.face * Lf * 0.5 / W;
          if (Math.abs(hx - best.x) * W < Lf * 0.25 && Math.abs(s.y - best.y) * H < Lf * 0.25) { this.food.splice(this.food.indexOf(best), 1); s.gulp = now; }
        } else if (s.mode === "food") s.mode = "wander";
      }
      if (s.mode === "wander") {
        if (now > s.until || (Math.abs(s.tx - s.x) * W < Lf && Math.abs(s.ty - s.y) * H < Lf)) {
          s.until = now + 4000 + Math.random() * 7000;
          if (k.bottom) {
            // The eel goes into the cap or the shoe now and then; the catfish now and then cleans the glass;
            // the crayfish now and then digs itself down or hops backwards.
            var rr = Math.random();
            if (k.crawl && rr < 0.15) { s.mode = "dig"; s.digT = now; }
            else if (k.crawl && rr < 0.3) { s.mode = "hop"; s.hopT = now; s.hx0 = s.x; s.hx1 = clamp(s.x - s.face * (0.06 + Math.random() * 0.06), 0.05, 0.95); this._puff(s.x, sand(clamp(s.x, 0, 1)), 8, Lf); }
            else if (k.hides && this.caves.length && Math.random() < 0.35) { s.mode = "visit"; s.cave = this._cave(s); s.until = now + 60000; s.caveSince = now; }
            else if (s.f.kind === "catfish" && Math.random() < 0.06) { s.mode = "glass"; s.until = now + 30000 + Math.random() * 30000; s.gx = s.x; s.gy = 0.3 + Math.random() * 0.4; s.zoom = 0; s.pgx = s.pgy = null; s.gang = s.face < 0 ? Math.PI : 0; }
            s.tx = 0.05 + Math.random() * 0.9; s.ty = sand(s.tx) - 0.04;
          } else if (this.bunG && !this.nibbler && Math.random() < 0.12) {
            s.mode = "nibble"; this.nibbler = s; s.until = now + 25000; s.nibAt = 0;  // a bite of the cinnamon bun
          } else {
            s.tx = 0.06 + Math.random() * 0.88; s.ty = 0.1 + Math.random() * 0.62;
          }
        }
        tx = s.tx; ty = s.ty;
      }
      if (s.mode === "nibble") {
        // At the bitten side of the bun, facing it, nibbling for a few seconds.
        var bn = this.bunG;
        if (!bn || now > s.until) { s.mode = "wander"; s.until = 0; s.nibAt = 0; this.nibbler = null; }
        else {
          tx = (bn.bx + bn.side * Lf * 0.42) / W; ty = bn.by / H;
          if (!s.nibAt && Math.abs(tx - s.x) * W < Lf * 0.3 && Math.abs(ty - s.y) * H < Lf * 0.3) { s.nibAt = now; s.until = now + 4000 + Math.random() * 5000; }
          if (s.nibAt) { speed *= 0.25; s.dir = -bn.side; }
        }
      } else s.nibAt = 0;
      if (s.mode === "visit" || s.mode === "leave") {
        var cv = s.cave;
        // Not there within 20 s (something in the way): give up – or, leaving, swim out of sight instead.
        if (cv && !s.inCave && now - (s.caveSince || now) > 20000) {
          if (s.mode === "visit") { s.mode = "wander"; s.until = 0; cv = null; }
          else { s.cave = cv = null; s.tx = s.x < 0.5 ? -0.15 : 1.15; s.ty = s.y; tx = s.tx; ty = s.ty; }
        }
        if (!cv) { if (s.mode === "visit") s.mode = "wander"; }
        else {
          tx = cv.hx / W; ty = cv.hy / H;
          if (Math.abs(tx - s.x) * W < Lf * 0.6 && Math.abs(ty - s.y) * H < Lf * 0.6) {
            s.inCave = true;
            if (s.mode === "leave") { s.mode = "away"; s.awaySince = now; continue; }
            // Inside: small turns within the opening (only the opening shows), the eel's head looks out now and then.
            if (!s.inAt) s.inAt = now;
            if (now > s.until || (!k.hides && now - s.inAt > (s.stay || 8000))) {
              // Out again: up and away from the opening, so it doesn't hang about in front of it.
              s.mode = "wander"; s.inCave = false; s.inAt = 0; s.until = now + 6000;
              s.tx = clamp(s.x + (Math.random() < 0.5 ? -1 : 1) * (0.15 + Math.random() * 0.15), 0.06, 0.94); s.ty = 0.25 + Math.random() * 0.3;
            }
            else if (k.hides) {  // the eel: lies still in the opening, its head slowly in and out
              tx = (cv.hx + (s.dir || 1) * Math.sin(now / 3000 + s.ph) * cv.hrx * 0.4) / W; ty = cv.hy / H; speed *= 0.05;
            } else { tx = (cv.hx + Math.sin(now / 2500 + s.ph) * cv.hrx * 0.35) / W; ty = (cv.hy + Math.cos(now / 3100 + s.ph) * cv.hry * 0.3) / H; speed *= 0.3; }
          }
        }
        if (s.mode === "leave" && !cv && (s.x < -0.1 || s.x > 1.1)) { s.mode = "away"; s.awaySince = now; continue; }
      } else s.inCave = false;
      if (s.mode === "glass") {
        // On the glass: it comes closer (bigger), sucks its way across, cleaning the film, and goes back down.
        var left = s.until - now;
        s.zoom = clamp(s.zoom + (left > 2500 ? dt : -dt) / 2, 0, 1);
        if (left <= 0) { s.mode = "wander"; s.zoom = 0; continue; }
        // It chews its way along: moves a little with every bite.
        var bite = Math.max(0, Math.sin(now / 280)) * 2.2;
        s.gx += Math.sin(now / 4000 + s.ph) * 0.02 * dt * bite; s.gy += Math.cos(now / 5200 + s.ph) * 0.015 * dt * bite;
        var ogx = s.gx, ogy = s.gy;
        s.gx = clamp(s.gx, 0.1, 0.9); s.gy = clamp(s.gy, 0.15, 0.75);
        // It points the way it goes (turning smoothly), never backing.
        var mvx = (s.gx - (s.pgx == null ? ogx : s.pgx)) * W, mvy = (s.gy - (s.pgy == null ? ogy : s.pgy)) * H;
        s.pgx = s.gx; s.pgy = s.gy;
        if (mvx * mvx + mvy * mvy > 0.0004) {
          var want = Math.atan2(mvy, mvx), cur = s.gang == null ? want : s.gang, dlt = Math.atan2(Math.sin(want - cur), Math.cos(want - cur));
          s.gang = cur + dlt * Math.min(1, dt * 1.5);
        }
        var ax = this.algae.getContext("2d");
        if (s.zoom > 0.9) { ax.save(); ax.globalCompositeOperation = "destination-out"; ax.fillStyle = "rgba(0,0,0,0.5)"; ax.beginPath(); ax.arc(s.gx * 48, s.gy * 27, 2.5, 0, TAU); ax.fill(); ax.restore(); }
        continue;
      }
      // Steering: towards the target, apart from the others, schooling fish keep together.
      var dx = (tx - s.x) * W, dy = (ty - s.y) * H, dist = Math.sqrt(dx * dx + dy * dy) || 1, v = speed * U;
      if ((s.mode === "wander" || s.mode === "nibble") && dist < Lf * 3) v *= dist / (Lf * 3) + 0.15;
      var wx = dx / dist * v, wy = dy / dist * v * 0.7;
      if (!s.inCave && s.mode !== "leave") {
        var cx = 0, cy = 0, ax2 = 0, ay2 = 0, nn = 0;
        for (j = 0; j < list.length; j++) {
          var o = list[j];
          if (o === s || o.inCave || o.mode === "away" || o.mode === "glass" || o.sink > 0.5) continue;
          var ox = (s.x - o.x) * W, oy = (s.y - o.y) * H, od = Math.sqrt(ox * ox + oy * oy) || 1;
          if (od < (Lf + (o.L || Lf)) * 0.6) { wx += ox / od * v * 0.6; wy += oy / od * v * 0.6; }
          if (k.school && o.k.school && od < U * 0.25) { cx += o.x; cy += o.y; ax2 += o.vx; ay2 += o.vy; nn++; }
        }
        if (nn && s.mode === "wander") { wx += ((cx / nn - s.x) * W) * 0.5 + ax2 / nn * 0.5; wy += ((cy / nn - s.y) * H) * 0.5 + ay2 / nn * 0.5; }
      }
      var turn = Math.min(1, dt * (k.fins === "eel" ? 2 : 2.2));
      s.vx += (wx - s.vx) * turn; s.vy += (wy - s.vy) * turn;
      if (s.vy > 0.18 * U && s.dropped && now - s.f.arrive < 6000) s.vy *= 0.98;  // sinking in after the splash
      s.x += s.vx * dt / W; s.y += s.vy * dt / H;
      if (s.nibAt) { s.x += (tx - s.x) * Math.min(1, dt * 2); s.y += (ty - s.y) * Math.min(1, dt * 2); s.vx = s.vy = 0; }  // nose to the bite, level
      // Stay in the water: below the surface, above the sand (bottom fish close to it).
      var bottom = sand(clamp(s.x, 0, 1)) - (k.crawl ? -CRAWL : k.bottom ? 0.03 : 0.06) - (s.inCave ? -0.1 : 0);
      if (s.mode === "nibble" && this.bunG) bottom = Math.max(bottom, this.bunG.by / H + 0.01);
      // On the way into the cap, shoe or castle it may go as low as the opening (the castle's gate is by the sand).
      if ((s.mode === "visit" || s.mode === "leave") && s.cave) bottom = Math.max(bottom, s.cave.hy / H + 0.01);
      if (s.mode !== "leave" && s.mode !== "away") s.y = clamp(s.y, 0.05, s.inCave ? 1 : bottom);
      if (k.bottom && !s.inCave && s.mode !== "visit" && s.mode !== "snap") s.y += (bottom - s.y) * Math.min(1, dt * 0.8);
      if (k.crawl && !s.inCave && s.mode !== "leave" && s.mode !== "visit") s.y = bottom;  // the crayfish walks on the sand
      var sp = Math.sqrt(s.vx * s.vx + s.vy * s.vy);
      s.ph += dt * (3 + 9 * sp / (U * 0.1)) * (k.fins === "eel" ? 0.7 : 1);
      // Turn round as soon as it moves the other way (slow ones too – no swimming backwards); inside: no turning.
      if (Math.abs(s.vx) > U * Math.min(0.004, k.speed * 0.05) && !s.inCave && !s.nibAt) s.dir = s.vx > 0 ? 1 : -1;
      s.face += ((s.dir || 1) - s.face) * Math.min(1, dt * 3);
      s.speed = sp;
      // The mouth: open when it eats (snaps shut on a piece), nibbling at the bun, now and then a little by itself.
      var mt = s.gulp && now - s.gulp < 300 ? 1 : s.nibAt ? 0.5 + 0.5 * Math.sin(now / 140 + s.ph) : s.mode === "food" ? 0.6
        : s.mode === "snap" && s.snapUp ? 0.8 : Math.sin(now / 1900 + s.ph * 7) > 0.96 ? 0.4 : 0;
      s.mo = (s.mo || 0) + (mt - (s.mo || 0)) * Math.min(1, dt * 12);
    }
    // The film on the glass grows slowly (cleaned by the catfish).
    var am2 = ALGAE[b.algae || "normal"];
    if (am2 && now - this.dirtyAt > 30000 / am2) {
      this.dirtyAt = now;
      var ag = this.algae.getContext("2d");
      ag.fillStyle = "rgba(80,120,50,0.008)";
      ag.beginPath(); ag.arc(Math.random() * 48, 8 + Math.random() * 20, 4 + Math.random() * 8, 0, TAU); ag.fill();
    }
  };

  /* ---------------------------------------------------------- drawing */
  Tank.prototype._draw = function (now) {
    var ctx = this.cv.getContext("2d"), W = this.cv.width, H = this.cv.height, L = this.L, b = this.b, i, s, lamp = this.lamp;
    ctx.drawImage(this.still, 0, 0);
    if (b.pump !== "off") paintFilterText(ctx, W, H, b, now, lamp, this.opts.lang);
    var t = now, plantGrow = growth(now - (b.planted || now), b.grow_weeks == null ? 3 : b.grow_weeks);
    for (i = 0; i < L.plants.length; i++) if (!this.plantFront[i]) paintPlant(ctx, L.plants[i], W, H, L, t, plantGrow, lamp);
    if (this.bunS) ctx.drawImage(this.bunS.img, this.bunS.x, this.bunS.y);
    // Food.
    ctx.fillStyle = lamp ? "#c8763a" : "#5a3a22";
    for (i = 0; i < this.food.length; i++) ctx.fillRect(this.food[i].x * W - H * 0.004, this.food[i].y * H - H * 0.003, H * 0.008, H * 0.006);
    var list = [], id;
    for (id in this.fish) { s = this.fish[id]; if (!s.waiting && s.L && s.mode !== "away") list.push(s); }
    list.sort(function (a, b2) { return a.z - b2.z; });
    var self = this, drawOne = function (s2) {
      if (s2.mode === "glass") return;
      if (s2.k.crawl) {  // the crayfish: half in the sand while it digs, under a mound when buried
        var S = s2.L;
        ctx.save(); ctx.translate(s2.x * W, s2.y * H); ctx.scale(s2.face, 1);
        if (s2.sink) { ctx.save(); ctx.beginPath(); ctx.rect(-S * 2, -S * 2, S * 4, S * 2.02); ctx.clip(); ctx.translate(0, s2.sink * S * 0.4); }
        if (!(s2.sink >= 1)) paintCrayfish(ctx, s2.lk, S, s2.ph, s2.curl || 0, 0.3 + 0.3 * Math.sin(now / 700 + s2.ph));
        if (s2.sink) ctx.restore();
        paintMound(ctx, s2.lk, S, s2.mound || 0, now + s2.ph * 1000, lamp);
        ctx.restore();
        return;
      }
      ctx.save();
      ctx.translate(s2.x * W, s2.y * H);
      var pitch = clamp(Math.atan2(s2.vy, Math.abs(s2.vx) + 1e-3), -0.5, 0.5);
      var swim = (s2.speed || 0) / (self._unit() * 0.1), flap = Math.sin(s2.ph * 1.3);
      if (s2.k.whiskers) s2.lk.chew = (Math.sin(now / 280 + s2.ph) + 1) / 2;
      s2.lk.mouth = s2.mo || 0;
      if (s2.z < 0.3 && !s2.inCave) ctx.globalAlpha = 0.85;
      var turn = 1 - Math.abs(s2.face), side = s2.face < 0 ? -1 : 1;
      if (turn > 0.03 && !self.low) {
        // Turning round: never flat as paper – at its thinnest a fifth as wide, a little taller, shaded round
        // (dark at the edges, light down the middle), so it has form and thickness for a moment.
        var Lf = s2.L, cw = Math.ceil(Lf * 3.4), chh = Math.ceil(Lf * 2.4);
        var oc = self._turnCv || (self._turnCv = document.createElement("canvas"));
        if (oc.width < cw || oc.height < chh) { oc.width = Math.max(oc.width, cw); oc.height = Math.max(oc.height, chh); }
        var o = oc.getContext("2d");
        o.setTransform(1, 0, 0, 1, 0, 0); o.globalCompositeOperation = "source-over"; o.clearRect(0, 0, oc.width, oc.height);
        o.translate(oc.width / 2, oc.height / 2);
        paintFish(o, s2.lk, Lf, s2.ph, s2.k.wave * (0.4 + Math.min(1, swim)), flap, false);
        o.setTransform(1, 0, 0, 1, 0, 0); o.globalCompositeOperation = "source-atop";
        var sh = o.createLinearGradient(oc.width / 2 - Lf * 0.9, 0, oc.width / 2 + Lf * 0.9, 0);
        sh.addColorStop(0, "rgba(0,0,0," + 0.55 * turn + ")"); sh.addColorStop(0.5, "rgba(255,255,255," + 0.14 * turn + ")"); sh.addColorStop(1, "rgba(0,0,0," + 0.55 * turn + ")");
        o.fillStyle = sh; o.fillRect(0, 0, oc.width, oc.height);
        ctx.scale(side * Math.max(Math.abs(s2.face), 0.2), 1 + 0.07 * turn);
        ctx.rotate(pitch * side * Math.abs(s2.face));  // (as below: the tilt fades out while it turns)
        ctx.drawImage(oc, 0, 0, oc.width, oc.height, -oc.width / 2, -oc.height / 2, oc.width, oc.height);
      } else {
        ctx.scale(s2.face, 1);
        ctx.rotate(pitch * side * Math.abs(s2.face));
        paintFish(ctx, s2.lk, s2.L, s2.ph, s2.k.wave * (0.4 + Math.min(1, swim)), flap, self.low);
      }
      ctx.restore();
    };
    for (i = 0; i < list.length; i++) if (list[i].z < 0.4 && !(list[i].inCave && list[i].cave)) drawOne(list[i]);
    // The cap and the shoe: inside, the fish in there, the shell.
    // The cap, the shoe and the castle; a fish inside is seen only in the opening (in front of its edge and strap).
    // One thing at a time, from the back to the front: its dark inside, the thing itself, the fish inside it (seen
    // only in the opening). So a thing in front covers the one behind – opening and all – whatever the things are.
    for (i = 0; i < this.caves.length; i++) {
      var cg = this.caves[i];
      paintInside(ctx, cg);
      ctx.drawImage(cg.img, cg.ix, cg.iy);
      if (cg.lights && !cg.baked) paintBulbs(ctx, cg, now, lamp, this.low && this.lamp);
      for (var f2 = 0; f2 < list.length; f2++) {
        if (!(list[f2].inCave && list[f2].cave === cg)) continue;
        ctx.save(); ctx.translate(cg.x + cg.d.tx * cg.S, cg.y + cg.d.ty * cg.S); ctx.rotate(cg.d.rot); cg.d.holePath(ctx, cg.S); ctx.restore();
        ctx.save(); ctx.clip(); drawOne(list[f2]); ctx.restore();
      }
      ctx.drawImage(cg.sand, cg.ix, cg.iy);  // its sand: in front of a fish inside
    }
    for (i = 0; i < list.length; i++) if (list[i].z >= 0.4 && !(list[i].inCave && list[i].cave)) drawOne(list[i]);
    // Sand whirled up by the crayfish.
    for (i = 0; i < this.puffs.length; i++) {
      var pf = this.puffs[i], pa = 1 - (now - pf.born) / pf.life;
      ctx.fillStyle = lamp ? "rgba(218,196,148," + (0.55 * pa) + ")" : "rgba(70,64,50," + (0.55 * pa) + ")";
      ctx.beginPath(); ctx.arc(pf.x * W, pf.y * H, pf.r * H, 0, TAU); ctx.fill();
    }
    // The diver (and the shark behind him), in front of the fish.
    var dv = this.diver;
    if (dv) {
      if (dv.shark) { ctx.save(); ctx.translate(dv.shark.x, dv.shark.y); ctx.scale(dv.dir, 1); paintShark(ctx, dv.shark.S, dv.shark.jaw || 0, Math.sin(now / 150), this.b.santa_hat); ctx.restore(); }
      ctx.save(); ctx.translate(dv.x, dv.y); ctx.scale(dv.dir, 1); paintDiver(ctx, dv.S, dv.kick); ctx.restore();
    }
    ctx.strokeStyle = lamp ? "rgba(255,255,255,0.75)" : "rgba(200,220,230,0.35)"; ctx.lineWidth = Math.max(1, H * 0.0025);
    for (i = 0; i < this.dbub.length; i++) { var db = this.dbub[i]; ctx.beginPath(); ctx.arc(db.x, db.y, db.r, 0, TAU); ctx.stroke(); }
    for (i = 0; i < L.plants.length; i++) if (this.plantFront[i]) paintPlant(ctx, L.plants[i], W, H, L, t, plantGrow, lamp);
    // Bubbles.
    ctx.strokeStyle = lamp ? "rgba(255,255,255,0.7)" : "rgba(200,220,230,0.35)";
    ctx.lineWidth = Math.max(1, H * 0.0025);
    for (i = 0; i < this.bubbles.length; i++) { var bb = this.bubbles[i]; ctx.beginPath(); ctx.arc(bb.x * W, bb.y * H, bb.r * H, 0, TAU); ctx.stroke(); }
    // A new fish's splash.
    if (this.splash && now - this.splash.t < 1500) {
      var k2 = (now - this.splash.t) / 1500;
      ctx.strokeStyle = "rgba(255,255,255," + (0.8 * (1 - k2)) + ")"; ctx.lineWidth = Math.max(1, H * 0.004);
      ctx.beginPath(); ctx.ellipse ? ctx.ellipse(this.splash.x * W, H * 0.012, H * 0.03 + k2 * H * 0.1, H * 0.008 + k2 * H * 0.015, 0, 0, TAU) : ctx.arc(this.splash.x * W, H * 0.012, H * 0.05, 0, TAU); ctx.stroke();
    }
    // The film on the glass, and the catfish on it (in front of everything).
    ctx.save();
    ctx.globalAlpha = (lamp ? 1 : 0.6) * (ALGAE[b.algae || "normal"] ? 1 : 0);
    ctx.drawImage(this.algae, 0, 0, W, H);
    ctx.restore();
    for (id in this.fish) {
      s = this.fish[id];
      if (s.mode !== "glass" || s.waiting) continue;
      var z = s.zoom * s.zoom * (3 - 2 * s.zoom);
      ctx.save();
      ctx.translate((s.x + (s.gx - s.x) * z) * W, (s.y + (s.gy - s.y) * z) * H);
      ctx.rotate(s.gang != null ? s.gang : (s.face < 0 ? Math.PI : 0));
      var sc = 1 + z * 0.7;
      ctx.scale(sc, sc);
      ctx.globalAlpha = 0.3 + 0.7 * z;
      if (z < 0.5) paintFish(ctx, s.lk, s.L, s.ph, 0.02, 0, true);
      else paintBelly(ctx, s.lk, s.L, Math.sin(now / 400), (Math.sin(now / 280) + 1) / 2);
      ctx.restore();
    }
    if (!lamp) {  // the light off: a little moonlight from above
      var mg = ctx.createLinearGradient(0, 0, 0, H * 0.4);
      mg.addColorStop(0, "rgba(120,150,200,0.08)"); mg.addColorStop(1, "rgba(120,150,200,0)");
      ctx.fillStyle = mg; ctx.fillRect(0, 0, W, H * 0.4);
    }
  };

  /* ---------------------------------------------------------- outside */
  window.BildschemaAquarium = {
    kinds: KINDS,
    paint: { shark: paintShark, diver: paintDiver, crayfish: paintCrayfish },  // (for tests and proposals)
    start: function (el, board, opts) { this.last = new Tank(el, board, opts); return this.last; },  // (last: for tests)
    /** One fish, still, filling the canvas (for the panel's list and editor). */
    drawFish: function (canvas, f, mouth, style) {
      var ctx = canvas.getContext("2d"), W = canvas.width, H = canvas.height, lk = look(f), k = lk.k;
      lk.mouth = mouth || 0; lk.mouthStyle = style;
      ctx.clearRect(0, 0, W, H);
      if (k.crawl) {
        var S = Math.min(W / 1.7, H / 0.62);
        ctx.save(); ctx.translate(W * 0.36, H * 0.82); paintCrayfish(ctx, lk, S, 0.5, 0, 0.3); ctx.restore();
        return;
      }
      var big = k.tail === "fan" || k.tail === "lyre" || k.tail === "sword";
      var L = Math.min(W * (k.fins === "eel" ? 0.9 : big ? 0.5 : 0.62), H * 0.75 / Math.max(k.h, 0.3));
      ctx.save();
      ctx.translate(W * (big ? 0.6 : 0.52), H / 2);
      paintFish(ctx, lk, L, 0.6, k.wave * 0.5, 0.3, false);
      ctx.restore();
    }
  };
})();
