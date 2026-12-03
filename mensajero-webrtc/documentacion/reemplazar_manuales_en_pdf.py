from pathlib import Path
import json
import re

from docx import Document
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image, KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate,
    Spacer, Table, TableStyle
)


ROOT = Path(__file__).resolve().parents[1]
DOCX_SOURCE = Path(r"C:\Users\Estiven\Downloads\Manual_Tecnico_y_Usuario_Mensajero_WebRTC_resumido.docx")
PDF_SOURCE = Path(r"C:\Users\Estiven\Downloads\Documento_final_Mensajero_WebRTC_integrado_v2_definitivo.pdf")
EVIDENCE_JSON = ROOT / "documentacion" / "evidencias" / "docker-network-inspect.json"
TMP = ROOT / "tmp" / "pdfs" / "manuales_reemplazo.pdf"
ASSETS = ROOT / "tmp" / "pdfs" / "docx_assets_final"
OUTPUT = ROOT / "output" / "pdf" / "Documento_final_Mensajero_WebRTC_manual_tecnico_usuario_actualizado.pdf"
ASSETS.mkdir(parents=True, exist_ok=True)
TMP.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.parent.mkdir(parents=True, exist_ok=True)


def extract_docx_images():
    document = Document(str(DOCX_SOURCE))
    result = {}
    for rel_id, part in document.part.related_parts.items():
        if part.content_type.startswith("image/"):
            ext = part.content_type.split("/")[-1].replace("jpeg", "jpg")
            path = ASSETS / f"{rel_id}.{ext}"
            path.write_bytes(part.blob)
            result[rel_id] = path
    return document, result


docx, image_paths = extract_docx_images()
if len(image_paths) != 16:
    raise RuntimeError(f"Expected 16 source images, found {len(image_paths)}")


font_dir = Path(r"C:\Windows\Fonts")
pdfmetrics.registerFont(TTFont("ArialManual", str(font_dir / "arial.ttf")))
pdfmetrics.registerFont(TTFont("ArialManualBold", str(font_dir / "arialbd.ttf")))
pdfmetrics.registerFont(TTFont("ArialManualItalic", str(font_dir / "ariali.ttf")))
pdfmetrics.registerFontFamily("ArialManual", normal="ArialManual", bold="ArialManualBold",
                              italic="ArialManualItalic", boldItalic="ArialManualBold")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="ManualTitle", fontName="ArialManualBold", fontSize=15,
                          leading=19, spaceAfter=7, textColor=colors.black))
styles.add(ParagraphStyle(name="ManualPart", fontName="ArialManualBold", fontSize=9.5,
                          leading=12, spaceAfter=4, textColor=colors.black))
styles.add(ParagraphStyle(name="ManualH2", fontName="ArialManualBold", fontSize=11.5,
                          leading=14, spaceBefore=4, spaceAfter=4, textColor=colors.black))
styles.add(ParagraphStyle(name="ManualBody", fontName="ArialManual", fontSize=9.4,
                          leading=13, alignment=TA_JUSTIFY, spaceAfter=5, textColor=colors.black))
styles.add(ParagraphStyle(name="ManualStep", fontName="ArialManual", fontSize=9.4,
                          leading=13, leftIndent=12, firstLineIndent=-12, spaceAfter=4,
                          textColor=colors.black))
styles.add(ParagraphStyle(name="ManualCaption", fontName="ArialManualItalic", fontSize=8.2,
                          leading=10, alignment=TA_CENTER, spaceBefore=2, spaceAfter=5,
                          textColor=colors.black))
styles.add(ParagraphStyle(name="ManualCode", fontName="Courier", fontSize=7.2,
                          leading=9, leftIndent=7, rightIndent=7, borderColor=colors.lightgrey,
                          borderWidth=0.4, borderPadding=5, backColor=colors.whitesmoke,
                          spaceBefore=2, spaceAfter=5, textColor=colors.black))
styles.add(ParagraphStyle(name="SmallBody", fontName="ArialManual", fontSize=8.5,
                          leading=11, alignment=TA_LEFT, spaceAfter=2, textColor=colors.black))


def pic(rel_id, max_width, max_height):
    path = image_paths[rel_id]
    from PIL import Image as PILImage
    with PILImage.open(path) as source:
        width, height = source.size
    scale = min(max_width / width, max_height / height)
    return Image(str(path), width=width * scale, height=height * scale)


def caption(label, text):
    return Paragraph(f"<b>{label}</b> {text}", styles["ManualCaption"])


def image_cell(rel_id, label, text, width=3.12*inch, height=1.67*inch):
    return [pic(rel_id, width, height), caption(label, text)]


