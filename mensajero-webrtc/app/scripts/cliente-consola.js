'use strict';
/**
 * Cliente de consola para la Fase 2 (sin interfaz gráfica).
 * Uso:  node scripts/cliente-consola.js ws://localhost:3001/ws ana sala1
 * Luego escribe texto + Enter para chatear. Comandos:  /rooms   /salir
 * (Alternativa equivalente con wscat:  npx wscat -c ws://localhost:3001/ws )
 */
const readline = require('readline');
const WebSocket = require('ws');

const [url = 'ws://localhost:3001/ws', name = 'consola', room = 'sala1'] = process.argv.slice(2);
const ws = new WebSocket(url);
const rl = readline.createInterface({ input: process.stdin, output: process.stdout, prompt: `${name}> ` });

ws.on('open', () => { ws.send(JSON.stringify({ type: 'join', room, name })); rl.prompt(); });
ws.on('message', (d) => {
  const m = JSON.parse(d.toString());
  readline.clearLine(process.stdout, 0); readline.cursorTo(process.stdout, 0);
  if (m.type === 'chat') console.log(`[${m.name}@${m.via}] ${m.text}`);
  else console.log('«', JSON.stringify(m));
  rl.prompt(true);
});
ws.on('close', () => { console.log('conexión cerrada'); process.exit(0); });
ws.on('error', (e) => { console.error('error:', e.message); process.exit(1); });

rl.on('line', (line) => {
  const t = line.trim();
  if (t === '/salir') { ws.close(); return; }
  if (t === '/rooms') ws.send(JSON.stringify({ type: 'rooms' }));
  else if (t) ws.send(JSON.stringify({ type: 'chat', text: t }));
  rl.prompt();
});
