# Mensajero WebRTC — Laboratorio de Sistemas Distribuidos (UTP)

Mensajero con **dos nodos en contenedores Docker** conectados por una red virtual. Permite videollamada, chat y envío de archivos entre navegadores, y además incluye el **RETO**: videollamada grupal (malla, 4+ participantes) y pantalla compartida.

## Requisitos
- Docker Desktop (Windows/macOS) o Docker Engine + plugin Compose (Linux). Versión de Compose ≥ 2.20.
- Un navegador moderno (Chrome, Edge o Firefox) con cámara y micrófono.
- Para pruebas de consola (Fase 2): Node.js ≥ 20 (opcional, también se puede usar `npx wscat`).

## Ejecutar
```bash
cp .env.example .env        # opcional: ajusta PUBLIC_HOST si usarás otros equipos
docker compose up --build   # levanta nodo1, nodo2 y el proxy HTTPS
```
Cuando los tres servicios estén en estado *healthy*:

| Qué | URL |
|---|---|
| Nodo 1, directo (solo en tu equipo) | http://localhost:3001 |
| Nodo 2, directo (solo en tu equipo) | http://localhost:3002 |
| Nodo 1 por HTTPS (otros equipos) | https://PUBLIC_HOST:8443 |
| Nodo 2 por HTTPS (otros equipos) | https://PUBLIC_HOST:8444 |
| Estado de un nodo | http://localhost:3001/health |

`localhost` es un *contexto seguro*: cámara y micrófono funcionan sin HTTPS. Desde **otro equipo** hay que usar HTTPS (puertos 8443/8444); el navegador mostrará una advertencia por el certificado de la CA interna de Caddy: acepta la excepción, o instala el certificado raíz con
`docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt ./caddy-root.crt`.

### Puertos usados
| Puerto | Servicio | Protocolo |
|---|---|---|
| 3000 (interno) | servidor de señalización de cada nodo | HTTP + WebSocket |
| 3001 / 3002 | publicación de nodo1 / nodo2 | HTTP + WebSocket |
| 8443 / 8444 | proxy HTTPS hacia nodo1 / nodo2 | HTTPS + WSS |
| 3478 y 49160-49200/udp | coturn (solo con `--profile turn`) | STUN/TURN |
| UDP efímeros | tráfico WebRTC directo entre navegadores | SRTP / DTLS-SCTP |

## Probar la Fase 2 (sin interfaz gráfica)
1. `docker compose up --build` y verifica el enlace: `curl localhost:3001/health` debe mostrar `"links":["nodo2"]`.
2. Prueba automática (un cliente en cada nodo):
   `docker compose exec nodo1 node scripts/prueba-federacion.js ws://nodo1:3000/ws ws://nodo2:3000/ws`
3. Prueba manual con dos consolas (mensajes visibles en los logs de ambos nodos):
   ```bash
   # consola 1                                   # consola 2
   npx wscat -c ws://localhost:3001/ws            npx wscat -c ws://localhost:3002/ws
   > {"type":"join","room":"sala1","name":"ana"}  > {"type":"join","room":"sala1","name":"beto"}
   > {"type":"chat","text":"hola desde nodo1"}
   ```
   o con el script incluido: `node app/scripts/cliente-consola.js ws://localhost:3001/ws ana sala1` (requiere `npm install` en `app/`).
4. Ver los logs: `docker compose logs -f nodo1 nodo2` (se ven `join`, `chat`, `signal ... vía nodo2`, `relay ...`).
5. Pruebas de integración del cliente WebRTC (par con archivos de 25 MB, malla de 4 en los dos nodos, glare): con los nodos arriba, `cd app && npm install && npm run test:webrtc`.
6. Comprobar que los nodos se encuentran **por nombre**: `docker compose exec nodo1 sh -c "getent hosts nodo2"`.

## Usar la aplicación
1. Abre `http://localhost:3001` en un navegador y `http://localhost:3002` en otro (o dos pestañas por nodo para 4 participantes).
2. Escribe un nombre y la misma sala → **Entrar**. Aparece la lista de participantes con su estado (conectando / conectado).
3. **Chat:** escribe y envía. **Archivos:** elige destinatario, selecciona un archivo y *Enviar archivo* (barra de progreso; imágenes, audio y video se pueden reproducir al recibirse).
4. **📞 Iniciar llamada** pide permiso de cámara y micrófono. Luego: silenciar, apagar cámara, **🖥 Compartir pantalla** y **📵 Colgar**.
5. Errores que la interfaz muestra: permiso denegado, cámara no encontrada, participante desconectado, archivo interrumpido, sala llena.

## Estructura
```
app/src/server.js        servidor de señalización (salas, mensajes dirigidos, federación entre nodos)
app/public/              interfaz web: index.html, style.css, js/{app,signaling,peer,files}.js
app/scripts/             cliente de consola y prueba automática de federación
app/test/                pruebas de integración WebRTC (Node + @roamhq/wrtc)
proxy/Caddyfile          proxy HTTPS
docker-compose.yml       nodos, red, proxy, coturn opcional
docs/uml/                fuentes PlantUML (componentes, despliegue, secuencias, estados)
entrega/                 PDFs entregables: informe de investigación, documento final y referencias
documentacion/           evidencias, capturas de pruebas y del manual, y scripts que generan el documento final
BITACORA.md              bitácora de trabajo
```

## Problemas conocidos
- Las salas y miembros viven en memoria: si un nodo se reinicia se pierden sus participantes (los navegadores deben reentrar).
- Malla (mesh): cada participante sube su video N-1 veces; recomendado hasta 4–6 participantes. El bitrate se reduce automáticamente al crecer la sala.
- Los archivos recibidos se guardan en memoria hasta terminar (límite configurado: 200 MB).
- Entre redes distintas con NAT estrictos hace falta TURN (`--profile turn` + `TURN_URL` en `.env`).
- Safari puede requerir un toque en la pantalla para reproducir audio remoto.

## Créditos y uso de IA
Uso de asistentes de IA declarado en `BITACORA.md`, según las reglas del laboratorio.

## Entrega y documentación del taller
- Informe de investigación (10 páginas): [`entrega/Informe_de_investigacion_Mensajero.pdf`](entrega/Informe_de_investigacion_Mensajero.pdf); referencias en [`entrega/referencias.pdf`](entrega/referencias.pdf).
- Documento final (manual técnico, manual de usuario y explicación del proyecto): [`entrega/Documento_final_Mensajero_WebRTC.pdf`](entrega/Documento_final_Mensajero_WebRTC.pdf).
- Manual técnico: [`documentacion/MANUAL_TECNICO.pdf`](documentacion/MANUAL_TECNICO.pdf).
- Manual de usuario: [`documentacion/MANUAL_USUARIO.pdf`](documentacion/MANUAL_USUARIO.pdf).
- Diagramas UML editables: [`docs/uml/`](docs/uml/).
- Bitácora: [`BITACORA.md`](BITACORA.md).

## Video de demostración
Video de máximo 5 minutos (arranque de los dos nodos, chat, videollamada y envío de archivos de audio, video y texto):

**Enlace:** [Ver video en Google Drive](https://drive.google.com/file/d/1HhXnCvpnFDviaMGKgWqrUzKiFYb8vziE/view?usp=sharing)