def footer_for(page_number):
    def draw(canvas, document):
        canvas.saveState()
        canvas.setFont("ArialManual", 9)
        canvas.drawCentredString(letter[0] / 2, 25, str(page_number))
        canvas.restoreState()
    return draw


story = []

# Replacement physical page 5: build and startup evidence.
story += [
    Paragraph("PARTE I. MANUAL TÉCNICO", styles["ManualPart"]),
    Paragraph("2. Requisitos y puesta en marcha", styles["ManualTitle"]),
    Paragraph("La aplicación usa dos nodos Node.js (nodo1 y nodo2) en contenedores Docker, federados por WebSocket. Los navegadores negocian conexiones WebRTC directas mediante SDP e ICE; por ellas viajan audio, video, chat y archivos. Caddy publica HTTPS en los puertos 8443 y 8444; Coturn es opcional.", styles["ManualBody"]),
    Paragraph("Requisitos: Docker Desktop o Docker Engine con Compose v2, un navegador moderno y Node.js 20 o superior para las pruebas de consola.", styles["ManualBody"]),
    Paragraph("Paso 1. Desde la raíz del repositorio (donde está <font name='Courier'>docker-compose.yml</font>), abre PowerShell y ejecuta:", styles["ManualStep"]),
    Preformatted("docker compose up --build", styles["ManualCode"]),
    pic("rId8", 6.45*inch, 0.85*inch),
    caption("MT-1.", "Comando de arranque."),
    Paragraph("Paso 2. Espera a que las imágenes aparezcan como <b>Built</b>, ambos nodos indiquen que escuchan en el puerto 3000 y se muestre el enlace de federación activo entre ellos.", styles["ManualBody"]),
    pic("rId9", 6.45*inch, 3.62*inch),
    caption("MT-2.", "Construcción de imágenes y logs de arranque con la federación activa."),
    Paragraph("Mantén esta terminal abierta durante la demostración para que Compose siga ejecutándose.", styles["ManualBody"]),
    PageBreak(),
]

# Replacement physical page 6: service health and network inspection.
story += [
    Paragraph("3. Servicios, puertos y almacenamiento", styles["ManualTitle"]),
    Paragraph("Paso 3. Abre otra terminal desde la raíz del repositorio y ejecuta <font name='Courier'>docker compose ps</font>. Comprueba que nodo1 y nodo2 estén <i>Up (healthy)</i> y que el proxy esté activo. Los puertos del host son 3001, 3002, 8443 y 8444.", styles["ManualBody"]),
    pic("rId10", 6.45*inch, 2.15*inch),
    caption("MT-3.", "Estado de nodo1, nodo2 y proxy."),
    Paragraph("Paso 4. Lista las redes y verifica cuál usa el proyecto:", styles["ManualStep"]),
    Preformatted("docker network ls\ndocker network inspect mensajero-webrtc_red-mensajero", styles["ManualCode"]),
    pic("rId11", 6.45*inch, 1.55*inch),
    caption("MT-4.", "La captura muestra la red bridge y el comando de inspección; el resultado JSON guardado se resume debajo."),
]
network = json.loads(EVIDENCE_JSON.read_text(encoding="utf-8"))[0]
containers = network.get("Containers", {})
network_lines = [
    f"Nombre: {network.get('Name')}",
    f"Driver: {network.get('Driver')} | Subred: {network.get('IPAM', {}).get('Config', [{}])[0].get('Subnet', network.get('Subnet'))} | Gateway: {network.get('IPAM', {}).get('Config', [{}])[0].get('Gateway', network.get('Gateway'))}",
    "Contenedores conectados:",
]
for name, info in containers.items():
    network_lines.append(f"  {name}: {info.get('IPv4Address')}")
story += [
    Preformatted("\n".join(network_lines), styles["ManualCode"]),
    Paragraph("El campo <font name='Courier'>Driver</font> debe decir <b>bridge</b>. En <font name='Courier'>Containers</font> aparecen los servicios conectados. Las direcciones IP pueden cambiar en otros arranques; los contenedores se comunican por nombre.", styles["ManualBody"]),
]
service_rows = [
    [Paragraph("Elemento", styles["SmallBody"]), Paragraph("Función y detalle", styles["SmallBody"])],
    ["nodo1 / nodo2", "HTTP, WebSocket y señalización; puerto 3000 interno, 3001/3002 en el host."],
    ["proxy Caddy", "HTTPS/WSS a nodo1 en 8443 y nodo2 en 8444."],
    ["red-mensajero", "Red bridge con DNS interno por nombre de servicio."],
    ["Coturn", "Relay TURN opcional para redes que no logran conexión directa."],
    ["Volúmenes", "Persisten datos y configuración del proxy; las salas quedan en memoria."],
]
service_table = Table(service_rows, colWidths=[1.55*inch, 4.8*inch], repeatRows=1, hAlign="CENTER")
service_table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E9EEF5")),
    ("FONTNAME", (0, 0), (-1, 0), "ArialManualBold"),
    ("FONTNAME", (0, 1), (-1, -1), "ArialManual"),
    ("FONTSIZE", (0, 0), (-1, -1), 7.8), ("LEADING", (0, 0), (-1, -1), 9.5),
    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#8290A0")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 5),
    ("RIGHTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 3),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
]))
story += [service_table, PageBreak()]

