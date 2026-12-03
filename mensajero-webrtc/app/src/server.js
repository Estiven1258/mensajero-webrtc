'use strict';
/**
 * Servidor de señalización + archivos estáticos de la interfaz.
 *
 * Cada NODO (contenedor) ejecuta una copia de este servidor. Los navegadores se conectan
 * por WebSocket (/ws) a UN nodo; los dos nodos se conectan entre sí por WebSocket
 * (/federation) usando el NOMBRE del servicio Docker (p. ej. ws://nodo2:3000/federation),
 * nunca una IP escrita en el código. Así, dos usuarios conectados a nodos distintos
 * pueden estar en la misma sala: el nodo reenvía los mensajes de señalización al otro nodo.
 *
 * Protocolo cliente <-> servidor (JSON, campo "type"):
 *   C->S  join   {room, name}            S->C  joined {id, room, node, peers:[{id,name,node}]}
 *   C->S  leave  {}                      S->C  peer-joined {peer}   /  peer-left {id}
 *   C->S  signal {to, data}              S->C  signal {from, fromInfo, data}   (data = {description}|{candidate})
 *   C->S  chat   {text}                  S->C  chat {from, name, text, ts, via}
 *   C->S  rooms  {}                      S->C  rooms {rooms:[{room,count}]}
 *   C->S  ping   {}                      S->C  pong {}
 *   S->C  error  {code, message}
 *
 * Protocolo nodo <-> nodo (JSON, campo "t"):
 *   hello {node, token} | sync {node, members} | joined {member} | left {id}
 *   relay {to, from, fromInfo, data} | chat {room, from, name, text, ts, via}
 */
const http = require('http');
const path = require('path');
const crypto = require('crypto');
const express = require('express');
const { WebSocketServer, WebSocket } = require('ws');

const NODE_ID = process.env.NODE_ID || 'nodo1';
const PORT = Number(process.env.PORT || 3000);
const PEER_ID = process.env.PEER_ID || '';
const PEER_URL = process.env.PEER_URL || '';
const TOKEN = process.env.FEDERATION_TOKEN || 'dev-token';
const MAX_ROOM = Number(process.env.MAX_ROOM || 8);
const ROOM_RE = /^[\w-]{1,32}$/;

const log = (...a) => console.log(new Date().toISOString(), `[${NODE_ID}]`, ...a);

/* ---------------------------------------------------------------- estado */
/** room -> Map(id -> member). member = {id, name, room, node, ws|null} (ws null = miembro remoto) */
const rooms = new Map();
/** ws de cliente -> member local */
const clients = new Map();
/** nodeId remoto -> ws del enlace de federación */
const links = new Map();

const pub = (m) => ({ id: m.id, name: m.name, node: m.node });
const send = (ws, obj) => { if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(obj)); };
const sendFed = (obj) => links.forEach((ws) => send(ws, obj));

function addMember(m) {
  if (!rooms.has(m.room)) rooms.set(m.room, new Map());
  rooms.get(m.room).set(m.id, m);
}
function removeMember(m) {
  const r = rooms.get(m.room);
  if (!r) return;
  r.delete(m.id);
  if (r.size === 0) rooms.delete(m.room);
}
function findMember(room, id) { return rooms.get(room)?.get(id); }
function broadcastLocal(room, obj, exceptId) {
  rooms.get(room)?.forEach((m) => { if (m.ws && m.id !== exceptId) send(m.ws, obj); });
}

