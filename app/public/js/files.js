// Transferencia de archivos por RTCDataChannel (canal confiable y ordenado "files").
// Protocolo sobre el canal:
//   texto JSON {t:'file-start', id, name, size, mime, sha256}
//   N tramas binarias (fragmentos de 16 KiB) en orden
//   texto JSON {t:'file-end', id}   |  {t:'file-cancel', id}
// El receptor ensambla, compara tamaño y SHA-256 y solo entonces ofrece el archivo.

const CHUNK = 16 * 1024;          // 16 KiB: tamaño interoperable entre navegadores
const READ_BLOCK = 1024 * 1024;   // se lee el archivo de a 1 MiB para no pedir un slice por fragmento
const HIGH_WATER = 1024 * 1024;   // si el búfer de salida pasa de 1 MiB, se pausa el envío
const LOW_WATER = 256 * 1024;     // y se reanuda cuando baja de 256 KiB (evento bufferedamountlow)
export const MAX_FILE_MB = 200;   // el receptor guarda el archivo en memoria hasta terminar

export async function sha256Hex(buffer) {
  const digest = await crypto.subtle.digest('SHA-256', buffer);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

// Espera a que el búfer de salida baje del umbral. Usa el evento 'bufferedamountlow' y, como respaldo,
// un sondeo cada 50 ms (algunos navegadores/entornos pueden perder el evento).
function waitForLow(dc) {
  return new Promise((resolve, reject) => {
    const done = (fn, v) => { cleanup(); fn(v); };
    const onLow = () => done(resolve);
    const onClose = () => done(reject, new Error('Canal cerrado durante el envío'));
    const poll = setInterval(() => {
      if (dc.readyState !== 'open') onClose();
      else if (dc.bufferedAmount <= LOW_WATER) onLow();
    }, 50);
    const cleanup = () => { clearInterval(poll); dc.removeEventListener('bufferedamountlow', onLow); dc.removeEventListener('close', onClose); };
    dc.addEventListener('bufferedamountlow', onLow);
    dc.addEventListener('close', onClose);
  });
}

/** Envía `file` a `peer`. `onProgress(0..1)`. Lanza Error si se interrumpe. */
export async function sendFile(peer, file, onProgress, signal) {
  const dc = peer.fileDc;
  if (dc.readyState !== 'open') throw new Error('El canal de archivos aún no está abierto');
  if (file.size > MAX_FILE_MB * 1024 * 1024) throw new Error(`Máximo ${MAX_FILE_MB} MB por archivo`);
  const id = crypto.randomUUID();
  const sha256 = await sha256Hex(await file.arrayBuffer());
  dc.bufferedAmountLowThreshold = LOW_WATER;
  dc.send(JSON.stringify({ t: 'file-start', id, name: file.name, size: file.size, mime: file.type || 'application/octet-stream', sha256 }));

  let sent = 0;
  for (let off = 0; off < file.size; off += READ_BLOCK) {
    const block = await file.slice(off, off + READ_BLOCK).arrayBuffer();
    for (let i = 0; i < block.byteLength; i += CHUNK) {
      if (signal?.aborted) { dc.send(JSON.stringify({ t: 'file-cancel', id })); throw new Error('Envío cancelado'); }
      if (dc.readyState !== 'open') throw new Error('Conexión interrumpida durante el envío');
      if (dc.bufferedAmount > HIGH_WATER) await waitForLow(dc); // contrapresión
      const part = block.slice(i, i + CHUNK);
      dc.send(part);
      sent += part.byteLength;
    }
    onProgress?.(sent / file.size);
  }
  dc.send(JSON.stringify({ t: 'file-end', id }));
  onProgress?.(1);
  return { id, sha256 };
}

/** Receptor: una instancia por Peer. Se le pasan las tramas del canal "files". */
export class FileReceiver {
  constructor({ onStart, onProgress, onDone, onError }) {
    this.cur = null;
    this.cb = { onStart, onProgress, onDone, onError };
  }

  async handle(data) {
    if (typeof data === 'string') {
      let m; try { m = JSON.parse(data); } catch { return; }
      if (m.t === 'file-start') {
        if (this.cur) this.cb.onError?.(this.cur, 'Llegó un archivo nuevo antes de terminar el anterior');
        this.cur = { id: m.id, name: m.name, size: m.size, mime: m.mime, sha256: m.sha256, chunks: [], received: 0 };
        this.cb.onStart?.(this.cur);
      } else if (m.t === 'file-cancel' && this.cur?.id === m.id) {
        this.cb.onError?.(this.cur, 'El remitente canceló el envío'); this.cur = null;
      } else if (m.t === 'file-end' && this.cur?.id === m.id) {
        const f = this.cur; this.cur = null;
        if (f.received !== f.size) return this.cb.onError?.(f, `Tamaño incorrecto: llegaron ${f.received} de ${f.size} bytes`);
        const blob = new Blob(f.chunks, { type: f.mime });
        const hash = await sha256Hex(await blob.arrayBuffer());
        if (hash !== f.sha256) return this.cb.onError?.(f, 'Falló la verificación de integridad (SHA-256 distinto)');
        this.cb.onDone?.(f, blob);
      }
      return;
    }
    if (!this.cur) return;
    this.cur.chunks.push(data);
    this.cur.received += data.byteLength;
    this.cb.onProgress?.(this.cur, this.cur.received / this.cur.size);
  }

  /** Se llama si el canal se cierra: si había un archivo a medias, se informa como interrumpido. */
  channelClosed() {
    if (this.cur) { const f = this.cur; this.cur = null; this.cb.onError?.(f, 'Transferencia interrumpida: el otro extremo se desconectó'); }
  }
}
