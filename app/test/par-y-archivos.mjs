// Prueba de integración del cliente WebRTC (peer.js + files.js) contra los dos nodos reales.
// Requisitos: los nodos corriendo en :3001 y :3002 (docker compose up) y `npm install` en app/ (instala @roamhq/wrtc, un WebRTC para Node).
// Ejecutar:  npm run test:webrtc
import wrtc from '@roamhq/wrtc';
import WebSocket from 'ws';
import { webcrypto } from 'node:crypto';

// wrtc antiguo no soporta setLocalDescription() implícito (los navegadores sí): polyfill solo para la prueba.
const _sld = wrtc.RTCPeerConnection.prototype.setLocalDescription;
wrtc.RTCPeerConnection.prototype.setLocalDescription = async function (d) {
  if (d) return _sld.call(this, d);
  const st = this.signalingState;
  const desc = (st === 'have-remote-offer' || st === 'have-local-pranswer') ? await this.createAnswer() : await this.createOffer();
  return _sld.call(this, desc);
};
Object.assign(globalThis, { RTCPeerConnection: wrtc.RTCPeerConnection, MediaStream: wrtc.MediaStream });
if (!globalThis.crypto?.subtle) globalThis.crypto = webcrypto;
const { Peer } = await import('../public/js/peer.js');
const { sendFile, FileReceiver } = await import('../public/js/files.js');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fails = 0; const check = (ok, l) => { console.log(`${ok ? 'OK ' : 'FALLA'}  ${l}`); if (!ok) fails++; };

function user(url, name, room) {
  const u = { name, ws: new WebSocket(url), peers: new Map(), chats: [], files: [], tracks: [], states: [], id: null };
  const sendSig = (to, data) => u.ws.send(JSON.stringify({ type: 'signal', to, data }));
  const mk = (info, initiator) => {
    const rec = { info, receiver: new FileReceiver({
      onDone: (f, blob) => u.files.push({ f, size: blob.size }),
      onError: (f, why) => u.files.push({ err: why }) }) };
    rec.peer = new Peer(info, { myId: u.id, iceServers: [], initiator, sendSignal: (d) => sendSig(info.id, d),
      hooks: { onChat: (_p, m) => u.chats.push(m.text), onTrack: (_p, role) => u.tracks.push(role),
        onState: (p) => u.states.push({ ...p.remote }), onNeedState: (p) => p.sendState({ cam: false, mic: false, screen: false }),
        onFileData: (_p, d) => rec.receiver.handle(d), onFileClosed: () => rec.receiver.channelClosed() } });
    u.peers.set(info.id, rec); return rec;
  };
  u.ready = new Promise((res) => u.ws.on('open', () => { u.ws.send(JSON.stringify({ type: 'join', room, name })); res(); }));
  u.ws.on('message', (d) => {
    const m = JSON.parse(d.toString());
    if (m.type === 'joined') { u.id = m.id; m.peers.forEach((p) => { if (u.id > p.id) mk(p, true); else u.peers.set(p.id, { info: p, peer: null }); }); }
    else if (m.type === 'peer-joined') { if (u.id > m.peer.id) mk(m.peer, true); else u.peers.set(m.peer.id, { info: m.peer, peer: null }); }
    else if (m.type === 'signal') { let r = u.peers.get(m.from); if (!r) r = { info: m.fromInfo, peer: null }; if (!r.peer) r = mk(r.info, false); r.peer.handleSignal(m.data); }
  });
  return u;
}

const room = 'p-' + Date.now();
const A = user('ws://127.0.0.1:3001/ws', 'ana', room); await A.ready; await sleep(300);
const B = user('ws://127.0.0.1:3002/ws', 'beto', room); await B.ready;
const ra = () => [...A.peers.values()][0]?.peer; const rb = () => [...B.peers.values()][0]?.peer;
for (let i = 0; i < 100 && !(ra()?.connected && rb()?.connected); i++) await sleep(100);
check(ra()?.connected && rb()?.connected, 'A (nodo1) y B (nodo2) conectados por WebRTC y con DataChannel de chat abierto');
check(ra().pc.getTransceivers().filter((t) => t.mid !== null).length === 3 && rb().pc.getTransceivers().filter((t) => t.mid !== null).length === 3, 'ambos lados tienen exactamente 3 transceivers (audio, cámara, pantalla), sin duplicados');
check(ra().fileDc.readyState === 'open' && rb().fileDc.readyState === 'open', 'canal de archivos abierto en ambos');

ra().sendChat('hola Beto'); rb().sendChat('hola Ana'); await sleep(300);
check(B.chats.includes('hola Beto') && A.chats.includes('hola Ana'), 'chat bidireccional por DataChannel');

// Medios: pista de video sintética en cámara de A y de pantalla de B
const { RTCVideoSource } = wrtc.nonstandard;
const srcA = new RTCVideoSource(), srcB = new RTCVideoSource();
const W = 320, H = 240; const frame = { width: W, height: H, data: new Uint8ClampedArray(1.5 * W * H) };
const pump = setInterval(() => { srcA.onFrame(frame); srcB.onFrame(frame); }, 100);
ra().setTracks({ cam: srcA.createTrack() }); rb().setTracks({ screen: srcB.createTrack() });
await sleep(1500);
const sA = ra().tCam.sender.track, sB = rb().tScreen.sender.track;
check(!!sA && !!sB, 'replaceTrack aplicado sin renegociar (cámara en A, pantalla en B)');
check(ra().pc.signalingState === 'stable' && rb().pc.signalingState === 'stable', 'signalingState estable tras replaceTrack (sin renegociación)');
check(B.tracks.includes('cam') && A.tracks.includes('screen'), `roles de pista correctos en el receptor (B vio: ${[...new Set(B.tracks)]}, A vio: ${[...new Set(A.tracks)]})`);
const stats = await rb().pc.getStats(); let rxFrames = 0; stats.forEach((s) => { if (s.type === 'inbound-rtp' && s.kind === 'video') rxFrames += s.framesDecoded || s.framesReceived || 0; });
check(rxFrames > 0, `B decodificó ${rxFrames} cuadros de video recibidos de A`);
clearInterval(pump);

// Archivo de 25 MB con contrapresión + verificación SHA-256
const big = new Uint8Array(25 * 1024 * 1024); for (let i = 0; i < big.length; i += 4099) big[i] = (i / 4099) & 255;
const file = new File([big], 'prueba25MB.bin', { type: 'application/octet-stream' });
let last = 0; const t0 = Date.now();
await sendFile(ra(), file, (p) => { last = p; if (Math.round(p*100)%20===0) console.log("  progreso", Math.round(p*100)+"%", ((Date.now()-t0)/1000).toFixed(1)+"s"); });
for (let i = 0; i < 100 && !B.files.length; i++) await sleep(100);
const got = B.files[0];
check(last === 1 && got && !got.err && got.size === file.size, `archivo de 25 MB recibido íntegro (SHA-256 verificado) en ${((Date.now() - t0) / 1000).toFixed(1)} s${got?.err ? ' ERROR:' + got.err : ''}`);

// Interrupción: B se desconecta a mitad de envío
const file2 = new File([new Uint8Array(40 * 1024 * 1024)], 'grande.bin');
const p2 = sendFile(ra(), file2, () => {}).then(() => 'completó', (e) => 'error: ' + e.message);
await sleep(150); B.ws.close(); rb().close();
const r2 = await Promise.race([p2, sleep(8000).then(() => 'TIMEOUT')]);
check(r2.startsWith('error'), `envío interrumpido se reporta como error (${r2})`);

A.ws.close(); process.exit(fails ? 1 : 0);
