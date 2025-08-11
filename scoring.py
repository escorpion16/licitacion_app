import logging

# Configurar logging
logger = logging.getLogger(__name__)

def map_status_to_value(status: str):
    """Mapea el estado textual a un valor numérico"""
    if not isinstance(status, str):
        return 0.0
    
    s = status.strip().lower()
    
    # Casos específicos primero para evitar conflictos
    if "no cumple" in s or "no cumple" == s:
        return 0.0
    if "error" in s or "no evaluado" in s:
        return 0.0
    if "cumple" in s and "parcial" not in s and "no" not in s:
        return 1.0
    if "parcial" in s or "parcialmente" in s:
        return 0.6
    
    # Por defecto, si no se reconoce el estado
    return 0.0

def compute_weighted_score(criteria_status: dict):
    """
    Calcula score ponderado considerando riesgos y calidad
    criteria_status example: {"Precio":"Cumple", "Alcance tecnico":"Parcial",...}
    
    Weights:
        Precio: 0.35
        Técnico: 0.30
        Garantía/Legal: 0.20
        Cronograma: 0.15
    """
    weights = {"Precio": 0.35, "Alcance técnico": 0.30, "Garantía": 0.20, "Cronograma": 0.15}
    score = 0.0
    for k,w in weights.items():
        estado = criteria_status.get(k, "No cumple")
        val = map_status_to_value(estado)
        score += w * val
    return round(score, 3)

def compute_comprehensive_score(evaluation_data: dict) -> dict:
    """
    Calcula score comprehensivo considerando riesgos, calidad y criterios específicos de construcción
    """
    weights = {
        "alcance_tecnico": 0.30,
        "precio_finanzas": 0.25,
        "cronograma": 0.20,
        "garantias_legal": 0.15,
        "capacidad_operativa": 0.10
    }
    
    scores = {}
    total_score = 0.0
    risk_multiplier = 1.0
    total_risks = 0
    
    # Verificar si ya tenemos un score_total calculado por el LLM
    if "score_total" in evaluation_data and evaluation_data["score_total"] > 0:
        logger.info(f"Usando score_total del LLM: {evaluation_data['score_total']}")
        # Si el LLM ya calculó un score, usarlo como base
        base_total_score = evaluation_data["score_total"]
    else:
        base_total_score = 0.0
    
    for criterion, weight in weights.items():
        if criterion in evaluation_data:
            criterion_data = evaluation_data[criterion]
            
            # Score base del criterio - usar el que viene del LLM
            if isinstance(criterion_data, dict) and "puntuacion" in criterion_data:
                base_score = float(criterion_data.get("puntuacion", 0.0))
                logger.info(f"Criterio {criterion}: score base = {base_score}")
            else:
                base_score = 0.0
                logger.warning(f"Criterio {criterion}: estructura inesperada, score = 0.0")
            
            # NUEVA LÓGICA: Si el score es 0.0 o "No evaluado", generar un score basado en el contenido
            if base_score == 0.0 or (isinstance(criterion_data, dict) and criterion_data.get("estado") in ["No evaluado", "Error"]):
                # Generar score basado en el contenido disponible
                generated_score = generate_score_from_content(criterion_data, criterion)
                base_score = generated_score
                logger.info(f"Criterio {criterion}: score generado = {base_score}")
            
            # Penalización por riesgos
            risks = []
            if isinstance(criterion_data, dict):
                risks = criterion_data.get("riesgos", [])
                if isinstance(risks, str):
                    risks = [risks] if risks else []
                elif not isinstance(risks, list):
                    risks = []
            
            risk_penalty = len(risks) * 0.05  # 5% por riesgo
            total_risks += len(risks)
            
            final_score = max(0.0, base_score - risk_penalty)
            scores[criterion] = {
                "score_base": base_score,
                "score_final": final_score,
                "riesgos": risks,
                "estado": criterion_data.get("estado", "No evaluado") if isinstance(criterion_data, dict) else "No evaluado"
            }
            
            total_score += weight * final_score
        else:
            logger.warning(f"Criterio {criterion} no encontrado en evaluation_data")
            scores[criterion] = {
                "score_base": 0.0,
                "score_final": 0.0,
                "riesgos": [],
                "estado": "No evaluado"
            }
    
    # Si el LLM ya calculó un score_total, usarlo como referencia
    if base_total_score > 0:
        # Ajustar el score calculado para que esté en el rango del LLM
        # pero manteniendo la lógica de penalización por riesgos
        adjusted_score = min(base_total_score, total_score)
        total_score = adjusted_score
    
    # Ajuste final por riesgos críticos
    critical_risks = evaluation_data.get("riesgos_criticos", [])
    if critical_risks:
        if isinstance(critical_risks, str):
            critical_risks = [critical_risks]
        elif not isinstance(critical_risks, list):
            critical_risks = []
        
        risk_multiplier = max(0.7, 1.0 - (len(critical_risks) * 0.1))  # Máximo 30% de penalización
    
    final_score = total_score * risk_multiplier
    
    # Clasificación del riesgo
    risk_level = "BAJO"
    if total_risks > 10 or len(critical_risks) > 2:
        risk_level = "ALTO"
    elif total_risks > 5 or len(critical_risks) > 1:
        risk_level = "MEDIO"
    
    # NUEVA LÓGICA: Ajustar el score final basado en el nivel de riesgo
    if risk_level == "ALTO":
        # Para riesgo alto, el score no puede ser muy alto
        final_score = min(final_score, 0.6)
    elif risk_level == "MEDIO":
        # Para riesgo medio, el score no puede ser muy alto
        final_score = min(final_score, 0.8)
    
    # Determinar recomendación
    if final_score >= 0.8:
        recomendacion = "EXCELENTE - Recomendado para adjudicación"
    elif final_score >= 0.6:
        recomendacion = "BUENO - Recomendado con observaciones menores"
    elif final_score >= 0.4:
        recomendacion = "ACEPTABLE - Requiere mejoras antes de adjudicación"
    elif final_score >= 0.2:
        recomendacion = "LIMITADO - No recomendado sin mejoras significativas"
    else:
        recomendacion = "NO RECOMENDADO - No cumple requisitos mínimos"
    
    result = {
        "score_total": round(final_score, 2),  # Solo 2 decimales como solicitó el usuario
        "score_sin_ajuste": round(total_score, 2),
        "scores_por_criterio": scores,
        "riesgos_criticos": critical_risks,
        "total_riesgos": total_risks,
        "nivel_riesgo": risk_level,
        "recomendacion": recomendacion,
        "multiplier_riesgo": risk_multiplier
    }
    
    logger.info(f"Score comprehensivo calculado: {final_score:.2f}")
    logger.info(f"Riesgos totales: {total_risks}, Críticos: {len(critical_risks)}")
    
    return result

