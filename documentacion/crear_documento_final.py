from pathlib import Path
from xml.sax.saxutils import escape
import textwrap

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    Image, Flowable, Preformatted, KeepTogether
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "pdf" / "Documento_final_Mensajero_WebRTC.pdf"
ASSETS = ROOT / "documentacion" / "capturas" / "pruebas"
EVID = ROOT / "documentacion" / "evidencias"
OUT.parent.mkdir(parents=True, exist_ok=True)

FONT_DIR = Path(r"C:\Windows\Fonts")
pdfmetrics.registerFont(TTFont("Arial", str(FONT_DIR / "arial.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Bold", str(FONT_DIR / "arialbd.ttf")))
pdfmetrics.registerFont(TTFont("Arial-Italic", str(FONT_DIR / "ariali.ttf")))
pdfmetrics.registerFont(TTFont("Arial-BoldItalic", str(FONT_DIR / "arialbi.ttf")))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic", boldItalic="Arial-BoldItalic")

NAVY = colors.HexColor("#14233B")
BLUE = colors.HexColor("#2864C5")
TEAL = colors.HexColor("#158A8A")
PALE = colors.HexColor("#EEF3F9")
INK = colors.HexColor("#243247")
MUTED = colors.HexColor("#5B6879")
LINE = colors.HexColor("#D6DFEA")
WHITE = colors.white

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="CoverSmallX", fontName="Arial-Bold", fontSize=12, leading=17, textColor=NAVY, alignment=TA_CENTER))
styles.add(ParagraphStyle(name="CoverTitleX", fontName="Arial-Bold", fontSize=25, leading=31, textColor=NAVY, alignment=TA_CENTER, spaceAfter=12))
styles.add(ParagraphStyle(name="CoverSubX", fontName="Arial", fontSize=15, leading=21, textColor=INK, alignment=TA_CENTER))
styles.add(ParagraphStyle(name="CoverInfoX", fontName="Arial", fontSize=12, leading=19, textColor=INK, alignment=TA_CENTER))
styles.add(ParagraphStyle(name="H1X", fontName="Arial-Bold", fontSize=18, leading=23, textColor=NAVY, spaceBefore=8, spaceAfter=10, keepWithNext=True))
styles.add(ParagraphStyle(name="H2X", fontName="Arial-Bold", fontSize=12.5, leading=16, textColor=BLUE, spaceBefore=8, spaceAfter=4, keepWithNext=True))
styles.add(ParagraphStyle(name="BodyX", fontName="Arial", fontSize=9.5, leading=14, textColor=INK, alignment=TA_JUSTIFY, spaceAfter=5))
styles.add(ParagraphStyle(name="BodyLeftX", parent=styles["BodyX"], alignment=TA_LEFT))
styles.add(ParagraphStyle(name="SmallX", fontName="Arial", fontSize=8, leading=11, textColor=MUTED, spaceAfter=3))
styles.add(ParagraphStyle(name="CaptionX", fontName="Arial-Italic", fontSize=8, leading=10, textColor=MUTED, alignment=TA_CENTER, spaceBefore=3, spaceAfter=8))
styles.add(ParagraphStyle(name="BulletX", fontName="Arial", fontSize=9.2, leading=13, textColor=INK, leftIndent=14, firstLineIndent=-9, spaceAfter=3))
styles.add(ParagraphStyle(name="CodeX", fontName="Courier", fontSize=7.3, leading=10, textColor=INK, leftIndent=5, rightIndent=5, spaceAfter=0))
styles.add(ParagraphStyle(name="TableHeadX", fontName="Arial-Bold", fontSize=8.1, leading=10, textColor=WHITE))
styles.add(ParagraphStyle(name="TableCellX", fontName="Arial", fontSize=8, leading=10.5, textColor=INK))
styles.add(ParagraphStyle(name="DiagramTitleX", fontName="Arial-Bold", fontSize=11, leading=14, textColor=NAVY, spaceAfter=3, keepWithNext=True))

def P(text, style="BodyX"):
    return Paragraph(text, styles[style])

def bullet(text):
    return Paragraph("• " + text, styles["BulletX"])

def code(text):
    return Table([[Preformatted(text.strip(), styles["CodeX"])]], colWidths=[7.0*inch], style=TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), PALE), ("BOX", (0,0), (-1,-1), .5, LINE),
        ("LEFTPADDING", (0,0), (-1,-1), 8), ("RIGHTPADDING", (0,0), (-1,-1), 8),
        ("TOPPADDING", (0,0), (-1,-1), 7), ("BOTTOMPADDING", (0,0), (-1,-1), 7),
    ]))