# Replacement physical page 7: automated evidence and stopping services.
story += [
    Paragraph("Verificación de la federación y la malla de cuatro", styles["ManualTitle"]),
    Paragraph("Desde la raíz del proyecto, ejecuta la prueba de federación. Comprueba el ingreso a sala, chat, oferta e ICE, error de destino y salida de un par entre nodos. Debe terminar con el mensaje «Todas las pruebas pasaron».", styles["ManualBody"]),
    Preformatted("docker compose exec nodo1 node scripts/prueba-federacion.js ws://nodo1:3000/ws ws://nodo2:3000/ws", styles["ManualCode"]),
    Paragraph("Para la malla de cuatro, cambia a la carpeta <font name='Courier'>app</font> y ejecuta:", styles["ManualBody"]),
    Preformatted("cd .\\app\nnode .\\test\\malla-4.mjs", styles["ManualCode"]),
    Paragraph("La prueba comprueba seis conexiones (tres por participante), entrega de mensajes por DataChannel, salida de un participante y resolución del glare. En la captura se ven dos intentos: el primero falló en la comprobación final de estabilidad y el segundo terminó con todas las comprobaciones en OK.", styles["ManualBody"]),
]
test_cells = [[
    image_cell("rId12", "MT-5.", "Prueba de federación entre nodos.", 3.05*inch, 1.62*inch),
    image_cell("rId13", "MT-6.", "Prueba automatizada de la malla de cuatro.", 3.05*inch, 1.62*inch),
]]
test_table = Table(test_cells, colWidths=[3.18*inch, 3.18*inch], hAlign="CENTER")
test_table.setStyle(TableStyle([
    ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 2),
    ("RIGHTPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 2),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
]))
story += [
    test_table,
    Spacer(1, 4),
    Paragraph("Para detener el servicio en primer plano, pulsa <b>Ctrl+C</b> en la terminal de Compose. Si se inició en segundo plano, usa <font name='Courier'>docker compose down</font>. Las salas y sus miembros se guardan en memoria; después de reiniciar un nodo, los participantes deben volver a entrar.", styles["ManualBody"]),
    PageBreak(),
]

# Replacement physical page 8: code map and how to read it.
story += [
    Paragraph("4. Mapa del código", styles["ManualTitle"]),
    Paragraph("La tabla ubica las piezas principales. Para seguir una llamada, empieza por la interfaz, observa el intercambio de señalización y termina en la conexión entre pares.", styles["ManualBody"]),
]
code_rows = [
    [Paragraph("Ruta clave", styles["SmallBody"]), Paragraph("Responsabilidad", styles["SmallBody"])],
    ["app/src/server.js", "Salas, señalización y federación de los dos nodos."],
    ["app/public/js/peer.js", "Una RTCPeerConnection por participante; oferta, respuesta, ICE y DataChannels."],
    ["app/public/js/files.js", "Archivos en fragmentos de 16 KiB, contrapresión y verificación SHA-256."],
    ["docker-compose.yml", "Servicios de los nodos, red bridge, proxy y perfil TURN opcional."],
    ["proxy/Caddyfile", "Rutas HTTPS/WSS de entrada a nodo1 y nodo2."],
]
code_table = Table(code_rows, colWidths=[2.25*inch, 4.1*inch], repeatRows=1, hAlign="CENTER")
code_table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E9EEF5")),
    ("FONTNAME", (0, 0), (-1, 0), "ArialManualBold"),
    ("FONTNAME", (0, 1), (-1, -1), "ArialManual"),
    ("FONTSIZE", (0, 0), (-1, -1), 8.6), ("LEADING", (0, 0), (-1, -1), 11),
    ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#8290A0")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 5),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
]))
story += [
    code_table,
    Spacer(1, 9),
    Paragraph("5. Separación entre señalización y medios", styles["ManualH2"]),
    Paragraph("Los navegadores usan WebSocket para intercambiar eventos de sala y negociar SDP e ICE; si están en nodos distintos, los servidores reenvían esos mensajes por la federación. Una vez establecida la conexión, audio y video viajan por WebRTC cifrado (DTLS-SRTP), mientras el chat y los archivos usan RTCDataChannel sobre SCTP/DTLS. El servidor coordina la negociación, no transporta esos medios y datos.", styles["ManualBody"]),
    Paragraph("Flujo para localizar un problema: si alguien no aparece, revisa la sala y la señalización; si aparece pero la llamada no conecta, revisa SDP/ICE; si falla un archivo, revisa <font name='Courier'>files.js</font>; si los nodos no se encuentran, revisa la red y las variables de Compose.", styles["ManualBody"]),
    Paragraph("Las salas se mantienen en memoria. No compartas archivos <font name='Courier'>.env</font> ni credenciales TURN.", styles["ManualBody"]),
    PageBreak(),
]

