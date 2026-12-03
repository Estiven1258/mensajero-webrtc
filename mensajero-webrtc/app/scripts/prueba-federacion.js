'use strict';
/**
 * Prueba automática de la Fase 2: dos clientes, uno en cada nodo, misma sala.
 * Verifica: descubrimiento entre nodos, chat reenviado, señalización dirigida (offer/answer/ice)
 * a través de la federación, y limpieza cuando alguien sale.
 * Uso:  node scripts/prueba-federacion.js ws://localhost:3001/ws ws://localhost:3002/ws
 */
const WebSocket = require('ws');
const [urlA = 'ws://localhost:3001/ws', urlB = 'ws://localhost:3002/ws'] = process.argv.slice(2);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function client(url, name) {
  const ws = new WebSocket(url);
  const inbox = [];
  ws.on('message', (d) => inbox.push(JSON.parse(d.toString())));
  const ready = new Promise((res, rej) => { ws.on('open', res); ws.on('error', rej); });
  const send = (o) => ws.send(JSON.stringify(o));
  const wait = async (pred, label, ms = 3000) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) { const m = inbox.find(pred); if (m) return m; await sleep(25); }
    throw new Error(`timeout esperando: ${label}`);
  };
  return { ws, send, wait, ready, name, inbox };
}
let fails = 0;
const check = (ok, label) => { console.log(`${ok ? 'OK ' : 'FALLA'}  ${label}`); if (!ok) fails++; };

(async () => {
  const room = 'prueba-' + Date.now();
  const A = client(urlA, 'ana'); const B = client(urlB, 'beto');
  await Promise.all([A.ready, B.ready]);

  A.send({ type: 'join', room, name: 'ana' });
  const ja = await A.wait((m) => m.type === 'joined', 'A joined');
  check(ja.peers.length === 0, `A entra primero a ${ja.node}, sala vacía`);

  B.send({ type: 'join', room, name: 'beto' });
  const jb = await B.wait((m) => m.type === 'joined', 'B joined');
  check(jb.peers.length === 1 && jb.peers[0].id === ja.id, `B (en ${jb.node}) ve a A (de ${ja.node}) en la lista de la sala`);
  const pj = await A.wait((m) => m.type === 'peer-joined', 'A recibe peer-joined');
  check(pj.peer.id === jb.id, 'A es avisado de que B entró (desde el otro nodo)');

  A.send({ type: 'chat', text: 'hola desde A' });
  const c = await B.wait((m) => m.type === 'chat', 'B recibe chat');
  check(c.text === 'hola desde A' && c.via === ja.node, `chat A->B reenviado por la federación (via=${c.via})`);

  A.send({ type: 'signal', to: jb.id, data: { description: { type: 'offer', sdp: 'v=0 (falso)' } } });
  const s1 = await B.wait((m) => m.type === 'signal', 'B recibe offer');
  check(s1.from === ja.id && s1.data.description.type === 'offer', 'oferta dirigida A->B llega con el origen correcto');
  B.send({ type: 'signal', to: ja.id, data: { description: { type: 'answer', sdp: 'v=0 (falso)' } } });
  const s2 = await A.wait((m) => m.type === 'signal', 'A recibe answer');
  check(s2.from === jb.id && s2.data.description.type === 'answer', 'respuesta dirigida B->A llega');
  B.send({ type: 'signal', to: ja.id, data: { candidate: { candidate: 'candidate:1 1 udp 1 1.2.3.4 5 typ host' } } });
  await A.wait((m) => m.type === 'signal' && m.data.candidate, 'A recibe ICE');
  check(true, 'candidato ICE B->A llega');

  B.send({ type: 'signal', to: 'nodo9-inexistente', data: {} });
  const er = await B.wait((m) => m.type === 'error', 'error peer-not-found');
  check(er.code === 'peer-not-found', 'destino inexistente devuelve error claro');

  B.ws.close();
  const left = await A.wait((m) => m.type === 'peer-left', 'A recibe peer-left');
  check(left.id === jb.id, 'cuando B sale, A recibe peer-left');

  A.ws.close();
  console.log(fails ? `\n${fails} prueba(s) fallaron` : '\nTodas las pruebas pasaron');
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.error('ERROR:', e.message); process.exit(2); });