def table(rows, widths, header=True):
    converted=[]
    for ri,row in enumerate(rows):
        converted.append([Paragraph(str(c), styles["TableHeadX"] if header and ri == 0 else styles["TableCellX"]) for c in row])
    ts=[("GRID", (0,0), (-1,-1), .45, LINE), ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING", (0,0), (-1,-1), 6), ("RIGHTPADDING", (0,0), (-1,-1), 6),
        ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5)]
    if header:
        ts += [("BACKGROUND", (0,0), (-1,0), NAVY), ("ROWBACKGROUNDS", (0,1), (-1,-1), [WHITE, PALE])]
    else:
        ts += [("ROWBACKGROUNDS", (0,0), (-1,-1), [WHITE, PALE])]
    return Table(converted, colWidths=widths, repeatRows=1 if header else 0, style=TableStyle(ts))

def image(path, maxw=6.9*inch, maxh=4.1*inch):
    p=Path(path)
    im=Image(str(p))
    scale=min(maxw/im.imageWidth, maxh/im.imageHeight)
    im.drawWidth=im.imageWidth*scale
    im.drawHeight=im.imageHeight*scale
    im.hAlign="CENTER"
    return im

class Diagram(Flowable):
    def __init__(self, kind, width=480, height=210):
        super().__init__(); self.kind=kind; self.width=width; self.height=height
    def box(self, x,y,w,h,label,fill=PALE,stroke=BLUE,fs=8):
        c=self.canv; c.setFillColor(fill); c.setStrokeColor(stroke); c.roundRect(x,y,w,h,6,fill=1,stroke=1)
        c.setFillColor(INK); c.setFont("Arial",fs)
        lines=label.split("\n"); line_h=fs+2; start=y+h/2+(len(lines)-1)*line_h/2-2
        for i,s in enumerate(lines): c.drawCentredString(x+w/2,start-i*line_h,s)
    def arrow(self,x1,y1,x2,y2,label="",color=TEAL,fs=7):
        c=self.canv; c.setStrokeColor(color); c.setFillColor(color); c.setLineWidth(1.1); c.line(x1,y1,x2,y2)
        import math
        a=math.atan2(y2-y1,x2-x1); L=6
        c.line(x2,y2,x2-L*math.cos(a-.45),y2-L*math.sin(a-.45)); c.line(x2,y2,x2-L*math.cos(a+.45),y2-L*math.sin(a+.45))
        if label:
            c.setFont("Arial",fs); c.setFillColor(INK); c.drawCentredString((x1+x2)/2,(y1+y2)/2+5,label)
    def draw(self):
        c=self.canv; w=self.width; h=self.height
        c.setStrokeColor(LINE); c.roundRect(0,0,w,h,7,fill=0,stroke=1)
        if self.kind in ("components","deployment"):
            c.setFont("Arial-Bold",9); c.setFillColor(NAVY)
            if self.kind=="components":
                c.drawString(12,h-17,"Componentes y rutas principales")
                self.box(15,80,112,65,"Navegador A\nUI + signaling.js\npeer.js + files.js",fs=7)
                self.box(180,130,110,48,"nodo1\nHTTP / WebSocket",fill=colors.HexColor("#E3F0FF"),fs=8)
                self.box(180,60,110,48,"nodo2\nHTTP / WebSocket",fill=colors.HexColor("#E3F0FF"),fs=8)
                self.box(350,80,112,65,"Navegador B\nUI + signaling.js\npeer.js + files.js",fs=7)
                self.arrow(127,130,180,150,"/ws: control")
                self.arrow(290,150,350,130,"/ws: control")
                self.arrow(235,130,235,108,"federación")
                self.arrow(127,92,350,92,"WebRTC: medios / datos")
                c.setFont("Arial",7); c.setFillColor(MUTED); c.drawString(15,23,"La señalización ayuda a negociar; voz, video, chat P2P y archivos fluyen por WebRTC.")
            else:
                c.drawString(12,h-17,"Despliegue en Docker Compose")
                self.box(14,82,105,62,"Navegador A\nlocalhost:3001\no HTTPS:8443",fs=7)
                self.box(362,82,105,62,"Navegador B\nlocalhost:3002\no HTTPS:8444",fs=7)
                c.setStrokeColor(BLUE); c.roundRect(142,35,198,145,8,fill=0,stroke=1)
                c.setFont("Arial-Bold",7); c.setFillColor(BLUE); c.drawString(150,165,"Red bridge: red-mensajero")
                self.box(157,110,75,38,"nodo1 :3000",fs=7)
                self.box(250,110,75,38,"nodo2 :3000",fs=7)
                self.box(185,58,112,34,"proxy Caddy\n8443 / 8444",fill=colors.HexColor("#E8F5EE"),stroke=TEAL,fs=7)
                self.arrow(119,116,157,130,"3001")
                self.arrow(362,116,325,130,"3002")
                self.arrow(232,129,250,129,"WS")
                self.arrow(210,110,220,92,"HTTP/WSS")
                self.arrow(278,92,290,110,"HTTP/WSS")
                self.arrow(119,88,362,88,"ICE / DTLS-SRTP / SCTP")
                c.setFont("Arial",7); c.setFillColor(MUTED); c.drawString(150,43,"coturn opcional para redes con NAT restrictivo")
        elif self.kind=="call":
            c.setFont("Arial-Bold",9); c.setFillColor(NAVY); c.drawString(12,h-17,"Secuencia resumida de llamada entre dos navegadores")
            xs=[55,170,295,420]; labels=["Usuario A /\nNavegador A","Nodo 1","Nodo 2","Navegador B /\nUsuario B"]
            for x,l in zip(xs,labels):
                c.setFont("Arial-Bold",7); c.setFillColor(INK); c.drawCentredString(x,h-36,l)
                c.setStrokeColor(LINE); c.setDash(2,3); c.line(x,22,x,h-44); c.setDash()
            rows=[(420,295,"join / sala",170),(295,170,"peer-joined",135),(420,170,"offer SDP",100),(170,420,"answer SDP",72),(420,55,"ICE + DTLS",42)]
            yy=h-65
            for x1,x2,label,_ in rows:
                self.arrow(x1,yy,x2,yy,label,fs=6); yy-=27
            c.setFont("Arial",7); c.setFillColor(MUTED); c.drawString(12,8,"La cámara/micrófono se añaden después de negociar; el servidor no transporta el flujo de medios.")
        elif self.kind=="file":
            c.setFont("Arial-Bold",9); c.setFillColor(NAVY); c.drawString(12,h-17,"Secuencia de transferencia de archivo")
            labels=["1. Calcular\nSHA-256","2. file-start\nmetadatos","3. Fragmentos\n16 KiB","4. file-end\ny progreso","5. Verificar\ny descargar"]
            xs=[12,108,204,300,396]
            for i,(x,l) in enumerate(zip(xs,labels)):
                self.box(x,87,78,58,l,fill=PALE if i%2==0 else colors.HexColor("#E8F5EE"),fs=7)
                if i<4: self.arrow(x+78,116,xs[i+1],116,"",fs=6)
            c.setFont("Arial",7); c.setFillColor(INK); c.drawCentredString(w/2,62,"Control de flujo: espera cuando bufferedAmount supera el umbral alto.")
            c.drawCentredString(w/2,47,"El receptor compara tamaño e integridad SHA-256 antes de ofrecer el archivo.")
        elif self.kind=="states":
            c.setFont("Arial-Bold",9); c.setFillColor(NAVY); c.drawString(12,h-17,"Estados de una conexión peer")
            xs=[30,130,230,330,430]; labs=["Nuevo","Conectando","Conectado","Desconectado","Cerrado"]
            for x,l in zip(xs,labs):
                c.setStrokeColor(BLUE); c.setFillColor(PALE); c.circle(x,110,24,fill=1,stroke=1); c.setFillColor(INK); c.setFont("Arial",6.5); c.drawCentredString(x,107,l)
            self.arrow(54,110,106,110,"join / ICE",fs=6); self.arrow(154,110,206,110,"channel open",fs=6)
            self.arrow(254,110,306,110,"red lost",fs=6); self.arrow(354,110,406,110,"leave",fs=6)
            self.arrow(330,82,248,82,"recover",fs=6); self.arrow(205,69,132,69,"failed / restartIce",fs=6)
            c.setFont("Arial",7); c.setFillColor(MUTED); c.drawString(12,25,"La interfaz distingue conectando, conectado y desconectado; ICE puede intentar recuperarse.")
        elif self.kind=="mesh":
            c.setFont("Arial-Bold",9); c.setFillColor(NAVY); c.drawString(12,h-17,"Reto: malla de cuatro participantes")
            pts=[(100,62),(380,62),(100,145),(380,145)]; names=["A · nodo1","B · nodo2","C · nodo1","D · nodo2"]
            pairs=[(0,1),(0,2),(0,3),(1,2),(1,3),(2,3)]
            for i,j in pairs:
                x1,y1=pts[i]; x2,y2=pts[j]; self.arrow(x1,y1,x2,y2,"",color=TEAL)
            for (x,y),name in zip(pts,names):
                c.setFillColor(colors.HexColor("#E3F0FF")); c.setStrokeColor(BLUE); c.circle(x,y,24,fill=1,stroke=1)
                c.setFillColor(INK); c.setFont("Arial",7); c.drawCentredString(x,y-3,name)
            c.setFont("Arial",7); c.setFillColor(MUTED); c.drawCentredString(w/2,25,"4 participantes forman 6 PeerConnections; cada navegador mantiene 3 enlaces.")

