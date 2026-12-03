// Orquestación de la interfaz: sala, participantes, llamada, pantalla compartida, chat y archivos.
import { Signaling } from './signaling.js';
import { Peer } from './peer.js';
import { FileReceiver, sendFile, MAX_FILE_MB } from './files.js';

const $ = (id) => document.getElementById(id);
const sig = new Signaling();

const S = {
  me: null,            // {id, name, room, node}
  iceServers: [],
  peers: new Map(),    // id -> {info, peer, receiver, status}
  local: { stream: null, audio: null, cam: null, screen: null, micOn: false, camOn: false, sharing: false },
  sharer: null,        // id de quien comparte pantalla (o 'me')
};

/* ------------------------------------------------------------ utilidades UI */
function toast(text, kind = '') {
  const el = document.createElement('div');
  el.className = `toast ${kind}`; el.textContent = text;
  $('toasts').append(el);
  setTimeout(() => el.remove(), kind === 'error' ? 8000 : 4500);
}
const fmtSize = (n) => (n >= 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`);
const hhmm = (ts = Date.now()) => new Date(ts).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
function setSig(text, cls) { const p = $('sigState'); p.textContent = text; p.className = `pill ${cls}`; }
function logLine(html, cls = '') { const d = document.createElement('div'); d.className = `msg ${cls}`; if (html) d.append(html); $('chatlog').append(d); $('chatlog').scrollTop = 1e9; return d; }
function sys(text) { logLine(document.createTextNode(text), 'sys'); }
function chatMsg(name, text, ts, me = false, via = '') {
  const d = logLine(null, me ? 'me' : '');
  const w = document.createElement('span'); w.className = 'who'; w.textContent = name;
  const t = document.createElement('span'); t.className = 't'; t.textContent = hhmm(ts) + via;
  d.append(w, t, document.createElement('br'), document.createTextNode(text));
}

/* ------------------------------------------------------------ arranque */
async function init() {
  if (!window.isSecureContext) $('secureWarn').hidden = false;
  const info = await (await fetch('/api/info')).json();
  $('nodeLabel').textContent = info.node;
  S.iceServers = (await (await fetch('/api/ice')).json()).iceServers;
  $('name').value = localStorage.getItem('name') || '';
}
init().catch((e) => toast(`No se pudo contactar al nodo: ${e.message}`, 'error'));

$('joinForm').addEventListener('submit', async (ev) => {
  ev.preventDefault();
  const name = $('name').value.trim(); const room = $('room').value.trim();
  try { localStorage.setItem('name', name); } catch {}
  try {
    await sig.connect();
    sig.join(room, name);
  } catch (e) { toast(e.message, 'error'); }
});

/* ------------------------------------------------------------ eventos de señalización */
sig.on('open', () => setSig('señalización OK', 'on'));
sig.on('close', () => {
  setSig('sin conexión', 'off');
  if (S.me) toast('Se perdió la conexión con el servidor de señalización. Las llamadas activas siguen, pero nadie nuevo podrá unirse. Recarga la página.', 'error');
});
sig.on('error', (m) => toast(m.message || m.code, 'error'));

sig.on('joined', (m) => {
  S.me = { id: m.id, name: $('name').value.trim(), room: m.room, node: m.node };
  $('join').hidden = true; $('room-view').hidden = false;
  $('nodeLabel').textContent = m.node;
  sys(`Entraste a la sala "${m.room}" desde ${m.node} como ${S.me.name}.`);
  // Cada par de participantes abre UNA conexión. Regla determinista: inicia (crea la oferta) el de id MAYOR.
  // Así no hay bloqueo aunque dos personas entren a la vez desde nodos distintos.
  m.peers.forEach((p) => addPeer(p));
  if (!m.peers.length) sys('Eres el primero. Espera a que alguien entre.');
  layout(); renderPeers();
});
sig.on('peer-joined', ({ peer }) => { addPeer(peer); sys(`${peer.name} (${peer.node}) entró a la sala.`); });
sig.on('peer-left', ({ id }) => removePeer(id, 'salió de la sala'));
sig.on('signal', ({ from, fromInfo, data }) => {
  let rec = S.peers.get(from);
  if (!rec && fromInfo) { addPeer(fromInfo); rec = S.peers.get(from); } // señal que llegó antes que el aviso de entrada
  if (!rec) return;
  if (!rec.peer) createPeer(rec, false); // extremo pasivo: la conexión se crea al llegar la primera oferta
  rec.peer.handleSignal(data);
});
sig.on('chat', (m) => chatMsg(m.name, m.text, m.ts, false, ` · vía servidor ${m.via}`)); // mensajes enviados desde consola

/* ------------------------------------------------------------ participantes */
function addPeer(info) {
  if (S.peers.has(info.id)) return;
  const initiator = S.me.id > info.id; // el de id mayor inicia
  const rec = { info, peer: null, receiver: null, status: 'conectando' };
  S.peers.set(info.id, rec);
  ensureTile(`cam:${info.id}`, info.name);
  if (initiator) createPeer(rec, true);
  applyLimits(); layout(); renderPeers();
}

function createPeer(rec, initiator) {
  rec.receiver = new FileReceiver({
    onStart: (f) => { f.row = transferRow(`⬇ ${f.name} (${fmtSize(f.size)}) de ${rec.info.name}`); },
    onProgress: (f, p) => { f.row.bar.value = p; },
    onDone: (f, blob) => { f.row.bar.value = 1; f.row.root.classList.add('ok'); f.row.text.textContent = `✔ Recibido ${f.name} (integridad verificada)`; showReceived(rec.info.name, f, blob); },
    onError: (f, why) => { if (f.row) { f.row.root.classList.add('err'); f.row.text.textContent = `✖ ${f.name}: ${why}`; } toast(`Archivo "${f.name}": ${why}`, 'error'); },
  });
  rec.peer = new Peer(rec.info, {
    myId: S.me.id, iceServers: S.iceServers, initiator,
    sendSignal: (data) => sig.signal(rec.info.id, data),
    hooks: {
      onTrack: () => refreshTiles(rec),
      onState: () => { refreshTiles(rec); arbitrateSharing(rec); },
      onChat: (_p, m) => chatMsg(rec.info.name, m.text, m.ts),
      onChannel: () => { updateStatus(rec); },
      onConnection: (_p, st) => { updateStatus(rec); if (st === 'failed') toast(`Falló la conexión con ${rec.info.name}`, 'error'); },
      onNeedState: (p) => p.sendState(localState()),
      onFileData: (_p, data) => rec.receiver.handle(data),
      onFileClosed: () => { rec.receiver.channelClosed(); updateStatus(rec); },
    },
  });
  rec.peer.setTracks({ audio: S.local.audio, cam: S.local.cam, screen: S.local.screen });
  applyLimits();
}

function updateStatus(rec) {
  const p = rec.peer;
  const st = !p ? 'conectando' : p.connected ? 'conectado' : (['disconnected', 'failed', 'closed'].includes(p.pc.connectionState) ? 'desconectado' : 'conectando');
  if (rec.status === 'conectado' && st === 'desconectado') toast(`${rec.info.name} perdió la conexión`, 'error');
  rec.status = st; renderPeers();
}

function removePeer(id, why) {
  const rec = S.peers.get(id); if (!rec) return;
  rec.peer?.close(); rec.receiver?.channelClosed();
  S.peers.delete(id);
  removeTile(`cam:${id}`); removeTile(`screen:${id}`);
  if (S.sharer === id) { S.sharer = null; updateBanner(); }
  sys(`${rec.info.name} ${why}.`); toast(`${rec.info.name} ${why}`);
  applyLimits(); layout(); renderPeers();
}

function renderPeers() {
  const ul = $('peers'); ul.replaceChildren();
  const add = (name, node, status, me) => {
    const li = document.createElement('li');
    const left = document.createElement('span'); left.textContent = me ? `${name} (tú)` : name;
    const n = document.createElement('span'); n.className = 'node'; n.textContent = ` ${node}`; left.append(n);
    const pill = document.createElement('span'); pill.className = `pill ${status === 'conectado' ? 'on' : status === 'desconectado' ? 'off' : 'wait'}`; pill.textContent = status;
    li.append(left, pill); ul.append(li);
  };
  add(S.me.name, S.me.node, 'conectado', true);
  S.peers.forEach((r) => add(r.info.name, r.info.node, r.status));
  const sel = $('dest'); const prev = sel.value; sel.replaceChildren();
  const all = new Option('Todos los conectados', '*'); sel.add(all);
  S.peers.forEach((r, id) => sel.add(new Option(r.info.name, id)));
  if ([...sel.options].some((o) => o.value === prev)) sel.value = prev;
}

/* ------------------------------------------------------------ cuadrícula de video */
function ensureTile(key, label, { local = false, screen = false } = {}) {
  let t = $('grid').querySelector(`[data-key="${CSS.escape(key)}"]`);
  if (t) return t;
  t = document.createElement('div'); t.className = `tile${screen ? ' screen' : ''}`; t.dataset.key = key;
  const v = document.createElement('video'); v.autoplay = true; v.playsInline = true; v.muted = local;
  const off = document.createElement('div'); off.className = 'off'; off.textContent = screen ? '' : 'Sin cámara';
  const lb = document.createElement('div'); lb.className = 'label'; lb.textContent = label;
  t.append(v, off, lb); $('grid').append(t);
  return t;
}
function removeTile(key) { $('grid').querySelector(`[data-key="${CSS.escape(key)}"]`)?.remove(); layout(); }
function layout() {
  const tiles = $('grid').querySelectorAll('.tile:not(.screen)').length;
  $('grid').style.setProperty('--cols', Math.max(1, Math.ceil(Math.sqrt($('stage').classList.contains('presenting') ? tiles + 1 : tiles))));
  $('stage').classList.toggle('presenting', !!$('grid').querySelector('.tile.screen'));
}
function refreshTiles(rec) {
  const id = rec.info.id; const p = rec.peer;
  const cam = ensureTile(`cam:${id}`, rec.info.name);
  const v = cam.querySelector('video');
  if (v.srcObject !== p.camStream) { v.srcObject = p.camStream; v.play().catch(() => {}); }
  cam.classList.toggle('hascam', p.remote.cam);
  cam.querySelector('.label').textContent = rec.info.name + (p.remote.mic ? '' : ' 🔇');
  if (p.remote.screen) {
    const s = ensureTile(`screen:${id}`, `Pantalla de ${rec.info.name}`, { screen: true });
    const sv = s.querySelector('video');
    if (sv.srcObject !== p.screenStream) { sv.srcObject = p.screenStream; sv.play().catch(() => {}); }
  } else removeTile(`screen:${id}`);
  layout();
}

/* ------------------------------------------------------------ llamada local */
const localState = () => ({ cam: S.local.camOn, mic: S.local.micOn, screen: S.local.sharing });
function broadcastState() { S.peers.forEach((r) => r.peer?.sendState(localState())); }

async function getMedia() {
  const video = { width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 24 } };
  const audio = { echoCancellation: true, noiseSuppression: true };
  try { return await navigator.mediaDevices.getUserMedia({ audio, video }); }
  catch (e) {
    if (e.name === 'NotAllowedError' || e.name === 'SecurityError') throw e;
    // sin cámara (o sin micrófono): se intenta con lo que haya
    try { return await navigator.mediaDevices.getUserMedia({ audio }); } catch {}
    try { return await navigator.mediaDevices.getUserMedia({ video }); } catch {}
    throw e;
  }
}

$('btnCall').addEventListener('click', async () => {
  if (!navigator.mediaDevices?.getUserMedia) return toast('Este contexto no permite cámara/micrófono. Usa HTTPS o localhost.', 'error');
  try {
    const stream = await getMedia();
    S.local.stream = stream;
    S.local.audio = stream.getAudioTracks()[0] || null;
    S.local.cam = stream.getVideoTracks()[0] || null;
    S.local.micOn = !!S.local.audio; S.local.camOn = !!S.local.cam;
    const t = ensureTile('cam:me', `${S.me.name} (tú)`, { local: true });
    const v = t.querySelector('video'); v.srcObject = stream; t.classList.toggle('hascam', S.local.camOn);
    S.peers.forEach((r) => r.peer?.setTracks({ audio: S.local.audio, cam: S.local.cam }));
    setCallButtons(true); updateMediaButtons(); broadcastState(); layout();
    if (!S.local.cam) toast('No se detectó cámara: la llamada será solo con audio.');
  } catch (e) {
    const msg = e.name === 'NotAllowedError' ? 'Permiso de cámara/micrófono denegado. Actívalo en el candado de la barra de direcciones y vuelve a intentar.'
      : e.name === 'NotFoundError' ? 'No se encontró ninguna cámara ni micrófono.'
      : e.name === 'NotReadableError' ? 'La cámara/micrófono está siendo usada por otra aplicación.'
      : `No se pudo iniciar la llamada: ${e.message}`;
    toast(msg, 'error'); sys(msg);
  }
});

function hangup() {
  stopShare(false);
  S.local.stream?.getTracks().forEach((t) => t.stop());
  S.local.stream = S.local.audio = S.local.cam = null; S.local.micOn = S.local.camOn = false;
  S.peers.forEach((r) => r.peer?.setTracks({ audio: null, cam: null }));
  removeTile('cam:me'); setCallButtons(false); broadcastState(); layout();
}
$('btnHang').addEventListener('click', hangup);

function setCallButtons(inCall) {
  $('btnCall').disabled = inCall; $('btnHang').disabled = !inCall;
  $('btnMic').disabled = !inCall || !S.local.audio; $('btnCam').disabled = !inCall || !S.local.cam; $('btnShare').disabled = !inCall;
}
function updateMediaButtons() {
  $('btnMic').textContent = S.local.micOn ? '🎤 Silenciar' : '🔇 Activar micrófono';
  $('btnCam').textContent = S.local.camOn ? '📷 Apagar cámara' : '📷 Encender cámara';
  $('btnShare').textContent = S.local.sharing ? '⏹ Dejar de compartir' : '🖥 Compartir pantalla';
  document.querySelector('[data-key="cam:me"]')?.classList.toggle('hascam', S.local.camOn);
}
$('btnMic').addEventListener('click', () => { S.local.micOn = !S.local.micOn; S.local.audio.enabled = S.local.micOn; updateMediaButtons(); broadcastState(); });
$('btnCam').addEventListener('click', () => { S.local.camOn = !S.local.camOn; S.local.cam.enabled = S.local.camOn; updateMediaButtons(); broadcastState(); });

/* ------------------------------------------------------------ pantalla compartida */
$('btnShare').addEventListener('click', () => (S.local.sharing ? stopShare(true) : startShare()));

async function startShare() {
  if (S.sharer && S.sharer !== 'me') return toast(`${S.peers.get(S.sharer)?.info.name || 'Alguien'} ya está compartiendo. Espera a que termine.`, 'error');
  try {
    const ds = await navigator.mediaDevices.getDisplayMedia({ video: { frameRate: { ideal: 15 } }, audio: false });
    if (S.sharer && S.sharer !== 'me') { ds.getTracks().forEach((t) => t.stop()); return toast('Otra persona empezó a compartir antes que tú.', 'error'); }
    const track = ds.getVideoTracks()[0];
    track.contentHint = 'detail';
    track.addEventListener('ended', () => stopShare(true)); // el usuario pulsó "Dejar de compartir" en la barra del navegador
    S.local.screen = track; S.local.sharing = true; S.sharer = 'me';
    S.peers.forEach((r) => r.peer?.setTracks({ screen: track }));
    updateMediaButtons(); updateBanner(); broadcastState(); applyLimits();
  } catch (e) {
    toast(e.name === 'NotAllowedError' ? 'No se concedió permiso para compartir la pantalla.' : `No se pudo compartir la pantalla: ${e.message}`, 'error');
  }
}
function stopShare(notify) {
  if (!S.local.sharing) return;
  S.local.screen?.stop(); S.local.screen = null; S.local.sharing = false;
  if (S.sharer === 'me') S.sharer = null;
  S.peers.forEach((r) => r.peer?.setTracks({ screen: null }));
  updateMediaButtons(); updateBanner(); if (notify) broadcastState();
}
/** Regla de conflicto: gana el primero que anuncia; si dos empiezan a la vez, gana el id menor. */
function arbitrateSharing(rec) {
  const id = rec.info.id;
  if (rec.peer.remote.screen) {
    if (S.local.sharing && id < S.me.id) { stopShare(true); toast(`${rec.info.name} empezó a compartir al mismo tiempo; se detuvo tu pantalla.`); }
    if (!S.local.sharing) S.sharer = id;
  } else if (S.sharer === id) S.sharer = null;
  updateBanner();
}
function updateBanner() {
  const b = $('banner');
  if (S.sharer === 'me') { b.hidden = false; b.textContent = '🖥 Estás compartiendo tu pantalla con la sala.'; }
  else if (S.sharer) { b.hidden = false; b.textContent = `🖥 ${S.peers.get(S.sharer)?.info.name || 'Alguien'} está compartiendo su pantalla.`; }
  else b.hidden = true;
}

/* ------------------------------------------------------------ control de ancho de banda (malla) */
function applyLimits() {
  const n = S.peers.size + 1; // participantes totales
  const limits = n <= 2 ? { cam: { maxBitrate: 1_500_000, scale: 1 }, screen: { maxBitrate: 2_500_000, scale: 1 } }
    : n === 3 ? { cam: { maxBitrate: 800_000, scale: 1 }, screen: { maxBitrate: 1_500_000, scale: 1 } }
    : n === 4 ? { cam: { maxBitrate: 500_000, scale: 1.5 }, screen: { maxBitrate: 1_200_000, scale: 1 } }
    : { cam: { maxBitrate: 300_000, scale: 2 }, screen: { maxBitrate: 800_000, scale: 1.5 } };
  S.peers.forEach((r) => r.peer?.setLimits(limits));
}

/* ------------------------------------------------------------ chat */
$('chatForm').addEventListener('submit', (ev) => {
  ev.preventDefault();
  const text = $('chatInput').value.trim(); if (!text) return;
  let sent = 0;
  S.peers.forEach((r) => { if (r.peer?.sendChat(text)) sent++; });
  if (!sent) return toast('Nadie está conectado todavía: el mensaje no se envió.', 'error');
  chatMsg(`${S.me.name} (tú)`, text, Date.now(), true); $('chatInput').value = '';
});

/* ------------------------------------------------------------ archivos */
function transferRow(label) {
  const root = document.createElement('div'); root.className = 'tr';
  const text = document.createElement('div'); text.textContent = label;
  const bar = document.createElement('progress'); bar.max = 1; bar.value = 0;
  root.append(text, bar); $('transfers').prepend(root);
  return { root, text, bar };
}
function showReceived(from, f, blob) {
  const url = URL.createObjectURL(blob);
  const d = logLine(null);
  const head = document.createElement('div'); head.textContent = `📎 ${from} te envió ${f.name} (${fmtSize(f.size)}) `;
  const a = document.createElement('a'); a.href = url; a.download = f.name; a.textContent = 'Descargar'; a.style.color = 'var(--accent)'; head.append(a);
  d.append(head);
  const kind = (f.mime || '').split('/')[0];
  if (kind === 'image') { const i = document.createElement('img'); i.src = url; d.append(i); }
  else if (kind === 'audio') { const au = document.createElement('audio'); au.controls = true; au.src = url; d.append(au); }
  else if (kind === 'video') { const vi = document.createElement('video'); vi.controls = true; vi.src = url; d.append(vi); }
}

$('btnSendFile').addEventListener('click', async () => {
  const file = $('file').files[0];
  if (!file) return toast('Elige un archivo primero.', 'error');
  if (file.size > MAX_FILE_MB * 1048576) return toast(`El archivo supera ${MAX_FILE_MB} MB.`, 'error');
  const dest = $('dest').value;
  const targets = [...S.peers.values()].filter((r) => (dest === '*' ? true : r.info.id === dest) && r.peer?.fileDc.readyState === 'open');
  if (!targets.length) return toast('No hay un destinatario conectado.', 'error');
  for (const r of targets) {
    const row = transferRow(`⬆ ${file.name} (${fmtSize(file.size)}) → ${r.info.name}`);
    sendFile(r.peer, file, (p) => { row.bar.value = p; })
      .then(() => { row.root.classList.add('ok'); row.text.textContent = `✔ Enviado ${file.name} a ${r.info.name}`; })
      .catch((e) => { row.root.classList.add('err'); row.text.textContent = `✖ ${file.name} → ${r.info.name}: ${e.message}`; toast(e.message, 'error'); });
  }
});

/* ------------------------------------------------------------ salir */
function leaveRoom() {
  hangup();
  [...S.peers.keys()].forEach((id) => { const r = S.peers.get(id); r.peer?.close(); });
  sig.leave(); sig.close(); location.reload();
}
$('btnLeave').addEventListener('click', leaveRoom);
window.addEventListener('beforeunload', () => sig.leave());