# Replacement physical page 10: joining a room.
story += [
    Paragraph("PARTE II. MANUAL DE USUARIO", styles["ManualPart"]),
    Paragraph("6. Entrar a una sala", styles["ManualTitle"]),
    Paragraph("1. Comprueba que nodo1 y nodo2 estén <i>healthy</i> (consulta el paso 3 del manual técnico). 2. En el mismo equipo abre <font name='Courier'>http://localhost:3001</font> para nodo1 o <font name='Courier'>http://localhost:3002</font> para nodo2. Desde otro dispositivo, usa la dirección HTTPS publicada por Caddy. 3. Escribe tu nombre y el mismo identificador de sala que usarán los demás. 4. Pulsa <b>Entrar</b>. 5. Confirma que la señalización indique OK y que los demás participantes aparezcan conectados.", styles["ManualBody"]),
]
entry_table = Table([[
    image_cell("rId14", "MU-1.", "Formulario: escribe el nombre y la sala.", 3.1*inch, 1.7*inch),
    image_cell("rId15", "MU-2.", "Después de entrar, revisa que los dos participantes figuren conectados.", 3.1*inch, 1.7*inch),
]], colWidths=[3.2*inch, 3.2*inch], hAlign="CENTER")
entry_table.setStyle(TableStyle([
    ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 2),
    ("RIGHTPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 2),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
]))
story += [
    entry_table,
    Spacer(1, 5),
    Paragraph("Si la página muestra «señalización desconectada», espera a que el servicio arranque y revisa que los nodos estén saludables antes de continuar. <font name='Courier'>localhost</font> funciona solo en el mismo equipo; para otro dispositivo se necesita acceder por HTTPS.", styles["ManualBody"]),
    PageBreak(),
]

# Replacement physical page 11: chat and files.
story += [
    Paragraph("7. Chat y archivos", styles["ManualTitle"]),
    Paragraph("Chat. Escribe el mensaje en el campo inferior y pulsa <b>Enviar</b>. El mensaje debe aparecer en las ventanas de los participantes conectados a la sala.", styles["ManualBody"]),
    pic("rId16", 6.45*inch, 2.95*inch),
    caption("MU-3.", "El mensaje de prueba se muestra en ambos chats."),
    Paragraph("Archivos. 1. Elige el destinatario o «Todos los conectados». 2. Pulsa <b>Seleccionar archivo</b> y elige el archivo. 3. Pulsa <b>Enviar archivo</b> y mantén abierta la pestaña hasta que termine la barra de progreso. 4. En el receptor, descarga el archivo o abre la vista previa de audio, imagen o video. La interfaz indica si la integridad se verificó; si la transferencia se interrumpe, vuelve a enviarlo.", styles["ManualBody"]),
]
files_table = Table([[
    image_cell("rId17", "MU-4.", "Selección y descarga de un archivo de 25 MB.", 3.1*inch, 1.7*inch),
    image_cell("rId18", "MU-5.", "Reproducción de audio recibido.", 3.1*inch, 1.7*inch),
]], colWidths=[3.2*inch, 3.2*inch], hAlign="CENTER")
files_table.setStyle(TableStyle([
    ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 2),
    ("RIGHTPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 2),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
]))
story += [files_table, PageBreak()]