story=[]
story += [Spacer(1,0.65*inch), P("UNIVERSIDAD TECNOLÓGICA DE PEREIRA","CoverSmallX"), Spacer(1,0.85*inch),
          P("DOCUMENTO FINAL","CoverTitleX"), P("Mensajero WebRTC","CoverSubX"), Spacer(1,0.25*inch),
          P("Manual técnico · Manual de usuario · Explicación del proyecto","CoverSubX"), Spacer(1,1.2*inch),
          P("Estiven Muñoz Montoya","CoverInfoX"), Spacer(1,0.25*inch),
          P("Materia: Sistemas Distribuidos<br/>Profesor: Felipe Gutiérrez","CoverInfoX"), Spacer(1,0.8*inch),
          P("Pereira, Risaralda<br/>3 de diciembre de 2026","CoverInfoX"), PageBreak()]

story += [P("Cómo leer este documento","H1X"),
          P("Este documento reúne en un solo archivo el manual técnico, el manual de usuario y la explicación del proyecto Mensajero WebRTC. Incluye instrucciones reproducibles, diagramas derivados de las fuentes UML del repositorio y capturas existentes. Las capturas muestran resultados observables; las funciones descritas como configuradas o previstas no se presentan como pruebas si no hay evidencia disponible.")]
story += [table([["Parte","Contenido"],["I. Manual técnico","Arquitectura, Docker, red, rutas, protocolos y mapa del código."],["II. Manual de usuario","Cómo entrar, conversar, enviar archivos, iniciar llamada y compartir pantalla."],["III. Explicación del proyecto","Flujo de comunicación, diagramas UML, decisiones y evidencias disponibles."]],[1.55*inch,5.45*inch])]
story += [Spacer(1,12), P("Resumen del sistema","H2X"),
          P("Mensajero WebRTC es una aplicación web desplegada en dos nodos Node.js dentro de contenedores Docker. Los nodos comparten salas mediante federación por WebSocket. Los navegadores usan esa señalización para negociar conexiones WebRTC entre pares; por esas conexiones se transportan audio, video, chat de pares y archivos. Un proxy Caddy ofrece HTTPS/WSS para acceso desde otros equipos. Coturn es opcional cuando la conectividad entre redes requiere relay.")]
