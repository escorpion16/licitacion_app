import re
import uuid
import os
import shutil
from pathlib import Path
from reportlab.lib.pagesizes import letter, A4
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from pdf2image import convert_from_path
import pytesseract

def validate_ruc_format(ruc: str) -> bool:
    """Validación simple de RUC (Ecuador: 13 dígitos)."""
    if not ruc or ruc == "No encontrado":
        return False
    return bool(re.fullmatch(r"\d{13}", ruc))

def ocr_pdf_to_text(pdf_path: str, dpi: int = 200, lang: str = "spa") -> str:
    """Convierte PDF escaneado a texto con pytesseract"""
    try:
        pages = convert_from_path(pdf_path, dpi=dpi)
        text = ""
        for p in pages:
            text += pytesseract.image_to_string(p, lang=lang) + "\n"
        return text
    except Exception as e:
        print(f"Error en OCR: {e}")
        return ""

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

def export_detailed_report_pdf(project_name: str, evaluations: dict, comprehensive_scores: dict) -> str:
    """
    Genera reporte detallado comprehensivo con justificaciones, comparativa y análisis de riesgos
    """
    filename = f"reporte_detallado_{project_name}_{uuid.uuid4().hex[:8]}.pdf"
    doc = SimpleDocTemplate(filename, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
    story = []
    
    styles = getSampleStyleSheet()
    
    # Estilos personalizados
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        spaceAfter=30,
        alignment=1,
        textColor=colors.darkblue
    )
    
    subtitle_style = ParagraphStyle(
        'CustomSubtitle',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=20,
        textColor=colors.darkblue
    )
    
    section_style = ParagraphStyle(
        'Section',
        parent=styles['Heading3'],
        fontSize=12,
        spaceAfter=15,
        textColor=colors.darkgreen
    )
    
    # Título principal
    story.append(Paragraph("REPORTE COMPREHENSIVO DE EVALUACIÓN DE LICITACIÓN", title_style))
    story.append(Paragraph(f"Proyecto: {project_name}", subtitle_style))
    story.append(Spacer(1, 20))
    
    # Resumen ejecutivo
    story.append(Paragraph("📊 RESUMEN EJECUTIVO", subtitle_style))
    
    # Ranking de oferentes
    ranking_data = [["Posición", "Oferente", "Score Total", "Clasificación", "Nivel de Riesgo"]]
    
    for i, (bidder, score_data) in enumerate(sorted(comprehensive_scores.items(), key=lambda x: x[1].get("score_total", 0), reverse=True)):
        score_total = score_data.get("score_total", 0)
        classification = score_to_semantic(score_total)
        risk_level = score_data.get("nivel_riesgo", "BAJO")
        
        ranking_data.append([f"#{i+1}", bidder, f"{score_total:.3f}", classification, risk_level])
    
    ranking_table = Table(ranking_data, colWidths=[0.8*inch, 2*inch, 1*inch, 1.2*inch, 1*inch])
    ranking_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
    ]))
    
    story.append(ranking_table)
    story.append(Spacer(1, 20))
    
    # Análisis comparativo
    if len(comprehensive_scores) > 1:
        story.append(Paragraph("📈 ANÁLISIS COMPARATIVO", subtitle_style))
        
        # Calcular diferencias
        sorted_scores = sorted(comprehensive_scores.items(), key=lambda x: x[1].get("score_total", 0), reverse=True)
        mejor_score = sorted_scores[0][1].get("score_total", 0)
        segundo_score = sorted_scores[1][1].get("score_total", 0) if len(sorted_scores) > 1 else 0
        diferencia = mejor_score - segundo_score
        
        if diferencia > 0.1:
            story.append(Paragraph(f"<b>El oferente {sorted_scores[0][0]} supera significativamente al segundo por {diferencia:.3f} puntos</b>", styles['Normal']))
        elif diferencia > 0.05:
            story.append(Paragraph(f"<b>El oferente {sorted_scores[0][0]} tiene una ventaja moderada de {diferencia:.3f} puntos</b>", styles['Normal']))
        else:
            story.append(Paragraph("<b>Las propuestas están muy parejas, se requiere análisis detallado</b>", styles['Normal']))
        
        story.append(Spacer(1, 15))
    
    # Evaluación detallada por oferente
    for bidder, eval_data in evaluations.items():
        story.append(PageBreak())
        story.append(Paragraph(f"🔍 EVALUACIÓN DETALLADA: {bidder}", subtitle_style))
        
        # Información general del oferente
        if "evaluation" in eval_data:
            evaluation = eval_data["evaluation"]
            
            # RUC y validación
            if "ruc" in evaluation:
                ruc = evaluation["ruc"]
                story.append(Paragraph(f"<b>RUC:</b> {ruc}", styles['Normal']))
                
                if "validacion_contratista" in evaluation:
                    validation = evaluation["validacion_contratista"]
                    story.append(Paragraph(f"<b>Estado de Validación:</b> {validation.get('estado_validacion', 'N/A')}", styles['Normal']))
                    story.append(Paragraph(f"<b>Recomendación de Validación:</b> {validation.get('recomendacion', 'N/A')}", styles['Normal']))
            
            story.append(Spacer(1, 15))
            
            # Evaluación por criterios
            criteria_mapping = {
                "alcance_tecnico": "ALCANCE TÉCNICO",
                "precio_finanzas": "PRECIO Y FINANZAS", 
                "cronograma": "CRONOGRAMA",
                "garantias_legal": "GARANTÍAS Y LEGAL",
                "capacidad_operativa": "CAPACIDAD OPERATIVA"
            }
            
            for criterion_key, criterion_name in criteria_mapping.items():
                if criterion_key in evaluation:
                    crit_data = evaluation[criterion_key]
                    
                    story.append(Paragraph(f"<b>{criterion_name}</b>", section_style))
                    
                    # Estado y puntuación
                    estado = crit_data.get('estado', 'N/A')
                    puntuacion = crit_data.get('puntuacion', 'N/A')
                    
                    story.append(Paragraph(f"<b>Estado:</b> {estado}", styles['Normal']))
                    if isinstance(puntuacion, (int, float)):
                        story.append(Paragraph(f"<b>Puntuación:</b> {puntuacion:.2f}/1.00", styles['Normal']))
                    
                    # Justificación
                    justificacion = crit_data.get('justificacion', 'N/A')
                    if justificacion and justificacion != 'N/A':
                        story.append(Paragraph(f"<b>Justificación:</b> {justificacion}", styles['Normal']))
                    
                    # Riesgos
                    riesgos = crit_data.get('riesgos', [])
                    if riesgos and len(riesgos) > 0:
                        story.append(Paragraph("<b>Riesgos Identificados:</b>", styles['Normal']))
                        for riesgo in riesgos:
                            story.append(Paragraph(f"• {riesgo}", styles['Normal']))
                    
                    # Evidencia
                    evidencia = crit_data.get('evidencia', 'N/A')
                    if evidencia and evidencia != 'N/A':
                        story.append(Paragraph(f"<b>Evidencia:</b> {evidencia[:200]}...", styles['Normal']))
                    
                    story.append(Spacer(1, 10))
            
            # Score total y recomendación - usar comprehensive_scores si está disponible
            score_total = None
            recomendacion = None
            riesgos_criticos = []
            
            # Buscar en comprehensive_scores primero
            if bidder in comprehensive_scores:
                comp_data = comprehensive_scores[bidder]
                score_total = comp_data.get("score_total")
                recomendacion = comp_data.get("recomendacion")
                riesgos_criticos = comp_data.get("riesgos_criticos", [])
            
            # Si no está en comprehensive_scores, usar evaluation
            if score_total is None and "score_total" in evaluation:
                score_total = evaluation["score_total"]
            if recomendacion is None and "recomendacion" in evaluation:
                recomendacion = evaluation["recomendacion"]
            if not riesgos_criticos and "riesgos_criticos" in evaluation:
                riesgos_criticos = evaluation.get("riesgos_criticos", [])
            
            # Mostrar score total
            if score_total is not None:
                story.append(Paragraph(f"<b>SCORE TOTAL: {score_total:.3f}</b>", section_style))
            
            # Mostrar recomendación
            if recomendacion:
                story.append(Paragraph(f"<b>Recomendación:</b> {recomendacion}", styles['Normal']))
            
            # Mostrar riesgos críticos
            if riesgos_criticos:
                story.append(Paragraph("<b>🚨 RIESGOS CRÍTICOS:</b>", section_style))
                for riesgo in riesgos_criticos:
                    story.append(Paragraph(f"• {riesgo}", styles['Normal']))
            
            story.append(Spacer(1, 20))
    
    # Página final con resumen de riesgos generales
    story.append(PageBreak())
    story.append(Paragraph("⚠️ ANÁLISIS DE RIESGOS GENERALES", subtitle_style))
    
    # Recopilar todos los riesgos críticos
    all_critical_risks = set()
    
    # Primero buscar en comprehensive_scores
    for bidder, comp_data in comprehensive_scores.items():
        critical_risks = comp_data.get("riesgos_criticos", [])
        if isinstance(critical_risks, list):
            all_critical_risks.update(critical_risks)
        elif isinstance(critical_risks, str) and critical_risks:
            all_critical_risks.add(critical_risks)
    
    # Si no hay riesgos en comprehensive_scores, buscar en evaluations
    if not all_critical_risks:
        for bidder, data in evaluations.items():
            if "evaluation" in data:
                eval_data = data["evaluation"]
                critical_risks = eval_data.get("riesgos_criticos", [])
                if isinstance(critical_risks, list):
                    all_critical_risks.update(critical_risks)
                elif isinstance(critical_risks, str) and critical_risks:
                    all_critical_risks.add(critical_risks)
    
    if all_critical_risks:
        story.append(Paragraph("Los siguientes riesgos críticos fueron identificados en las propuestas:", styles['Normal']))
        for i, riesgo in enumerate(list(all_critical_risks)[:10], 1):  # Top 10 riesgos
            story.append(Paragraph(f"{i}. {riesgo}", styles['Normal']))
    else:
        story.append(Paragraph("No se identificaron riesgos críticos en las propuestas evaluadas.", styles['Normal']))
    
    # Construir el PDF
    doc.build(story)
    return filename

def score_to_semantic(score: float) -> str:
    """Convierte score numérico a clasificación semántica"""
    if score >= 0.80:
        return "Excelente"
    elif score >= 0.65:
        return "Bueno"
    elif score >= 0.50:
        return "Aceptable"
    elif score >= 0.35:
        return "Requiere Mejoras"
    else:
        return "No Recomendado"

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

def create_project_directory(project_name: str) -> str:
    """Crea directorio para el proyecto si no existe"""
    project_dir = os.path.join("data", "projects", project_name.replace(" ", "_"))
    os.makedirs(project_dir, exist_ok=True)
    return project_dir

def save_uploaded_file(uploaded_file, project_dir: str) -> str:
    """Guarda archivo subido en el directorio del proyecto"""
    if uploaded_file is None:
        return None
    
    # Generar nombre único para el archivo
    file_extension = uploaded_file.name.split('.')[-1]
    unique_filename = f"{uuid.uuid4().hex}.{file_extension}"
    file_path = os.path.join(project_dir, unique_filename)
    
    # Guardar archivo
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    
    return file_path