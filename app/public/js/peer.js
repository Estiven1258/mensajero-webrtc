// Una instancia de Peer = UNA conexión RTCPeerConnection con UN participante remoto (malla / mesh).
// Implementa el patrón "perfect negotiation" (W3C WebRTC §"Perfect Negotiation Example") para que
// las ofertas simultáneas (glare) se resuelvan sin bloquearse.
//
// Disposición de la sesión (siempre igual en ambos extremos):
//   transceiver 0: audio (micrófono)         transceiver 1: video (cámara)
//   transceiver 2: video (pantalla compartida)
//   DataChannel "chat"  (negotiated id 0)  -> texto + mensajes de estado
//   DataChannel "files" (negotiated id 1)  -> archivos por fragmentos
// Como los transceivers existen desde el inicio (sendrecv), encender/apagar cámara o compartir
// pantalla se hace con sender.replaceTrack(), SIN renegociar la sesión.

export class Peer {
  /**
   * @param {{id:string,name:string}} info  participante remoto
   * @param {object} o  {myId, iceServers, initiator, sendSignal(data), hooks}
   */
  constructor(info, o) {
    this.id = info.id;
    this.name = info.name;
    this.o = o;
    this.hooks = o.hooks;
    this.polite = o.myId < info.id; // regla determinista: los dos extremos llegan a roles opuestos
    this.makingOffer = false;
    this.ignoreOffer = false;
    this.isSettingRemoteAnswerPending = false;
    this.allowOffers = o.initiator; // el extremo pasivo no ofrece hasta aplicar la primera oferta recibida
    this.remote = { cam: false, mic: false, screen: false };
    this.camStream = new MediaStream();
    this.screenStream = new MediaStream();
    this.desired = { audio: null, cam: null, screen: null }; // pistas locales que se quieren enviar
    this.limits = null;

    const pc = (this.pc = new RTCPeerConnection({ iceServers: o.iceServers }));

    // Canales de datos "negociados": ambos extremos los crean con el mismo id, sin ondatachannel.
    this.chatDc = pc.createDataChannel('chat', { negotiated: true, id: 0, ordered: true });
    this.fileDc = pc.createDataChannel('files', { negotiated: true, id: 1, ordered: true });
    this.fileDc.binaryType = 'arraybuffer';
    this.chatDc.onopen = () => { this.hooks.onChannel?.(this); this.hooks.onNeedState?.(this); };
    this.chatDc.onclose = () => this.hooks.onChannel?.(this);
    this.chatDc.onmessage = (ev) => this.#onChatMessage(ev.data);
    this.fileDc.onopen = () => this.hooks.onChannel?.(this);
    this.fileDc.onclose = () => this.hooks.onFileClosed?.(this);
    this.fileDc.onmessage = (ev) => this.hooks.onFileData?.(this, ev.data);

    if (o.initiator) {
      pc.addTransceiver('audio', { direction: 'sendrecv' });
      pc.addTransceiver('video', { direction: 'sendrecv' });
      pc.addTransceiver('video', { direction: 'sendrecv' });
      this.#bindTransceivers();
    }

    pc.onicecandidate = ({ candidate }) => { if (candidate) o.sendSignal({ candidate }); };
    pc.onnegotiationneeded = async () => {
      if (!this.allowOffers) return;
      try {
        this.makingOffer = true;
        await pc.setLocalDescription(); // crea la oferta implícitamente
        o.sendSignal({ description: pc.localDescription });
      } catch (e) { console.warn('negotiationneeded (benigno si hubo glare):', e.message); } finally { this.makingOffer = false; }
    };
    pc.ontrack = (ev) => this.#onTrack(ev);
    pc.onconnectionstatechange = () => this.hooks.onConnection?.(this, pc.connectionState);
    pc.oniceconnectionstatechange = () => { if (pc.iceConnectionState === 'failed') pc.restartIce(); };
  }

  get connected() { return this.pc.connectionState === 'connected' && this.chatDc.readyState === 'open'; }