story += [P("Alcance de la evidencia","H2X"),
          P("El material disponible incluye conexión entre nodo1 y nodo2, chat entre navegadores, una prueba de Fase 2 con resultado satisfactorio y logs de ambos nodos, pantalla compartida activa, transferencia de archivos, reproducción de medios y una captura del reto con cuatro participantes y video activo. La captura muestra el uso real desde navegadores; no es la salida de la prueba automatizada malla-4.","BodyLeftX"), PageBreak()]

story += [P("PARTE I · MANUAL TÉCNICO","H1X"), P("1. Requisitos y puesta en marcha","H2X"),
          P("Se requiere Docker Desktop o Docker Engine con Compose v2 y un navegador moderno. Para las pruebas de consola se necesita Node.js 20 o superior. Desde PowerShell, abre la raíz del repositorio y ejecuta:"),
          code("docker compose up --build\ndocker compose ps\ndocker compose logs --tail 40 nodo1 nodo2"),
          P("Espera el estado healthy de nodo1 y nodo2. Para detener los servicios al finalizar, usa <font name='Courier'>Ctrl+C</font> en la consola que mantiene Compose en primer plano; si se iniciaron en segundo plano, ejecuta <font name='Courier'>docker compose down</font>."),
          P("Direcciones locales: <font name='Courier'>http://localhost:3001</font> para nodo1 y <font name='Courier'>http://localhost:3002</font> para nodo2. Para otros equipos, el proxy publica HTTPS en los puertos 8443 y 8444 según la configuración de <font name='Courier'>PUBLIC_HOST</font>."),
          P("2. Servicios, puertos y almacenamiento","H2X"),
          table([["Elemento","Función","Dirección / detalle"],["nodo1 y nodo2","HTTP estático, WebSocket de clientes y señalización","3000 dentro del contenedor; host 3001 y 3002."],["Federación","Intercambio de miembros, señalización y chat entre nodos","ws://nodo1:3000/federation y ws://nodo2:3000/federation en la red Docker."],["proxy Caddy","TLS para páginas y WebSocket de clientes remotos","8443 hacia nodo1; 8444 hacia nodo2."],["red-mensajero","Red bridge con DNS de servicios","Permite resolver nodo1 y nodo2 por nombre."],["coturn opcional","Relay ICE cuando la conectividad directa falla","Perfil turn; UDP/TCP 3478 y puertos UDP 49160-49200."],["Volúmenes Caddy","Persisten datos y configuración del proxy","caddy_data y caddy_config; las salas se mantienen en memoria."]],[1.05*inch,2.15*inch,3.8*inch]),
          Spacer(1,7), P("Comandos de inspección","H2X"),
          code("docker compose ps\ndocker network inspect mensajero-webrtc_red-mensajero\ndocker compose logs -f nodo1 nodo2\ndocker compose exec nodo1 node -e \"fetch('http://nodo2:3000/health').then(r=>r.text()).then(console.log)\""),
          P("<b>Precaución:</b> los nodos guardan salas y miembros en memoria. Si se reinicia un nodo, los participantes conectados a ese nodo deben volver a entrar. No compartas archivos .env ni secretos TURN.","BodyLeftX"), PageBreak()]