def generate_score_from_content(criterion_data: dict, criterion: str) -> float:
    """
    Genera un score basado en el contenido disponible cuando el LLM falla
    """
    if not isinstance(criterion_data, dict):
        return 0.0
    
    # Extraer información disponible
    estado = criterion_data.get("estado", "")
    justificacion = criterion_data.get("justificacion", "")
    riesgos = criterion_data.get("riesgos", [])
    evidencia = criterion_data.get("evidencia", "")
    
    # Convertir riesgos a lista si es string
    if isinstance(riesgos, str):
        riesgos = [riesgos] if riesgos else []
    elif not isinstance(riesgos, list):
        riesgos = []
    
    # Score base basado en el estado
    if "cumple" in estado.lower() and "no" not in estado.lower():
        base_score = 0.8
    elif "parcial" in estado.lower():
        base_score = 0.6
    elif "error" in estado.lower() or "no evaluado" in estado.lower():
        base_score = 0.3  # Score mínimo para criterios con problemas
    else:
        base_score = 0.4  # Score por defecto
    
    # Ajustes basados en el contenido disponible
    content_bonus = 0.0
    
    # Si hay justificación detallada, dar bonus
    if justificacion and len(justificacion) > 20:
        content_bonus += 0.1
    
    # Si hay evidencia, dar bonus
    if evidencia and evidencia != "N/A":
        content_bonus += 0.1
    
    # Penalización por riesgos
    risk_penalty = len(riesgos) * 0.05
    
    # Score final
    final_score = min(1.0, max(0.0, base_score + content_bonus - risk_penalty))
    
    logger.info(f"Score generado para {criterion}: base={base_score}, bonus={content_bonus}, penalty={risk_penalty}, final={final_score}")
    
    return final_score

def score_to_semantic(score: float):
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

def get_risk_color(risk_level: str):
    """Retorna color para el nivel de riesgo"""
    if risk_level == "BAJO":
        return "🟢"
    elif risk_level == "MEDIO":
        return "🟡"
    else:
        return "🔴"

def analyze_proposal_strengths_weaknesses(evaluation_data: dict) -> dict:
    """
    Analiza fortalezas y debilidades de una propuesta
    """
    strengths = []
    weaknesses = []
    
    for criterion, data in evaluation_data.items():
        if isinstance(data, dict) and "estado" in data:
            if data["estado"] == "Cumple":
                strengths.append(f"{criterion.replace('_', ' ').title()}: {data.get('justificacion', 'Cumple requisitos')}")
            elif data["estado"] == "No cumple":
                weaknesses.append(f"{criterion.replace('_', ' ').title()}: {data.get('justificacion', 'No cumple requisitos')}")
    
    return {
        "fortalezas": strengths[:5],  # Top 5 fortalezas
        "debilidades": weaknesses[:5],  # Top 5 debilidades
        "total_fortalezas": len(strengths),
        "total_debilidades": len(weaknesses)
    }

def generate_comparison_summary(evaluations: dict) -> dict:
    """
    Genera resumen comparativo entre múltiples oferentes
    """
    summary = {
        "ranking": [],
        "diferencias_clave": [],
        "mejor_opcion": None,
        "riesgos_generales": []
    }
    
    # Crear ranking
    scores = {}
    for bidder, data in evaluations.items():
        if "evaluation" in data:
            eval_data = data["evaluation"]
            if "score_total" in eval_data:
                scores[bidder] = eval_data["score_total"]
    
    ranking = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    summary["ranking"] = ranking
    
    if ranking:
        summary["mejor_opcion"] = ranking[0][0]
        
        # Identificar diferencias clave entre el mejor y el segundo
        if len(ranking) > 1:
            mejor_score = ranking[0][1]
            segundo_score = ranking[1][1]
            diferencia = mejor_score - segundo_score
            
            if diferencia > 0.1:
                summary["diferencias_clave"].append(f"El oferente {ranking[0][0]} supera significativamente al segundo por {diferencia:.3f} puntos")
            elif diferencia > 0.05:
                summary["diferencias_clave"].append(f"El oferente {ranking[0][0]} tiene una ventaja moderada de {diferencia:.3f} puntos")
            else:
                summary["diferencias_clave"].append("Las propuestas están muy parejas, se requiere análisis detallado")
    
    # Agregar riesgos generales
    all_critical_risks = set()
    for bidder, data in evaluations.items():
        if "evaluation" in data:
            eval_data = data["evaluation"]
            critical_risks = eval_data.get("riesgos_criticos", [])
            all_critical_risks.update(critical_risks)
    
    summary["riesgos_generales"] = list(all_critical_risks)[:5]  # Top 5 riesgos generales
    
    return summary