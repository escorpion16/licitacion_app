import re
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from pathlib import Path
from pdf2image import convert_from_path
import pytesseract
import os
import shutil

def validate_ruc_format(ruc: str) -> bool:
    """Validación simple de RUC (Ecuador: 13 dígitos)."""
    return bool(re.fullmatch(r"\d{13}", ruc))

def ocr_pdf_to_text(pdf_path:str, dpi: int = 200, lang: str = "spa") -> str:
    """Convierte PDF escaneado a texto con pytesseract"""
    pages = convert_from_path(pdf_path, dpi=dpi)
    text = ""
    for p in pages:
        text += pytesseract.image_to_string(p, lang=lang) + "\n"
    return text

def export_report_pdf(filename: str, title: str, content: str):
    """Exporta un reporte simple a PDF (reportlab)."""
    p = Path(filename)
    c = canvas.Canvas(str(p), pagesize=letter)
    width, height = letter
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, height - 60, title)
    c.setFont("Helvetica", 10)
    y = height - 80
    for line in content.split("\n"):
        c.drawString(40, y, line[:120])
        y -= 12
        if y < 40:
            c.showPage()
            y = height - 40
    c.save()
    return str(p)


def cleanup_temp_files():
    """Limpia archivos temporales al cerrar la aplicación"""
    import atexit
    import tempfile

    def cleanup():
        temp_dir = os.path.join(tempfile.gettempdir(), "licitacion_*")
        import glob
        for folder in glob.glob(temp_dir):
            try:
                shutil.rmtree(folder)
            except:
                pass

    atexit.register(cleanup)