story += [P("3. Mapa del código","H2X"),
          table([["Ruta","Responsabilidad"],["app/src/server.js","Servidor Express y WebSocket; salas, miembros, mensajes, señalización y federación."],["app/public/index.html y style.css","Estructura e interfaz visual de la aplicación."],["app/public/js/app.js","Acciones de interfaz, captura de medios, participantes, chat y llamada."],["app/public/js/signaling.js","Conexión WebSocket y envío/recepción de mensajes JSON de control."],["app/public/js/peer.js","Una RTCPeerConnection por participante; oferta/respuesta, ICE y DataChannels."],["app/public/js/files.js","Fragmentación de archivo, contrapresión, SHA-256, recepción y descarga."],["app/scripts/","Cliente de consola y prueba de federación."],["app/test/","Pruebas automatizadas de pares/archivos y malla de cuatro."],["docker-compose.yml y proxy/Caddyfile","Servicios, puertos, red bridge, volúmenes, proxy HTTPS y TURN opcional."],["docs/uml/","Seis fuentes PlantUML editables incluidas en este documento como diagramas visuales."]],[2.35*inch,4.65*inch]),
          Spacer(1,10), P("4. Separación entre señalización y medios","H2X"),
          P("La señalización usa WebSocket para que los navegadores intercambien eventos <font name='Courier'>join</font>, <font name='Courier'>peer-joined</font>, <font name='Courier'>signal</font> y <font name='Courier'>peer-left</font>. Cuando los participantes están en nodos distintos, cada servidor reenvía el evento por la conexión de federación. La señalización lleva datos de negociación SDP e ICE; no transporta la voz, el video ni los bytes de los archivos."),
          P("Tras negociar una RTCPeerConnection, los navegadores intentan una ruta directa. Audio y video usan transporte WebRTC cifrado; chat de pares y archivos usan RTCDataChannel. STUN ayuda a descubrir rutas de red. TURN puede retransmitir tráfico cuando la ruta directa no funciona.") ,
          Diagram("components",height=210), P("Figura 1. Componentes y rutas principales. Elaborado a partir de docs/uml/01-componentes.puml.","CaptionX"),
          PageBreak()]

story += [P("PARTE II · MANUAL DE USUARIO","H1X"), P("1. Entrar a una sala","H2X"),
          P("1) Asegúrate de que los servicios estén activos. 2) Abre la dirección de nodo1 o nodo2. 3) Escribe un nombre y el mismo identificador de sala que usarán los demás. 4) Pulsa <b>Entrar</b>. 5) Confirma que aparece el nombre de los otros participantes y espera a que el estado indique conectado."),
          P("Para verificar la comunicación entre nodos, abre un navegador en <font name='Courier'>localhost:3001</font> y otro en <font name='Courier'>localhost:3002</font>; usa la misma sala en ambos."),
          P("2. Chat y archivos","H2X"),
          bullet("Chat: escribe el mensaje en el campo inferior y pulsa Enviar. El mensaje debe mostrarse en las ventanas que están dentro de la misma sala."),
          bullet("Archivo: elige el destinatario si corresponde, selecciona el archivo y pulsa Enviar archivo. Mantén las pestañas abiertas hasta completar la barra de progreso."),
          bullet("Al terminar, el receptor puede descargar el archivo o previsualizar imágenes, audio y video compatibles."),
          bullet("El proyecto configura un límite de sala y un límite de archivo; consulta la configuración del servidor antes de cambiar valores."),
          P("3. Llamada y pantalla compartida","H2X"),
          bullet("Pulsa Iniciar llamada. El navegador solicitará cámara y micrófono; permite el acceso si quieres transmitir esos medios."),
          bullet("Usa Silenciar y Apagar cámara para controlar tus pistas. Colgar termina la llamada."),
          bullet("Pulsa Compartir pantalla y elige la pantalla, ventana o pestaña que quieras mostrar. La selección la realiza el usuario en el selector seguro del navegador."),
          P("La cámara y el micrófono requieren HTTPS cuando se accede desde otro equipo. localhost es considerado un contexto seguro por el navegador. Si no tienes cámara, el flujo de llamada puede quedar limitado; no confundas una prueba de permisos con una llamada exitosa.") ,
          P("4. Problemas frecuentes","H2X"),
          table([["Síntoma","Qué revisar"],["No aparece otro participante","Misma sala, señalización OK, estado healthy de ambos nodos y logs de federación."],["Queda en conectando","Permisos del navegador, conectividad ICE, disponibilidad de STUN/TURN y consola del navegador."],["No se habilita cámara/micrófono","Permiso del sitio, cámara ocupada, HTTPS o localhost y dispositivo conectado."],["Transferencia interrumpida","No cierres la pestaña; una interrupción requiere volver a enviar el archivo."],["Acceso desde otra red falla","Revisa la configuración del proxy HTTPS; puede requerirse TURN para NAT restrictivo."]],[1.9*inch,5.1*inch]),
          PageBreak()]