/* ------------------------------------------------------ clientes (/ws) */
function onClientMessage(ws, raw) {
  let msg;
  try { msg = JSON.parse(raw); } catch { return send(ws, { type: 'error', code: 'bad-json', message: 'JSON inválido' }); }
  const me = clients.get(ws);

  switch (msg.type) {
    case 'join': {
      if (me) leave(ws);
      const room = String(msg.room || '');
      if (!ROOM_RE.test(room)) return send(ws, { type: 'error', code: 'bad-room', message: 'Sala inválida (letras, números, _ y -, máx. 32)' });
      if ((rooms.get(room)?.size || 0) >= MAX_ROOM) return send(ws, { type: 'error', code: 'room-full', message: `Sala llena (máx. ${MAX_ROOM})` });
      const name = String(msg.name || 'anónimo').trim().slice(0, 24) || 'anónimo';
      const member = { id: `${NODE_ID}-${crypto.randomBytes(4).toString('hex')}`, name, room, node: NODE_ID, ws };
      const peers = [...(rooms.get(room)?.values() || [])].map(pub);
      addMember(member);
      clients.set(ws, member);
      send(ws, { type: 'joined', id: member.id, room, node: NODE_ID, peers });
      broadcastLocal(room, { type: 'peer-joined', peer: pub(member) }, member.id);
      sendFed({ t: 'joined', member: { ...pub(member), room } });
      log(`join ${member.id} (${name}) sala=${room} miembros=${rooms.get(room).size}`);
      break;
    }
    case 'leave': if (me) leave(ws); break;
    case 'signal': {
      if (!me) return send(ws, { type: 'error', code: 'not-joined', message: 'Primero haz join' });
      const target = findMember(me.room, String(msg.to));
      if (!target) return send(ws, { type: 'error', code: 'peer-not-found', message: `No existe ${msg.to} en la sala` });
      if (target.ws) send(target.ws, { type: 'signal', from: me.id, fromInfo: pub(me), data: msg.data });
      else {
        const link = links.get(target.node);
        if (!link) return send(ws, { type: 'error', code: 'link-down', message: `Sin enlace con ${target.node}` });
        send(link, { t: 'relay', to: target.id, from: me.id, fromInfo: pub(me), data: msg.data });
      }
      log(`signal ${me.id} -> ${target.id} (${msg.data?.description?.type || (msg.data?.candidate ? 'ice' : '?')})${target.ws ? '' : ' vía ' + target.node}`);
      break;
    }
    case 'chat': {
      if (!me) return send(ws, { type: 'error', code: 'not-joined', message: 'Primero haz join' });
      const text = String(msg.text || '').slice(0, 2000);
      if (!text) return;
      const out = { type: 'chat', from: me.id, name: me.name, text, ts: Date.now(), via: NODE_ID };
      broadcastLocal(me.room, out, me.id);
      sendFed({ t: 'chat', room: me.room, ...out });
      log(`chat ${me.name}@${NODE_ID} sala=${me.room}: ${text}`);
      break;
    }
    case 'rooms':
      send(ws, { type: 'rooms', rooms: [...rooms].map(([room, m]) => ({ room, count: m.size })) });
      break;
    case 'ping': send(ws, { type: 'pong' }); break;
    default: send(ws, { type: 'error', code: 'unknown-type', message: `Tipo desconocido: ${msg.type}` });
  }
}

function leave(ws) {
  const me = clients.get(ws);
  if (!me) return;
  clients.delete(ws);
  removeMember(me);
  broadcastLocal(me.room, { type: 'peer-left', id: me.id });
  sendFed({ t: 'left', id: me.id });
  log(`leave ${me.id} (${me.name}) sala=${me.room}`);
}

/* ----------------------------------------------- federación (/federation) */
function onFedMessage(ws, state, raw) {
  let m;
  try { m = JSON.parse(raw); } catch { return; }
  if (m.t === 'hello') {
    if (m.token !== TOKEN) { log('federación: token inválido, cierro'); return ws.close(4401, 'token'); }
    state.node = m.node;
    const old = links.get(m.node);
    if (old && old !== ws) old.close(4000, 'duplicado');
    links.set(m.node, ws);
    log(`enlace de federación activo con ${m.node}`);
    send(ws, { t: 'sync', node: NODE_ID, members: localMembers() });
    return;
  }
  if (!state.node) return; // ignorar todo antes del hello
  switch (m.t) {
    case 'sync': {
      // reemplaza lo que sabíamos de ese nodo
      dropRemote(state.node);
      m.members.forEach((x) => addRemote({ ...x, node: state.node }));
      break;
    }
    case 'joined': addRemote({ ...m.member, node: state.node }); break;
    case 'left': {
      for (const [room, members] of rooms) {
        const x = members.get(m.id);
        if (x && !x.ws) { removeMember(x); broadcastLocal(room, { type: 'peer-left', id: x.id }); }
      }
      break;
    }
    case 'relay': {
      for (const members of rooms.values()) {
        const t = members.get(m.to);
        if (t && t.ws) { send(t.ws, { type: 'signal', from: m.from, fromInfo: m.fromInfo, data: m.data }); log(`relay ${m.from} -> ${m.to} (entrante desde ${state.node})`); break; }
      }
      break;
    }
    case 'chat': {
      broadcastLocal(m.room, { type: 'chat', from: m.from, name: m.name, text: m.text, ts: m.ts, via: m.via });
      log(`chat remoto de ${m.name}@${m.via} sala=${m.room}: ${m.text}`);
      break;
    }
  }
}
const localMembers = () => [...clients.values()].map((m) => ({ ...pub(m), room: m.room }));
function addRemote(x) {
  if (!x.id || !ROOM_RE.test(String(x.room))) return;
  const member = { id: x.id, name: x.name, room: x.room, node: x.node, ws: null };
  if (findMember(member.room, member.id)) return;
  addMember(member);
  broadcastLocal(member.room, { type: 'peer-joined', peer: pub(member) });
}
function dropRemote(node) {
  for (const [room, members] of [...rooms]) {
    for (const x of [...members.values()]) {
      if (!x.ws && x.node === node) { removeMember(x); broadcastLocal(room, { type: 'peer-left', id: x.id }); }
    }
  }
}
function onFedClose(state, ws) {
  if (state.node && links.get(state.node) === ws) {
    links.delete(state.node);
    dropRemote(state.node);
    log(`enlace de federación caído con ${state.node}`);
  }
}

