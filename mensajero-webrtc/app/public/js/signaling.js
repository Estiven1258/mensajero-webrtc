// Canal de señalización: envuelve el WebSocket hacia el nodo al que está conectado el navegador.
// Solo transporta JSON de control (join, signal, peer-joined...). Los medios y archivos NO pasan por aquí.
export class Signaling {
  constructor() { this.ws = null; this.handlers = {}; }

  on(type, fn) { (this.handlers[type] ||= []).push(fn); return this; }
  emit(type, payload) { (this.handlers[type] || []).forEach((fn) => fn(payload)); }

  connect() {
    return new Promise((resolve, reject) => {
      const proto = location.protocol === 'https:' ? 'wss' : 'ws';
      const ws = new WebSocket(`${proto}://${location.host}/ws`);
      this.ws = ws;
      ws.onopen = () => { this.emit('open'); resolve(); this.timer = setInterval(() => this.send({ type: 'ping' }), 25000); };
      ws.onerror = () => reject(new Error('No se pudo abrir el WebSocket de señalización'));
      ws.onclose = () => { clearInterval(this.timer); this.emit('close'); };
      ws.onmessage = (ev) => {
        let msg; try { msg = JSON.parse(ev.data); } catch { return; }
        this.emit(msg.type, msg);
      };
    });
  }

  send(obj) { if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(obj)); }
  join(room, name) { this.send({ type: 'join', room, name }); }
  leave() { this.send({ type: 'leave' }); }
  /** Mensaje dirigido a UN participante (oferta, respuesta o candidato ICE). */
  signal(to, data) { this.send({ type: 'signal', to, data }); }
  close() { this.ws?.close(); }
}