story += [P("PARTE III · EXPLICACIÓN DEL PROYECTO","H1X"), P("1. Cómo se comunican los participantes","H2X"),
          P("Cada navegador se conecta por WebSocket al nodo que sirve la página. El nodo registra al participante en una sala y avisa a los demás. Si el otro navegador está en el nodo hermano, la federación comparte la entrada y reenvía la señalización. Después, los navegadores intercambian oferta/respuesta SDP y candidatos ICE. Cuando ICE encuentra una ruta y DTLS termina la negociación, la conexión entre pares puede transportar medios y datos."),
          Diagram("deployment",height=210), P("Figura 2. Despliegue en red Docker bridge con proxy HTTPS. Fuente: docs/uml/02-despliegue.puml.","CaptionX"),
          P("La aplicación usa una malla P2P: cada pareja tiene una RTCPeerConnection. En una sala de cuatro hay seis parejas y tres conexiones por participante. Este diseño es sencillo para un laboratorio pequeño, aunque el envío de video crece con el número de pares; un SFU escala mejor en salas grandes, pero requeriría otro servidor de medios.") ,
          PageBreak(),
          P("2. Negociación de una llamada","H2X"), Diagram("call",height=205),
          P("Figura 3. Secuencia resumida de entrada, federación y negociación de llamada. Fuente: docs/uml/03-secuencia-llamada.puml.","CaptionX"),
          P("La aplicación aplica una regla determinista de iniciador y el patrón Perfect Negotiation para manejar colisiones de ofertas. El usuario activa cámara/micrófono desde el navegador; las pistas se adjuntan a la conexión ya creada según el flujo del cliente.") ,
          PageBreak()]

story += [P("3. Envío de archivos","H2X"),
          P("El canal <font name='Courier'>files</font> es confiable y ordenado. El emisor calcula SHA-256, anuncia nombre, tipo y tamaño, transmite fragmentos binarios y finaliza el envío. El código aplica contrapresión consultando <font name='Courier'>bufferedAmount</font> para evitar acumular demasiado contenido. El receptor reúne los fragmentos, comprueba tamaño e integridad y habilita descarga o reproducción."),
          Diagram("file",height=190), P("Figura 4. Secuencia de transferencia y verificación. Fuente: docs/uml/04-secuencia-archivo.puml.","CaptionX"),
          P("El canal DataChannel de archivos no debe confundirse con subir el archivo a un servidor HTTP: en la ruta mostrada, el contenido se intercambia entre navegadores por WebRTC. Si la conexión se corta, la transferencia puede quedar incompleta y se debe volver a enviar.") ,
          P("4. Estados y recuperación","H2X"), Diagram("states",height=190),
          P("Figura 5. Estados simplificados de una PeerConnection. Fuente: docs/uml/05-estados-conexion.puml.","CaptionX"),
          P("La interfaz diferencia conexión en curso de conexión establecida. Una desconexión temporal puede recuperarse; una falla puede activar reinicio ICE. Al salir de la sala, el navegador cierra sus PeerConnections y el servidor distribuye peer-left.") ,
          PageBreak()]

