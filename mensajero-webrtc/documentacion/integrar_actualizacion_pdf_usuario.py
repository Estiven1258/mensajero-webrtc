from pathlib import Path
from xml.sax.saxutils import escape

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Image, Preformatted

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(r"C:\Users\Estiven\Downloads\Documento_final_Mensajero_WebRTC.pdf")
SCREENSHOT = ROOT / "documentacion" / "evidencias" / "malla-4-resultados-exitosos.png"
FULL_SCREENSHOT = ROOT / "documentacion" / "capturas" / "pruebas" / "prueba automatizada malla-4.png"
TMP = ROOT / "tmp" / "pdfs" / "actualizacion-usuario.pdf"
OUTPUT = ROOT / "output" / "pdf" / "Documento_final_Mensajero_WebRTC_integrado.pdf"
TMP.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

FONT_DIR = Path(r"C:\Windows\Fonts")
pdfmetrics.registerFont(TTFont("TimesX", str(FONT_DIR / "times.ttf")))
pdfmetrics.registerFont(TTFont("TimesBoldX", str(FONT_DIR / "timesbd.ttf")))
pdfmetrics.registerFont(TTFont("TimesItalicX", str(FONT_DIR / "timesi.ttf")))
pdfmetrics.registerFontFamily("TimesX", normal="TimesX", bold="TimesBoldX", italic="TimesItalicX", boldItalic="TimesBoldX")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleX", fontName="TimesBoldX", fontSize=14, leading=18, spaceAfter=9, textColor=colors.black))
styles.add(ParagraphStyle(name="BodyX", fontName="TimesX", fontSize=10.5, leading=15, alignment=TA_JUSTIFY, spaceAfter=7, textColor=colors.black))
styles.add(ParagraphStyle(name="BulletX", fontName="TimesX", fontSize=10.5, leading=15, leftIndent=17, firstLineIndent=-10, alignment=TA_JUSTIFY, spaceAfter=5, textColor=colors.black))
styles.add(ParagraphStyle(name="CaptionX", fontName="TimesItalicX", fontSize=9, leading=12, alignment=TA_CENTER, spaceBefore=4, spaceAfter=8, textColor=colors.black))
styles.add(ParagraphStyle(name="CodeX", fontName="Courier", fontSize=8.3, leading=11.3, textColor=colors.black))

story = [
    Paragraph("entrada de la aplicación con la señalización desconectada; no se presenta como captura de consola ni como salida de <font name='Courier'>wscat</font>.", styles["BodyX"]),
    Paragraph("19. Evidencia pendiente", styles["TitleX"]),
    Paragraph("La observación del borrador sobre la falta de captura de <font name='Courier'>app/test/malla-4.mjs</font> queda subsanada: la Figura 17, en la página siguiente, documenta la segunda ejecución exitosa. Los pendientes que siguen son otros:", styles["BodyX"]),
    Paragraph("• Las cuatro sesiones de la Figura 16 se abrieron desde un mismo equipo con una sola cámara (iPhone vía Ninja y OBS); no hay captura con cuatro cámaras o personas distintas.", styles["BulletX"]),
    Paragraph("• El audio de las llamadas no se puede comprobar en una captura estática; las Figuras 14 y 16 evidencian video, no audio.", styles["BulletX"]),
    Paragraph("• La captura <i>prueba camara.png</i> muestra la interfaz con «Sin cámara» y no se usa como evidencia de transmisión.", styles["BulletX"]),
    Paragraph("La captura de <i>prueba logs.png</i> mencionada en la página anterior corresponde a la interfaz desconectada; la evidencia de consola de Fase 2 está en la Figura 13.", styles["BodyX"]),
    PageBreak(),
    Paragraph("ANEXO DE ACTUALIZACIÓN DE EVIDENCIA", styles["TitleX"]),
    Paragraph("La prueba automática se ejecutó desde la carpeta <font name='Courier'>app</font> con <font name='Courier'>node .\\test\\malla-4.mjs</font>. En la segunda ejecución, después de ajustar la espera de estabilidad, todas las comprobaciones terminaron en OK.", styles["BodyX"]),
    Image(str(SCREENSHOT), width=6.65*inch, height=1.20*inch),
    Paragraph("Figura 17. Recorte de la segunda ejecución exitosa de la prueba automatizada de la malla de cuatro.", styles["CaptionX"]),
    Preformatted(
        "OK malla completa: 4 participantes; 3 conexiones por participante; 6 conexiones\n"
        "OK el mensaje llegó a los otros tres por DataChannel\n"
        "OK al salir u4, los otros tres siguieron conectados\n"
        "OK glare: ambos conectan y terminan en signalingState estable",
        styles["CodeX"]
    ),
    Spacer(1, 7),
    Paragraph("Durante glare aparece una advertencia de negociación; el propio registro la marca como benigna y la comprobación final confirma estado estable. La captura completa con ambos intentos se conserva en <font name='Courier'>imagenes prueba/prueba automatizada malla-4.png</font>; la figura muestra el recorte de la ejecución final exitosa.", styles["BodyX"]),
]

def footer_number(number):
    def draw(canvas, doc):
        canvas.saveState()
        canvas.setFont("TimesX", 10)
        canvas.drawCentredString(letter[0]/2, 35, str(number))
        canvas.restoreState()
    return draw

doc = SimpleDocTemplate(str(TMP), pagesize=letter, leftMargin=0.95*inch, rightMargin=0.95*inch,
                        topMargin=0.75*inch, bottomMargin=0.72*inch,
                        title="Actualización de evidencias - Mensajero WebRTC",
                        author="Estiven Muñoz Montoya")
doc.build(story, onFirstPage=footer_number(21), onLaterPages=footer_number(22))

source_reader = PdfReader(str(SOURCE))
update_reader = PdfReader(str(TMP))
if len(source_reader.pages) != 21 or len(update_reader.pages) != 2:
    raise RuntimeError(f"Unexpected page count: source={len(source_reader.pages)}, update={len(update_reader.pages)}")

writer = PdfWriter()
for page in source_reader.pages[:20]:
    writer.add_page(page)
for page in update_reader.pages:
    writer.add_page(page)
if source_reader.metadata:
    writer.add_metadata({k: str(v) for k, v in source_reader.metadata.items() if isinstance(k, str) and isinstance(v, (str, int, float))})
writer.add_metadata({"/Title": "Documento final: Mensajero WebRTC - actualizado", "/Author": "Estiven Muñoz Montoya"})
with OUTPUT.open("wb") as f:
    writer.write(f)
print(OUTPUT)
