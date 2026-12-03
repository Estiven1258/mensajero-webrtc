from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, Paragraph, Preformatted, SimpleDocTemplate, Spacer


ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(r"C:\Users\Estiven\Downloads\Documento_final_Mensajero_WebRTC_1.pdf")
SCREENSHOT = ROOT / "documentacion" / "capturas" / "pruebas" / "prueba automatizada malla-4.png"
TEMP_INFRA = ROOT / "tmp" / "pdfs" / "pagina_infraestructura.pdf"
TEMP_ANNEX = ROOT / "tmp" / "pdfs" / "pagina_anexo.pdf"
OUTPUT = ROOT / "output" / "pdf" / "Documento_final_Mensajero_WebRTC_final.pdf"
TEMP_INFRA.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

fonts = Path(r"C:\Windows\Fonts")
pdfmetrics.registerFont(TTFont("ArialDoc", str(fonts / "arial.ttf")))
pdfmetrics.registerFont(TTFont("ArialDocBold", str(fonts / "arialbd.ttf")))
pdfmetrics.registerFont(TTFont("ArialDocItalic", str(fonts / "ariali.ttf")))
pdfmetrics.registerFontFamily("ArialDoc", normal="ArialDoc", bold="ArialDocBold", italic="ArialDocItalic", boldItalic="ArialDocBold")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="BodyDoc", fontName="ArialDoc", fontSize=9.6, leading=13.2,
                          alignment=TA_JUSTIFY, spaceAfter=6, textColor=colors.black))
styles.add(ParagraphStyle(name="HeadDoc", fontName="ArialDocBold", fontSize=12, leading=15,
                          spaceBefore=3, spaceAfter=6, textColor=colors.black))
styles.add(ParagraphStyle(name="AppendixDoc", fontName="ArialDocBold", fontSize=14, leading=18,
                          alignment=TA_CENTER, spaceAfter=9, textColor=colors.black))
styles.add(ParagraphStyle(name="CaptionDoc", fontName="ArialDocItalic", fontSize=8.8, leading=11,
                          alignment=TA_CENTER, spaceBefore=3, spaceAfter=8, textColor=colors.black))
styles.add(ParagraphStyle(name="CodeDoc", fontName="Courier", fontSize=8.1, leading=10.5,
                          leftIndent=8, rightIndent=8, borderColor=colors.lightgrey,
                          borderWidth=0.5, borderPadding=6, backColor=colors.whitesmoke,
                          spaceBefore=3, spaceAfter=8, textColor=colors.black))


def page_footer(number):
    def draw(canvas, doc):
        canvas.saveState()
        canvas.setFont("ArialDoc", 9)
        canvas.drawCentredString(letter[0] / 2, 28, str(number))
        canvas.restoreState()
    return draw


story = [
    Paragraph("mediante Ninja a OBS como cámara virtual; por eso los cuatro videos son los de una misma cámara. La captura tampoco permite comprobar el audio.", styles["BodyDoc"]),
    Paragraph("18. Evidencia de infraestructura", styles["HeadDoc"]),
    Paragraph("La salida guardada de Compose indica nodo1 y nodo2 en estado <i>healthy</i> y el proxy activo. La inspección de red registra una red bridge con DNS interno; los extractos de logs muestran ambos nodos escuchando y con la federación activa.", styles["BodyDoc"]),
    Preformatted(
        "docker compose ps\n"
        "nodo1 Up (healthy) 0.0.0.0:3001-&gt;3000/tcp\n"
        "nodo2 Up (healthy) 0.0.0.0:3002-&gt;3000/tcp\n"
        "proxy Up 0.0.0.0:8443-8444-&gt;8443-8444/tcp\n\n"
        "[nodo1] conectado a ws://nodo2:3000/federation\n"
        "[nodo1] enlace de federación activo con nodo2\n"
        "[nodo2] enlace de federación activo con nodo1",
        styles["CodeDoc"]
    ),
]

doc = SimpleDocTemplate(str(TEMP_INFRA), pagesize=letter, leftMargin=0.82*inch, rightMargin=0.82*inch,
                        topMargin=0.62*inch, bottomMargin=0.55*inch,
                        title="Páginas ajustadas - Mensajero WebRTC")
doc.build(story, onFirstPage=page_footer(21))

story = [
    Paragraph("ANEXO DE ACTUALIZACIÓN DE EVIDENCIA", styles["AppendixDoc"]),
    Paragraph("La prueba automática se ejecutó desde la carpeta <font name='Courier'>app</font> con <font name='Courier'>node .\\test\\malla-4.mjs</font>. La imagen muestra completa la consola que compartiste: incluye el primer intento y la ejecución posterior, en la que todas las comprobaciones terminaron en OK.", styles["BodyDoc"]),
    Spacer(1, 3),
    Image(str(SCREENSHOT), width=6.55*inch, height=6.55*inch*1031/1919),
    Paragraph("Figura 17. Ejecución exitosa de la prueba automatizada de la malla de cuatro.", styles["CaptionDoc"]),
    Preformatted(
        "OK malla completa: 4 participantes; 3 conexiones por participante; 6 conexiones\n"
        "OK el mensaje llegó a los otros tres por DataChannel\n"
        "OK al salir u4, los otros tres siguieron conectados\n"
        "OK glare: ambos conectan y terminan en signalingState estable",
        styles["CodeDoc"]
    ),
    Paragraph("La primera ejecución falló en la comprobación final del estado estable tras glare; en la ejecución siguiente, la prueba confirmó que ambos pares terminaron en estado estable.", styles["BodyDoc"]),
]

doc = SimpleDocTemplate(str(TEMP_ANNEX), pagesize=letter, leftMargin=0.72*inch, rightMargin=0.72*inch,
                        topMargin=0.55*inch, bottomMargin=0.52*inch,
                        title="Páginas ajustadas - Mensajero WebRTC")
doc.build(story, onFirstPage=page_footer(22))

source = PdfReader(str(SOURCE))
infra = PdfReader(str(TEMP_INFRA))
annex = PdfReader(str(TEMP_ANNEX))
if len(source.pages) != 22 or len(infra.pages) != 1 or len(annex.pages) != 1:
    raise RuntimeError(f"Unexpected page count: source={len(source.pages)}, infra={len(infra.pages)}, annex={len(annex.pages)}")

writer = PdfWriter()
for page in source.pages[:20]:
    writer.add_page(page)
writer.add_page(infra.pages[0])
writer.add_page(annex.pages[0])

if source.metadata:
    writer.add_metadata({k: str(v) for k, v in source.metadata.items() if isinstance(k, str) and isinstance(v, (str, int, float))})
writer.add_metadata({"/Title": "Documento final: Mensajero WebRTC", "/Author": "Estiven Muñoz Montoya"})
with OUTPUT.open("wb") as stream:
    writer.write(stream)
print(OUTPUT)