story += [P("5. El reto de cuatro participantes","H2X"), Diagram("mesh",height=210),
          P("Figura 6. En una malla de cuatro, cada participante tiene tres enlaces con pares y existen seis conexiones. Fuente: docs/uml/06-secuencia-entrada-sala-reto.puml.","CaptionX"),
          P("La malla distribuye medios directamente entre pares. Al crecer la sala, cada navegador debe subir varias copias de su flujo, lo que aumenta consumo de ancho de banda y CPU. El código también incluye la prueba automatizada <font name='Courier'>app/test/malla-4.mjs</font>, que comprueba conexiones y mensajes entre cuatro pares simulados. La captura real del reto se presenta más adelante; no es la salida de ese script automatizado."),
          P("6. Decisiones técnicas","H2X"),
          table([["Decisión","Razón en el proyecto","Límite"],["Dos nodos Node.js","Permite demostrar dos instancias independientes y federación entre servicios Docker.","Las salas son memoria local; el estado se pierde al reiniciar."],["Red bridge Docker","DNS interno por nombre de servicio y comunicación privada entre contenedores.","No sustituye reglas de firewall ni TLS hacia usuarios remotos."],["WebRTC P2P en malla","Evita transportar medios y archivos por el servidor de señalización.","El costo de subida por navegador aumenta con cada participante."],["WebSocket para señalización","Mensajes JSON de control y reenvío de eventos entre nodos.","Depende de que ambos nodos y la federación estén disponibles."],["DataChannel para chat/archivos","Comunicación directa entre pares y transferencia binaria ordenada.","Si la ruta P2P no abre, el canal no transporta contenido."],["Caddy y TURN opcional","HTTPS para otros equipos y relay de conectividad para algunos NAT.","TURN requiere configuración y credenciales seguras."]],[1.35*inch,3.1*inch,2.55*inch]),
          PageBreak()]

story += [P("7. Problemas encontrados y soluciones documentadas","H2X"),
          table([["Problema","Solución registrada"],["La cámara integrada del PC no funcionaba durante la sesión de trabajo.","Se usó la cámara del iPhone mediante Ninja y OBS, según la bitácora."],["El indicador de pantalla compartida no se ocultaba correctamente.","Se ajustó la regla CSS de .off para cubrir también .tile.screen en app/public/style.css."],["Se requería comprobar conversación entre nodos.","La captura existente muestra el mensaje en las dos ventanas y ambos participantes conectados."],["El enlace entre contenedores depende de direcciones estables.","Compose configura PEER_ID y PEER_URL con nombres DNS nodo1/nodo2 en la red bridge."]],[2.45*inch,4.55*inch]),
          P("La bitácora también declara apoyo de Claude y ChatGPT para dudas de código y para corregir el indicador de pantalla compartida, y de Codex para organizar la documentación. Se conserva esa declaración en la bitácora del proyecto.") ,
          P("8. Evidencias disponibles","H2X"), P("Conexión y chat entre nodo1 y nodo2","DiagramTitleX"),
          image(ASSETS / "prueba mensaje.png",maxh=3.1*inch),
          P("Figura 7. Captura existente: participantes conectados en nodos distintos y mensaje visible en ambos chats.","CaptionX"),
          PageBreak()]

