# Mensajero WebRTC

Laboratorio de Sistemas Distribuidos, Universidad Tecnológica de Pereira.
Estudiante: Estiven Muñoz Montoya. Docente: Felipe Gutiérrez Isaza.

Mensajero web que corre en dos nodos (contenedores Docker) conectados por una red virtual. Permite chat, videollamada y envío de archivos entre navegadores. También incluye el RETO: videollamada grupal de 4 o más participantes en malla y pantalla compartida.

## Requisitos

- Docker Desktop (Windows o macOS) o Docker Engine con Compose en Linux. Compose 2.20 o superior.
- Navegador Chrome, Edge o Firefox con cámara y micrófono.
- Node.js 20 o superior, solo para las pruebas por consola.

## Ejecución

```bash
cp .env.example .env
docker compose up --build
```

El primer comando es opcional; sirve para cambiar `PUBLIC_HOST` si se va a entrar desde otros equipos. Cuando los servicios estén en estado healthy, la aplicación queda disponible en:

| Acceso | Dirección |
|---|---|
| Nodo 1 en el mismo equipo | http://localhost:3001 |
| Nodo 2 en el mismo equipo | http://localhost:3002 |
| Nodo 1 desde otro equipo | https://PUBLIC_HOST:8443 |
| Nodo 2 desde otro equipo | https://PUBLIC_HOST:8444 |
| Estado de un nodo | http://localhost:3001/health |

En `localhost` la cámara y el micrófono funcionan sin HTTPS. Desde otro equipo hay que entrar por los puertos 8443 u 8444. El navegador muestra una advertencia porque el certificado lo genera Caddy de forma local; se puede aceptar la excepción o instalar el certificado raíz con:

```bash
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt ./caddy-root.crt
```

### Puertos

| Puerto | Servicio | Protocolo |
|---|---|---|
| 3000 (interno) | Servidor de señalización de cada nodo | HTTP y WebSocket |
| 3001 y 3002 | Publicación de nodo1 y nodo2 | HTTP y WebSocket |
| 8443 y 8444 | Proxy HTTPS hacia nodo1 y nodo2 | HTTPS y WSS |
| 3478 y 49160-49200/udp | Coturn, solo con `--profile turn` | STUN y TURN |
| UDP efímeros | Tráfico WebRTC entre navegadores | SRTP y DTLS-SCTP |

## Pruebas de la Fase 2 (sin interfaz)

1. Levantar los servicios con `docker compose up --build` y revisar el enlace entre nodos con `curl localhost:3001/health`. La respuesta debe incluir `"links":["nodo2"]`.
2. Prueba automática con un cliente en cada nodo:
   ```bash
   docker compose exec nodo1 node scripts/prueba-federacion.js ws://nodo1:3000/ws ws://nodo2:3000/ws
   ```
3. Prueba manual con dos consolas. Los mensajes se ven en los logs de los dos nodos.
   ```bash
   # consola 1
   npx wscat -c ws://localhost:3001/ws
   > {"type":"join","room":"sala1","name":"ana"}
   > {"type":"chat","text":"hola desde nodo1"}

   # consola 2
   npx wscat -c ws://localhost:3002/ws
   > {"type":"join","room":"sala1","name":"beto"}
   ```
   También se puede usar el cliente incluido (requiere `npm install` en `app/`):
   `node app/scripts/cliente-consola.js ws://localhost:3001/ws ana sala1`
4. Ver los logs: `docker compose logs -f nodo1 nodo2`.
5. Pruebas de integración WebRTC (archivos de 25 MB entre dos, malla de 4 y glare), con los nodos arriba:
   `cd app && npm install && npm run test:webrtc`
6. Comprobar que los nodos se encuentran por nombre:
   `docker compose exec nodo1 sh -c "getent hosts nodo2"`

## Uso de la aplicación

1. Abrir http://localhost:3001 en un navegador y http://localhost:3002 en otro. Para 4 participantes se pueden abrir dos pestañas por nodo.
2. Escribir un nombre y la misma sala en todos y pulsar Entrar. En la lista de participantes aparece el estado de cada uno.
3. Chat: escribir el mensaje y pulsar Enviar. Archivos: elegir el destinatario, seleccionar el archivo y pulsar Enviar archivo. Las imágenes, audios y videos recibidos se pueden reproducir en el chat.
4. Iniciar llamada pide permiso de cámara y micrófono. Durante la llamada están los botones Silenciar, Apagar cámara, Compartir pantalla y Colgar.
5. La interfaz avisa cuando se niega el permiso de cámara, no se encuentra la cámara, un participante se desconecta, un archivo se interrumpe o la sala está llena.

El paso a paso con capturas está en el manual de usuario.

## Estructura del repositorio

```
app/src/server.js     servidor de señalización: salas, mensajes dirigidos y federación entre nodos
app/public/           interfaz web: index.html, style.css y js/ (app, signaling, peer, files)
app/scripts/          cliente de consola y prueba de federación
app/test/             pruebas de integración WebRTC
proxy/Caddyfile       proxy HTTPS
docker-compose.yml    nodos, red, proxy y coturn opcional
docs/uml/             diagramas PlantUML
entrega/              informe de investigación, documento final y referencias
documentacion/        manuales, evidencias, capturas y scripts del documento final
BITACORA.md           bitácora de trabajo
```

## Problemas conocidos

- Las salas se guardan en memoria. Si un nodo se reinicia, los participantes deben volver a entrar.
- En malla cada participante envía su video a todos los demás, por eso se recomienda hasta 4 a 6 participantes. La tasa de bits baja automáticamente cuando crece la sala.
- Los archivos recibidos se guardan en memoria hasta terminar. El límite es de 200 MB.
- Entre redes distintas con NAT estricto se necesita TURN (`--profile turn` y `TURN_URL` en `.env`).
- En Safari puede ser necesario tocar la pantalla para que suene el audio remoto.

## Documentación

- Informe de investigación: [entrega/Informe_de_investigacion_Mensajero.pdf](entrega/Informe_de_investigacion_Mensajero.pdf)
- Referencias del informe: [entrega/referencias.pdf](entrega/referencias.pdf)
- Documento final: [entrega/Documento_final_Mensajero_WebRTC.pdf](entrega/Documento_final_Mensajero_WebRTC.pdf)
- Manual técnico: [documentacion/MANUAL_TECNICO.pdf](documentacion/MANUAL_TECNICO.pdf)
- Manual de usuario: [documentacion/MANUAL_USUARIO.pdf](documentacion/MANUAL_USUARIO.pdf)
- Diagramas UML: [docs/uml/](docs/uml/)
- Bitácora: [BITACORA.md](BITACORA.md). Ahí también está declarado el uso de herramientas de IA.

## Video de demostración

Arranque de los dos nodos, chat, videollamada y envío de archivos de audio, video y texto:
https://drive.google.com/file/d/1HhXnCvpnFDviaMGKgWqrUzKiFYb8vziE/view?usp=sharing
