// Malla de 4 participantes (2 por nodo, entrando a la vez), salida de uno y prueba de glare (ofertas simultáneas).
// Ejecutar:  npm run test:webrtc
import wrtc from '@roamhq/wrtc';
import WebSocket from 'ws';
const _sld = wrtc.RTCPeerConnection.prototype.setLocalDescription;
wrtc.RTCPeerConnection.prototype.setLocalDescription = async function (d) {
  if (d) return _sld.call(this, d);
  const st = this.signalingState;
  return _sld.call(this, (st === 'have-remote-offer' || st === 'have-local-pranswer') ? await this.createAnswer() : await this.createOffer());
};
Object.assign(globalThis, { RTCPeerConnection: wrtc.RTCPeerConnection, MediaStream: wrtc.MediaStream });
const { Peer } = await import('../public/js/peer.js');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fails = 0; const check = (ok, l) => { console.log(`${ok ? 'OK ' : 'FALLA'}  ${l}`); if (!ok) fails++; };

/* 1) Malla de 4 participantes repartidos en los dos nodos */
function user(url, name, room) {
  const u = { name, ws: new WebSocket(url), peers: new Map(), chats: [], id: null };
  const mk = (info, initiator) => {
    const rec = { info };
    rec.peer = new Peer(info, { myId: u.id, iceServers: [], initiator, sendSignal: (d) => u.ws.send(JSON.stringify({ type: 'signal', to: info.id, data: d })),
      hooks: { onChat: (_p, m) => u.chats.push(`${info.name}:${m.text}`) } });
    u.peers.set(info.id, rec); return rec;
  };
  u.ready = new Promise((res) => u.ws.on('open', () => { u.ws.send(JSON.stringify({ type: 'join', room, name })); res(); }));
  u.ws.on('message', (d) => {
    const m = JSON.parse(d.toString());
    if (m.type === 'joined') { u.id = m.id; m.peers.forEach((p) => { if (u.id > p.id) mk(p, true); else u.peers.set(p.id, { info: p, peer: null }); }); }
    else if (m.type === 'peer-joined') { if (u.id > m.peer.id) mk(m.peer, true); else u.peers.set(m.peer.id, { info: m.peer, peer: null }); }
    else if (m.type === 'peer-left') { u.peers.get(m.id)?.peer?.close(); u.peers.delete(m.id); }
    else if (m.type === 'signal') { let r = u.peers.get(m.from); if (!r) r = { info: m.fromInfo, peer: null }; if (!r.peer) r = mk(r.info, false); r.peer.handleSignal(m.data); }
  });
  return u;
}
const room = 'mesh-' + Date.now();
const us = [user('ws://127.0.0.1:3001/ws', 'u1', room), user('ws://127.0.0.1:3002/ws', 'u2', room), user('ws://127.0.0.1:3001/ws', 'u3', room), user('ws://127.0.0.1:3002/ws', 'u4', room)];
await Promise.all(us.map((u) => u.ready)); // los 4 entran a la vez, repartidos en los dos nodos
for (let i = 0; i < 150; i++) { if (us.every((u) => u.peers.size === 3 && [...u.peers.values()].every((r) => r.peer?.connected))) break; await sleep(100); }
const conn = us.map((u) => [...u.peers.values()].filter((r) => r.peer?.connected).length);
check(conn.every((c) => c === 3), `malla completa: cada uno de los 4 participantes conectado con los otros 3 (${conn}) → 6 conexiones`);
us[0].peers.forEach((r) => r.peer.sendChat('hola a todos')); await sleep(400);
check(us.slice(1).every((u) => u.chats.some((c) => c.endsWith('hola a todos'))), 'el mensaje de u1 llegó a u2, u3 y u4 por DataChannel');
const left = us[3]; left.ws.close(); await sleep(600);
check(us.slice(0, 3).every((u) => u.peers.size === 2 && [...u.peers.values()].every((r) => r.peer.connected)), 'cuando u4 sale, los otros 3 siguen conectados entre sí');
us.forEach((u) => u.ws.close());

/* 2) Glare: AMBOS lados inician a la vez (peor caso) y perfect negotiation lo resuelve */
const q = { a: [], b: [] }; let A, B;
const hooks = {};
A = new Peer({ id: 'b', name: 'B' }, { myId: 'a', iceServers: [], initiator: true, hooks, sendSignal: (d) => setTimeout(() => B.handleSignal(d), 5) });
B = new Peer({ id: 'a', name: 'A' }, { myId: 'b', iceServers: [], initiator: true, hooks, sendSignal: (d) => setTimeout(() => A.handleSignal(d), 5) });
for (let i = 0; i < 100 && !(A.connected && B.connected); i++) await sleep(100);
check(A.connected && B.connected, `glare (ofertas simultáneas): ambos conectan (A polite=${A.polite}, B polite=${B.polite})`);
// La apertura del DataChannel puede adelantarse unos milisegundos al evento
// final de señalización. Espera a que ambas descripciones terminen de asentarse.
for (let i = 0; i < 100 && (A.pc.signalingState !== 'stable' || B.pc.signalingState !== 'stable'); i++) await sleep(20);
check(A.pc.signalingState === 'stable' && B.pc.signalingState === 'stable', 'ambos en signalingState estable tras resolver el glare');
A.close(); B.close();
process.exit(fails ? 1 : 0);
