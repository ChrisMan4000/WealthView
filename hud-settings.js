/* WealthView HUD settings: gear top left and a SYSTEM SETTINGS panel, same look and place as the
   IronMan J.A.R.V.I.S. HUD (hud-settings.js there). Options that cut CPU, GPU and RAM: map frame rate,
   effects, update timers, pause while the tab is hidden. Saved per browser in localStorage 'wvHudS'.
   Defaults = the normal look. Other scripts read window.WVH and listen with wvHudOn(fn). */
(function () {
  'use strict';
  const DEF = { fps: 60, glow: true, blink: true, spin: true, scan: true, quick: 5, watch: 1, live: 'live', hidden: true };
  const ECO = { fps: 10, glow: false, blink: false, spin: false, scan: false, quick: 15, watch: 5, live: '30', hidden: true };
  let saved = {}; try { saved = JSON.parse(localStorage.getItem('wvHudS') || '{}') || {}; } catch (e) { saved = {}; }
  const S = window.WVH = Object.assign({}, DEF, saved);
  const subs = []; window.wvHudOn = fn => subs.push(fn);
  const store = () => { try { localStorage.setItem('wvHudS', JSON.stringify(S)); } catch (e) { /* private mode */ } };

  /* effects are plain CSS switches on <html>, so nothing has to be re-rendered */
  const st0 = document.createElement('style');
  st0.textContent = 'html.wvNoGlow .gl.br{animation:none!important}' +
    'html.wvNoBlink .dot.live,html.wvNoBlink .dot.err,html.wvNoBlink .bd.live::before,html.wvNoBlink .bx.alarm .bt,html.wvNoBlink .tr.unseen,html.wvNoBlink #chatMic.on{animation:none!important}' +
    'html.wvNoSpin .spin1,html.wvNoSpin .spin2,html.wvNoSpin .spin3{animation:none!important}' +
    'html.wvNoScan body::after{display:none}';
  document.head.appendChild(st0);
  function apply() {
    const h = document.documentElement.classList;
    h.toggle('wvNoGlow', !S.glow); h.toggle('wvNoBlink', !S.blink); h.toggle('wvNoSpin', !S.spin); h.toggle('wvNoScan', !S.scan);
    subs.forEach(f => { try { f(S); } catch (e) { /* one bad listener must not stop the rest */ } });
  }
  apply();

  /* ---------- rugged box (J.A.R.V.I.S. style E), drawn once when the panel opens or resizes ---------- */
  const C = 'rgb(60,190,235)', R = Math.random;
  function rug(el) {
    let c = el.querySelector(':scope>canvas.wvbx'); if (!c) { c = document.createElement('canvas'); c.className = 'wvbx'; el.prepend(c); }
    const W = el.offsetWidth, H = el.offsetHeight, d = devicePixelRatio || 1; if (!W || !H) return;
    c.width = W * d; c.height = H * d; const x = c.getContext('2d'); x.scale(d, d);
    const cs = Math.min(12, H / 4), P = o => [[cs + o, o], [W - o, o], [W - o, H - cs - o], [W - cs - o, H - o], [o, H - o], [o, cs + o]];
    const poly = p => { x.beginPath(); p.forEach((q, i) => i ? x.lineTo(q[0], q[1]) : x.moveTo(q[0], q[1])); x.closePath(); };
    poly(P(1)); let g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, 'rgb(16,36,50)'); g.addColorStop(1, 'rgb(4,11,17)');   /* solid: WealthView pop-ups are not see-through (v1.43) */ x.fillStyle = g; x.fill();
    x.save(); x.clip(); g = x.createLinearGradient(0, 0, 0, H * .35); g.addColorStop(0, 'rgba(255,255,255,.05)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, W, H * .35);
    x.fillStyle = 'rgba(255,255,255,.025)'; for (let y = 0; y < H; y += 3) x.fillRect(0, y, W, 1);
    for (let i = 0, n = W * H / 260; i < n; i++) { x.fillStyle = R() < .5 ? 'rgba(200,235,255,' + (R() * .1) + ')' : 'rgba(0,0,0,' + (R() * .25) + ')'; x.fillRect(R() * W, R() * H, R() * 1.6, R() * 1.6); }
    x.restore();
    x.lineWidth = 1; x.strokeStyle = 'rgba(255,255,255,.08)'; x.beginPath(); x.moveTo(3, H - 4); x.lineTo(3, cs + 3); x.lineTo(cs + 3, 3); x.lineTo(W - 4, 3); x.stroke();
    x.strokeStyle = 'rgba(0,0,0,.6)'; x.beginPath(); x.moveTo(W - 3, 4); x.lineTo(W - 3, H - cs - 3); x.lineTo(W - cs - 3, H - 3); x.lineTo(4, H - 3); x.stroke();
    x.strokeStyle = C; x.globalAlpha = .85; x.lineWidth = 1.1; const p = P(.5);
    for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length], L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, L / 7 | 0); x.beginPath(); let pen = 0;
      for (let k = 0; k <= n; k++) { const t = k / n, px = a[0] + (b[0] - a[0]) * t + (R() - .5) * .9, py = a[1] + (b[1] - a[1]) * t + (R() - .5) * .9; if (R() < .03 && k) { pen = 0; continue; } if (pen) x.lineTo(px, py); else x.moveTo(px, py); pen = 1; } x.stroke(); }
    x.globalAlpha = .22; poly(P(5)); x.stroke(); x.globalAlpha = 1;
    if (H > 140) { x.fillStyle = 'rgba(60,190,235,.4)'; for (let y = cs + 14; y < H - cs - 10; y += 11) x.fillRect(6, y, y % 55 < 11 ? 6 : 3, 1); }
  }

  /* ---------- gear + panel (sizes in rem: WealthView scales with the screen height) ---------- */
  const css = `
#wvGear{position:fixed;left:1.2rem;top:1rem;width:3.3rem;height:3.3rem;display:grid;place-items:center;cursor:pointer;z-index:60;color:${C}}
#wvGear svg{width:1.85rem;height:1.85rem;transition:transform .6s}#wvGear:hover svg{transform:rotate(90deg)}#wvGear.on{color:var(--hud-green)}
.wvrug{position:relative;isolation:isolate}.wvrug>canvas.wvbx{position:absolute;left:0;top:0;width:100%;height:100%;z-index:-1;pointer-events:none}
#wvSet{position:fixed;z-index:59;left:1.2rem;top:5rem;width:43rem;max-width:calc(100vw - 2.4rem);color:${C};font:1rem/1.4 var(--hud-font);letter-spacing:.06em;transition:opacity .25s,transform .25s}
#wvSet.hide{opacity:0;transform:translateX(-1.3rem);pointer-events:none}
#wvSet .scr{max-height:calc(100vh - 6.5rem);overflow:auto;padding:.3rem .5rem 1.8rem;scrollbar-width:thin;scrollbar-color:rgba(60,190,235,.35) transparent}
.wvph{display:flex;justify-content:space-between;align-items:baseline;padding:1rem 1.15rem .65rem}.wvph h1{margin:0;font-size:1.15rem;letter-spacing:.3em;font-weight:normal}.wvph small{opacity:.45;font-size:.75rem}
.wvln{height:1px;margin:0 1.15rem;background:linear-gradient(90deg,${C},transparent)}
.wvsec{padding:.85rem 1.15rem .5rem}.wvsec h2{margin:0 0 .65rem;font-size:.83rem;letter-spacing:.35em;font-weight:normal;color:rgb(235,160,95)}.wvsec h2:before{content:"// ";opacity:.6}
.wvrow{display:grid;grid-template-columns:13rem 1fr 4.5rem;gap:1rem;align-items:center;margin:.6rem 0}.wvrow label{font-size:.92rem;opacity:.85}.wvrow .val{text-align:right;font-size:.83rem;opacity:.7}
.wvseg{display:flex}.wvseg button{flex:1;padding:.33rem 0;border:1px solid rgba(60,190,235,.35);background:rgba(0,0,0,.25);color:${C};font:inherit;font-size:.83rem;letter-spacing:.06em;cursor:pointer;margin-left:-1px;text-transform:none}
.wvseg button:hover{border-color:rgba(60,190,235,.35);color:#cfeefa}.wvseg button.on{background:rgba(60,190,235,.75);color:#02060a}
.wvtg{width:3.5rem;height:1.5rem;border:1px solid rgba(60,190,235,.35);position:relative;cursor:pointer;justify-self:start;background:rgba(0,0,0,.3)}
.wvtg:after{content:"";position:absolute;top:.25rem;left:.25rem;width:.85rem;height:.85rem;background:rgba(60,190,235,.35);transition:.2s}.wvtg.on{border-color:var(--hud-green)}.wvtg.on:after{left:2.25rem;background:var(--hud-green)}
.wvhint{font-size:.75rem;opacity:.5;margin:-.25rem 0 .5rem 14rem;letter-spacing:.03em}
.wvft{display:flex;justify-content:space-between;align-items:center;gap:.6rem;padding:.85rem 1.15rem .3rem}.wvft small{flex:1;font-size:.75rem;opacity:.45;transition:.3s}.wvft small.on{opacity:1;color:var(--hud-green)}
.wvbtn{padding:.5rem 1.15rem;border:1px solid ${C};background:rgba(0,0,0,.3);color:${C};font:inherit;font-size:.83rem;letter-spacing:.2em;cursor:pointer}.wvbtn:hover{border-color:var(--hud-amber);color:var(--hud-amber)}
@media (max-width:900px){#wvGear{left:.5rem;top:.5rem;width:2.7rem;height:2.7rem}#wvGear svg{width:1.5rem;height:1.5rem}#wvSet{left:.5rem;top:3.6rem;width:calc(100vw - 1rem);max-width:none}.wvrow{grid-template-columns:9rem 1fr 3.4rem;gap:.6rem}.wvhint{margin-left:9.6rem}}`;
  const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  const seg = (k, opts, lab) => '<div class="wvseg" data-k="' + k + '">' + opts.map((o, i) => '<button data-v="' + o + '">' + (lab ? lab[i] : o) + '</button>').join('') + '</div>';
  const tg = k => '<div class="wvtg" data-k="' + k + '" role="switch" tabindex="0"></div>';
  const row = (l, c, v) => '<div class="wvrow"><label>' + l + '</label>' + c + '<span class="val">' + (v || '') + '</span></div>';
  const hint = t => '<div class="wvhint">' + t + '</div>';
  const gear = document.createElement('div'); gear.id = 'wvGear'; gear.className = 'wvrug'; gear.title = 'Settings: look and power use'; gear.setAttribute('role', 'button'); gear.tabIndex = 0;
  gear.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="3.2"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/><circle cx="12" cy="12" r="6.5"/></svg>';
  const pn = document.createElement('div'); pn.id = 'wvSet'; pn.className = 'wvrug hide';
  pn.innerHTML = '<div class="scr"><div class="wvph"><h1>SYSTEM SETTINGS</h1><small>WEALTHVIEW // CFG</small></div><div class="wvln"></div>' +
    '<div class="wvsec"><h2>DISPLAY</h2>' + row('MAP FRAME RATE', seg('fps', ['60', '30', '10', '1']), 'FPS') + hint('The moving world map is the biggest CPU and GPU cost. 1 = nearly still.') +
    row('GLOW BREATHING', tg('glow')) + row('BLINKING LIGHTS', tg('blink')) + hint('Live dots and unseen bookings. Unseen rows stay red.') +
    row('SPINNING RING', tg('spin')) + row('SCAN LINES', tg('scan')) + '</div>' +
    '<div class="wvsec"><h2>UPDATES</h2>' + row('COINBASE + QUOTES', seg('quick', ['5', '15', '30', '0'], ['5 MIN', '15 MIN', '30 MIN', 'OFF'])) + hint('Automatic quick update. Refresh data (R) still works.') +
    row('WATCHED SHARES', seg('watch', ['1', '5', '0'], ['1 MIN', '5 MIN', 'OFF'])) +
    row('LIVE CONNECTIONS', seg('live', ['live', '30', 'off'], ['LIVE', '30 S', 'OFF'])) + hint('How often the map asks the server for new connections.') +
    row('PAUSE WHEN HIDDEN', tg('hidden')) + hint('Clock, status and updates stop while the tab is hidden; they catch up when you come back.') + '</div>' +
    '<div class="wvln"></div><div class="wvft"><small id="wvsSaved">SAVED IN THIS BROWSER</small><button class="wvbtn" id="wvEco" title="Slow map, no effects, slower updates">ECO</button><button class="wvbtn" id="wvReset" title="Back to the normal look">RESET</button></div></div>';
  function mount() { document.body.append(gear, pn); }
  if (document.body) mount(); else document.addEventListener('DOMContentLoaded', mount);

  function sync() {
    pn.querySelectorAll('.wvseg').forEach(s => s.querySelectorAll('button').forEach(b => b.classList.toggle('on', String(S[s.dataset.k]) === b.dataset.v)));
    pn.querySelectorAll('.wvtg').forEach(t => { const on = !!S[t.dataset.k]; t.classList.toggle('on', on); t.setAttribute('aria-checked', on ? 'true' : 'false'); const v = t.nextElementSibling; if (v) v.textContent = on ? 'ON' : 'OFF'; });
  }
  function flash() { const s = document.getElementById('wvsSaved'); if (!s) return; s.classList.add('on'); clearTimeout(flash.t); flash.t = setTimeout(() => s.classList.remove('on'), 900); }
  const NUM = { fps: 1, quick: 1, watch: 1 };
  function set(o) { Object.assign(S, o); store(); sync(); apply(); flash(); }
  pn.querySelectorAll('.wvseg').forEach(s => s.querySelectorAll('button').forEach(b => b.onclick = () => set({ [s.dataset.k]: NUM[s.dataset.k] ? +b.dataset.v : b.dataset.v })));
  pn.querySelectorAll('.wvtg').forEach(t => { t.onclick = () => set({ [t.dataset.k]: !S[t.dataset.k] }); t.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); t.click(); } }; });
  pn.querySelector('#wvEco').onclick = () => set(Object.assign({}, ECO));
  pn.querySelector('#wvReset').onclick = () => set(Object.assign({}, DEF));
  const open = on => { pn.classList.toggle('hide', !on); gear.classList.toggle('on', on); if (on) requestAnimationFrame(() => rug(pn)); };
  gear.onclick = () => open(pn.classList.contains('hide'));
  gear.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); gear.click(); } };
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && !pn.classList.contains('hide')) open(false); });
  document.addEventListener('mousedown', e => { if (!pn.classList.contains('hide') && !pn.contains(e.target) && !gear.contains(e.target)) open(false); });
  window.addEventListener('resize', () => { rug(gear); if (!pn.classList.contains('hide')) rug(pn); });
  requestAnimationFrame(() => rug(gear));
  sync();
})();