/** Solo el nodo con id menor marca; el otro acepta. Evita dos enlaces duplicados. */
function dialPeer() {
  if (!PEER_URL || (PEER_ID && NODE_ID > PEER_ID)) return;
  const connect = () => {
    const ws = new WebSocket(PEER_URL);
    const state = { node: null };
    ws.on('open', () => { log(`conectado a ${PEER_URL}`); send(ws, { t: 'hello', node: NODE_ID, token: TOKEN }); });
    ws.on('message', (d) => onFedMessage(ws, state, d.toString()));
    ws.on('close', () => { onFedClose(state, ws); setTimeout(connect, 2000); });
    ws.on('error', (e) => log(`federación: ${e.code || e.message} (reintento en 2 s)`));
  };
  connect();
}

/* ------------------------------------------------------------- HTTP / WS */
const app = express();
app.disable('x-powered-by');
app.use(express.static(path.join(__dirname, '..', 'public')));
app.get('/health', (_req, res) => res.json({ ok: true, node: NODE_ID, links: [...links.keys()], clients: clients.size }));
app.get('/api/info', (_req, res) => res.json({ node: NODE_ID, maxRoom: MAX_ROOM }));
app.get('/api/ice', (_req, res) => {
  const iceServers = [{ urls: (process.env.STUN_URLS || 'stun:stun.l.google.com:19302').split(',') }];
  if (process.env.TURN_URL) {
    iceServers.push({ urls: process.env.TURN_URL.split(','), username: process.env.TURN_USER, credential: process.env.TURN_PASS });
  }
  res.json({ iceServers });
});

const server = http.createServer(app);
const wssClients = new WebSocketServer({ noServer: true, maxPayload: 256 * 1024 });
const wssFed = new WebSocketServer({ noServer: true, maxPayload: 1024 * 1024 });

server.on('upgrade', (req, socket, head) => {
  const { pathname } = new URL(req.url, 'http://x');
  if (pathname === '/ws') wssClients.handleUpgrade(req, socket, head, (ws) => wssClients.emit('connection', ws));
  else if (pathname === '/federation') wssFed.handleUpgrade(req, socket, head, (ws) => wssFed.emit('connection', ws));
  else socket.destroy();
});

wssClients.on('connection', (ws) => {
  ws.isAlive = true;
  ws.on('pong', () => { ws.isAlive = true; });
  ws.on('message', (d) => onClientMessage(ws, d.toString()));
  ws.on('close', () => leave(ws));
  ws.on('error', () => {});
});
wssFed.on('connection', (ws) => {
  const state = { node: null };
  send(ws, { t: 'hello', node: NODE_ID, token: TOKEN });
  ws.on('message', (d) => onFedMessage(ws, state, d.toString()));
  ws.on('close', () => onFedClose(state, ws));
  ws.on('error', () => {});
});

// Latido: detecta clientes muertos (cable desconectado, navegador congelado).
setInterval(() => {
  wssClients.clients.forEach((ws) => {
    if (!ws.isAlive) return ws.terminate();
    ws.isAlive = false; ws.ping();
  });
}, 30000).unref();

server.listen(PORT, () => { log(`escuchando en :${PORT}${PEER_URL ? ` (peer ${PEER_ID || '?'} en ${PEER_URL})` : ''}`); dialPeer(); });

for (const sig of ['SIGINT', 'SIGTERM']) process.on(sig, () => { log(`${sig}: cerrando`); server.close(); process.exit(0); });