story += [P("Evidencia de transferencia y medios","H2X"),
          image(ASSETS / "prueba 2.2-25m.jpeg",maxh=3.05*inch),
          P("Figura 8. Transferencia identificada en la captura como 25 MB; se observa el progreso y el resultado en la interfaz.","CaptionX"),
          image(ASSETS / "prueba 3-mp3.jpeg",maxh=2.6*inch),
          P("Figura 9. Captura de reproducción de audio recibido.","CaptionX"),
          PageBreak(),
          P("Evidencia de reproducción y errores","H2X"),
          image(ASSETS / "prueba 4-mp4jpeg.jpeg",maxh=3.1*inch),
          P("Figura 10. Captura de reproducción o vista previa de un video recibido.","CaptionX"),
          image(ASSETS / "prueba 7-conexionerdida.jpeg",maxh=2.6*inch),
          P("Figura 11. Estado de desconexión mostrado por la aplicación; representa una condición de error, no una llamada exitosa.","CaptionX"),
          PageBreak(),
          P("Evidencia de pantalla compartida","H2X"),
          image(ASSETS / "reto compartir pantalla.png",maxh=4.7*inch),
          P("Figura 12. El emisor indica que comparte su pantalla; el otro navegador muestra la pantalla remota y ambos participantes aparecen conectados. La misma captura muestra archivos recibidos con integridad verificada, incluido uno de 180 MB.","CaptionX"),
          P("Esta captura confirma la pantalla compartida entre los navegadores de nodo1 y nodo2.","BodyLeftX"),
          PageBreak(),
          P("Evidencia del reto con cuatro participantes","H2X"),
          image(ASSETS / "reto cuatro participantes.png",maxh=4.8*inch),
          P("Figura 13. Cuatro sesiones aparecen conectadas en la sala; se observan cuatro mosaicos de video y la pantalla compartida activa.","CaptionX"),
          P("La captura demuestra el reto en la interfaz real. Los nombres ana y Luisa aparecen repetidos porque se usaron en más de una sesión; para una exposición más clara, se recomienda usar cuatro nombres distintos.","BodyLeftX"),
          PageBreak(),
          P("Evidencia de Fase 2 por consola","H2X"),
          image(ASSETS / "Fase 2 ejecutada en consola.png",maxh=4.8*inch),
          P("Figura 14. Ejecución de prueba-federacion.js junto a los logs en vivo de nodo1 y nodo2. El resultado termina con ‘Todas las pruebas pasaron’.","CaptionX"),
          P("La prueba verifica entrada de dos clientes en nodos diferentes, descubrimiento de participantes, chat reenviado por federación, oferta/respuesta, ICE, error de destino inexistente y aviso de salida. Esta captura cubre la evidencia de consola de Fase 2.","BodyLeftX"),
          PageBreak(),
          P("Evidencia de la prueba automatizada de cuatro","H2X"),
          image(EVID / "malla-4-resultados-exitosos.png",maxh=1.8*inch),
          P("Figura 15. Recorte de la segunda ejecución de <font name='Courier'>app/test/malla-4.mjs</font>: la malla, el chat, la salida de un participante, glare y el estado estable terminan en OK.","CaptionX"),
          code("node .\\test\\malla-4.mjs\nOK malla completa: 4 participantes, 3 pares por cliente, 6 conexiones\nOK chat por DataChannel y salida de u4 sin afectar los otros enlaces\nOK glare: ambos conectan y quedan en signalingState estable"),
          P("La salida incluye advertencias de Node y de negociación durante glare; las comprobaciones finales de esta segunda ejecución aparecen como OK. La captura completa, que conserva también el primer intento fallido, está en <font name='Courier'>imagenes prueba/prueba automatizada malla-4.png</font>.","BodyLeftX"),
          PageBreak(),
          P("9. Evidencia de infraestructura","H2X"),
          P("La salida guardada de Compose indica nodo1 y nodo2 en estado healthy y proxy activo. La inspección de red registra una red bridge con DNS interno; los extractos de logs muestran ambos nodos escuchando y con la federación activa al 3 de diciembre de 2026."),
          code("docker compose ps\nnodo1  Up (healthy)  0.0.0.0:3001->3000/tcp\nnodo2  Up (healthy)  0.0.0.0:3002->3000/tcp\nproxy  Up            0.0.0.0:8443-8444->8443-8444/tcp"),
          code("[nodo1] conectado a ws://nodo2:3000/federation\n[nodo1] enlace de federación activo con nodo2\n[nodo2] enlace de federación activo con nodo1"),
          P("Los archivos de evidencia de Docker y el JSON de la red están en <font name='Courier'>documentacion/evidencias/</font>. La imagen <font name='Courier'>prueba logs.png</font> muestra la interfaz con señalización desconectada; no es una captura de consola. La captura correcta de la prueba de Fase 2, con el resultado automatizado y los logs de ambos nodos, está incluida en la Figura 14."),
          P("10. Diferencia entre la demostración y la prueba automatizada","H2X"),
          P("La Figura 13 acredita la demostración manual con cuatro sesiones, video y pantalla compartida. La Figura 15 documenta por separado la prueba automatizada <font name='Courier'>app/test/malla-4.mjs</font>, que simula cuatro clientes y comprueba seis conexiones entre pares. La prueba automatizada valida la malla de software; la captura manual demuestra el uso de la interfaz en navegadores.","BodyLeftX"),
          Spacer(1,10), P("Fin del documento","CaptionX")]

def footer(canvas, doc):
    canvas.saveState()
    if doc.page > 1:
        canvas.setStrokeColor(LINE); canvas.line(0.75*inch,0.58*inch,7.75*inch,0.58*inch)
        canvas.setFont("Arial",7.5); canvas.setFillColor(MUTED)
        canvas.drawString(0.75*inch,0.38*inch,"Mensajero WebRTC · Sistemas Distribuidos · UTP")
        canvas.drawRightString(7.75*inch,0.38*inch,str(doc.page))
    canvas.restoreState()

doc=SimpleDocTemplate(str(OUT), pagesize=letter, rightMargin=.75*inch, leftMargin=.75*inch,
                      topMargin=.65*inch, bottomMargin=.78*inch,
                      title="Documento final - Mensajero WebRTC",
                      author="Estiven Muñoz Montoya", subject="Sistemas Distribuidos")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(OUT)