# Replacement physical page 12: calls, screen sharing, four participants and recovery.
story += [
    Paragraph("8. Llamada, pantalla compartida y salida", styles["ManualTitle"]),
    Paragraph("Llamada. Pulsa <b>Iniciar llamada</b> y permite el uso de cámara y micrófono. Usa <b>Silenciar</b> o <b>Apagar cámara</b> para controlar tus pistas; pulsa <b>Colgar</b> para terminar.", styles["ManualBody"]),
    Paragraph("Pantalla compartida. Pulsa <b>Compartir pantalla</b> y elige la pantalla, ventana o pestaña en el selector del navegador. Solo una persona comparte a la vez; espera a que termine la transmisión activa.", styles["ManualBody"]),
    Paragraph("Sala de cuatro. Al entrar cuatro participantes, cada uno puede ver a los otros tres. La evidencia muestra dos participantes por nodo; los videos repetidos corresponden a una sola cámara virtual.", styles["ManualBody"]),
]
call_grid = Table([
    [image_cell("rId19", "MU-6.", "Llamada entre los dos nodos.", 3.05*inch, 1.55*inch),
     image_cell("rId20", "MU-7.", "Pantalla compartida en la sala.", 3.05*inch, 1.55*inch)],
    [image_cell("rId21", "MU-8.", "Cuatro participantes conectados antes de iniciar cámara.", 3.05*inch, 1.5*inch),
     image_cell("rId22", "MU-9.", "Videollamada con cuatro participantes y pantalla compartida.", 3.05*inch, 1.5*inch)],
], colWidths=[3.18*inch, 3.18*inch], hAlign="CENTER")
call_grid.setStyle(TableStyle([
    ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 2),
    ("RIGHTPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 1),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
]))
story += [
    call_grid,
    Paragraph("9. Problemas frecuentes y salida", styles["ManualH2"]),
    Paragraph("Si aparece «desconectado», confirma que ambos están en la misma sala y que los nodos siguen saludables; espera unos segundos y, si no se recupera, sal y vuelve a entrar. Si no aparece otro participante, revisa el identificador de sala. Para cámara o micrófono, concede el permiso y usa localhost o HTTPS. Si una transferencia falla, vuelve a enviarla.", styles["ManualBody"]),
]
error_row = Table([[
    image_cell("rId23", "MU-10.", "La captura muestra un estado de error, no una llamada activa.", 3.05*inch, 1.45*inch),
    Paragraph("Para salir, pulsa <b>Salir de la sala</b>. Los demás participantes pueden continuar conectados entre sí.", styles["ManualBody"]),
]], colWidths=[3.18*inch, 3.18*inch], hAlign="CENTER")
error_row.setStyle(TableStyle([
    ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 2),
    ("RIGHTPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 1),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
]))
story += [error_row]


doc = SimpleDocTemplate(str(TMP), pagesize=letter, leftMargin=0.78*inch, rightMargin=0.78*inch,
                        topMargin=0.48*inch, bottomMargin=0.48*inch,
                        title="Reemplazo de manuales", author="Estiven Muñoz Montoya")
footer_numbers = [5, 5, 6, 6, 8, 8, 9]
doc.build(story,
          onFirstPage=footer_for(footer_numbers[0]),
          onLaterPages=lambda canvas, document: footer_for(footer_numbers[min(document.page - 1, len(footer_numbers) - 1)])(canvas, document))

replacement = PdfReader(str(TMP))
if len(replacement.pages) != 7:
    raise RuntimeError(f"Manual replacement must be 7 pages; generated {len(replacement.pages)}")

source = PdfReader(str(PDF_SOURCE))
if len(source.pages) != 28:
    raise RuntimeError(f"Expected 28 source pages, got {len(source.pages)}")
writer = PdfWriter()
for p in source.pages[:4]:
    writer.add_page(p)
for p in replacement.pages[:4]:
    writer.add_page(p)
writer.add_page(source.pages[8])  # Existing components/communication diagram page.
for p in replacement.pages[4:]:
    writer.add_page(p)
for p in source.pages[12:]:
    writer.add_page(p)
if len(writer.pages) != len(source.pages):
    raise RuntimeError(f"Page count changed unexpectedly: {len(writer.pages)}")
if source.metadata:
    writer.add_metadata({k: str(v) for k, v in source.metadata.items()
                         if isinstance(k, str) and isinstance(v, (str, int, float))})
writer.add_metadata({"/Title": "Documento final: Mensajero WebRTC (manuales actualizados)"})
with OUTPUT.open("wb") as stream:
    writer.write(stream)

check = PdfReader(str(OUTPUT))
if len(check.pages) != 28:
    raise RuntimeError("Final PDF page count verification failed")
for idx, term in [(4, "Requisitos y puesta en marcha"), (5, "Servicios, puertos y almacenamiento"),
                  (7, "Mapa del código"), (9, "Entrar a una sala"),
                  (10, "Chat y archivos"), (11, "Llamada, pantalla compartida")]:
    if term not in (check.pages[idx].extract_text() or ""):
        raise RuntimeError(f"Missing expected section in physical page {idx+1}: {term}")
print(OUTPUT)