  /** Procesa un mensaje de señalización recibido: {description} o {candidate}. */
  async handleSignal({ description, candidate }) {
    const pc = this.pc;
    try {
      if (description) {
        const readyForOffer = !this.makingOffer && (pc.signalingState === 'stable' || this.isSettingRemoteAnswerPending);
        const collision = description.type === 'offer' && !readyForOffer;
        this.ignoreOffer = !this.polite && collision; // el "impolite" ignora la oferta que colisiona
        if (this.ignoreOffer) return;
        // El "polite" cede: deshace su propia oferta pendiente (rollback explícito: también funciona en navegadores
        // que aún no hacen el rollback implícito) y acepta la oferta entrante.
        if (collision && pc.signalingState === 'have-local-offer') await pc.setLocalDescription({ type: 'rollback' });
        this.isSettingRemoteAnswerPending = description.type === 'answer';
        await pc.setRemoteDescription(description);
        this.isSettingRemoteAnswerPending = false;
        if (description.type === 'offer') {
          this.#bindTransceivers();
          // Las pistas creadas por la oferta llegan en recvonly: las pasamos a sendrecv para poder enviar también.
          pc.getTransceivers().forEach((t) => { if (t.mid !== null && t.direction === 'recvonly') t.direction = 'sendrecv'; });
          this.allowOffers = true;
          await pc.setLocalDescription(); // crea la respuesta
          this.o.sendSignal({ description: pc.localDescription });
        }
        this.applyTracks();
      } else if (candidate) {
        try { await pc.addIceCandidate(candidate); } catch (e) { if (!this.ignoreOffer) throw e; }
      }
    } catch (e) { console.error('handleSignal', e); }
  }

  /** Asigna los transceivers en el orden de las m-lines: audio, cámara, pantalla. */
  #bindTransceivers() {
    const ts = this.pc.getTransceivers().filter((t) => t.receiver?.track);
    this.tAudio = ts.find((t) => t.receiver.track.kind === 'audio');
    const vids = ts.filter((t) => t.receiver.track.kind === 'video');
    this.tCam = vids[0]; this.tScreen = vids[1];
  }

  #onTrack(ev) {
    const kind = ev.track.kind;
    let role;
    if (kind === 'audio') role = 'cam';
    else {
      const vids = this.pc.getTransceivers().filter((t) => t.receiver.track.kind === 'video');
      role = vids.indexOf(ev.transceiver) === 1 ? 'screen' : 'cam';
    }
    const stream = role === 'screen' ? this.screenStream : this.camStream;
    if (!stream.getTracks().includes(ev.track)) stream.addTrack(ev.track);
    this.hooks.onTrack?.(this, role, stream);
  }

  /** Define qué pistas locales se envían (null = nada). Usa replaceTrack: sin renegociación. */
  setTracks({ audio, cam, screen }) {
    if (audio !== undefined) this.desired.audio = audio;
    if (cam !== undefined) this.desired.cam = cam;
    if (screen !== undefined) this.desired.screen = screen;
    this.applyTracks();
  }
  async applyTracks() {
    const pairs = [[this.tAudio, this.desired.audio], [this.tCam, this.desired.cam], [this.tScreen, this.desired.screen]];
    for (const [t, track] of pairs) {
      if (!t || t.currentDirection === 'stopped') continue;
      if (t.sender.track === track) continue;
      try { await t.sender.replaceTrack(track); } catch (e) { console.warn('replaceTrack', e); }
    }
    if (this.limits) this.setLimits(this.limits);
  }

  /** Control de ancho de banda: limita bitrate y resolución de lo que ENVIAMOS a este par. */
  async setLimits(limits) {
    this.limits = limits;
    for (const [t, cfg] of [[this.tCam, limits.cam], [this.tScreen, limits.screen]]) {
      if (!t || !cfg) continue;
      try {
        const p = t.sender.getParameters();
        if (!p.encodings || !p.encodings.length) p.encodings = [{}];
        p.encodings[0].maxBitrate = cfg.maxBitrate;
        if (cfg.scale) p.encodings[0].scaleResolutionDownBy = cfg.scale;
        await t.sender.setParameters(p);
      } catch (e) { /* aún sin negociar: se reintenta en applyTracks */ }
    }
  }

  /* ---- chat y estado por DataChannel ---- */
  sendChat(text) { return this.#sendJson(this.chatDc, { t: 'chat', text, ts: Date.now() }); }
  sendState(state) { return this.#sendJson(this.chatDc, { t: 'state', ...state }); }
  #sendJson(dc, obj) { if (dc.readyState !== 'open') return false; dc.send(JSON.stringify(obj)); return true; }
  #onChatMessage(data) {
    let m; try { m = JSON.parse(data); } catch { return; }
    if (m.t === 'chat') this.hooks.onChat?.(this, m);
    else if (m.t === 'state') { this.remote = { cam: !!m.cam, mic: !!m.mic, screen: !!m.screen }; this.hooks.onState?.(this); }
  }

  close() {
    try { this.chatDc.close(); this.fileDc.close(); } catch {}
    this.pc.close();
  }
}
