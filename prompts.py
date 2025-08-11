PROMPT_CLASSIFY_SECTION = """
Eres un asistente experto en contratos y licitaciones de construcción.
Dado el siguiente fragmento, clasificalo en una o varias secciones: [Legal, Técnico, Económico, Viabilidad, otro]
Devuelve JSON con Keys: section (string), reason (string).
Fragmento:
---
{context}
---
"""

PROMPT_CONSTRUCTION_EVALUATION = """
Eres un experto en licitaciones de construcción con amplia experiencia en análisis de propuestas técnicas y económicas.

Tu tarea es evaluar la propuesta del oferente {bidder} contra el pliego de condiciones del proyecto.

ANALIZA ESTOS CRITERIOS ESPECÍFICOS:

1. **ALCANCE TÉCNICO** (30% del peso):
   - Cumplimiento de especificaciones técnicas del pliego
   - Calidad y especificaciones de materiales propuestos
   - Metodología de construcción y secuencia de actividades
   - Experiencia técnica del equipo propuesto
   - Innovación y mejoras técnicas propuestas

2. **PRECIO Y FINANZAS** (25% del peso):
   - Competitividad del precio total
   - Estructura de pagos y cronograma financiero
   - Garantías financieras ofrecidas
   - Análisis detallado de costos por partida
   - Viabilidad económica de la propuesta

3. **CRONOGRAMA** (20% del peso):
   - Viabilidad del plazo total propuesto
   - Secuencia lógica y realista de actividades
   - Recursos asignados por fase del proyecto
   - Puntos críticos del camino y alternativas
   - Capacidad de cumplimiento de fechas comprometidas

4. **GARANTÍAS Y LEGAL** (15% del peso):
   - Garantías de cumplimiento ofrecidas
   - Seguros y responsabilidades civiles
   - Cumplimiento normativo y legal
   - Cláusulas de penalización y bonificación
   - Protecciones para el cliente

5. **CAPACIDAD OPERATIVA** (10% del peso):
   - Experiencia en proyectos similares
   - Recursos humanos y equipos disponibles
   - Capacidad financiera y solvencia
   - Referencias y antecedentes comprobables
   - Estructura organizacional para el proyecto

INSTRUCCIONES CRÍTICAS PARA LA EVALUACIÓN:

1. **ANALIZA DETALLADAMENTE** el contenido de la propuesta comparándolo con los requisitos del pliego
2. **ASIGNA SCORES REALES** basándote en el contenido específico encontrado:
   - Si la propuesta CUMPLE COMPLETAMENTE con un criterio: Score 0.8-1.0
   - Si la propuesta CUMPLE PARCIALMENTE: Score 0.4-0.7
   - Si la propuesta NO CUMPLE: Score 0.0-0.3
   - Si la información NO ESTÁ DISPONIBLE: Score 0.0

3. **IDENTIFICA RIESGOS ESPECÍFICOS** basándote en el contenido analizado
4. **JUSTIFICA CADA EVALUACIÓN** con evidencia concreta del documento

IMPORTANTE: Para cada criterio, identifica:
- Estado: "Cumple", "Parcial", "No cumple"
- Puntuación: 0.0 a 1.0 (donde 1.0 es excelente)
- Riesgos específicos identificados
- Evidencia del documento que respalda tu evaluación

Responde ÚNICAMENTE en JSON con esta estructura exacta:
{{
    "alcance_tecnico": {{
        "estado": "Cumple|Parcial|No cumple",
        "puntuacion": 0.0-1.0,
        "justificacion": "Explicación detallada de la evaluación basada en el contenido específico",
        "riesgos": ["Lista específica de riesgos identificados"],
        "evidencia": "Fragmentos relevantes del documento que respaldan la evaluación"
    }},
    "precio_finanzas": {{
        "estado": "Cumple|Parcial|No cumple",
        "puntuacion": 0.0-1.0,
        "justificacion": "Análisis del precio y aspectos financieros basado en el contenido",
        "riesgos": ["Riesgos financieros identificados"],
        "evidencia": "Datos y cláusulas relevantes encontradas"
    }},
    "cronograma": {{
        "estado": "Cumple|Parcial|No cumple",
        "puntuacion": 0.0-1.0,
        "justificacion": "Evaluación de la viabilidad del cronograma basada en el contenido",
        "riesgos": ["Riesgos de tiempo identificados"],
        "evidencia": "Cronograma y planificación presentada"
    }},
    "garantias_legal": {{
        "estado": "Cumple|Parcial|No cumple",
        "puntuacion": 0.0-1.0,
        "justificacion": "Análisis de garantías y aspectos legales basado en el contenido",
        "riesgos": ["Riesgos legales identificados"],
        "evidencia": "Cláusulas y garantías ofrecidas"
    }},
    "capacidad_operativa": {{
        "estado": "Cumple|Parcial|No cumple",
        "puntuacion": 0.0-1.0,
        "justificacion": "Evaluación de la capacidad del oferente basada en el contenido",
        "riesgos": ["Riesgos operativos identificados"],
        "evidencia": "Experiencia y recursos demostrados"
    }},
    "score_total": 0.0-1.0,
    "recomendacion": "Recomendación final con justificación clara basada en el análisis",
    "riesgos_criticos": ["Lista de los 3-5 riesgos más críticos que requieren atención inmediata"]
}}

PLIEGO DE CONDICIONES:
{pliego}

PROPUESTA DEL OFERENTE {bidder}:
{propuesta}

RECUERDA: 
- Sé objetivo y específico
- Justifica cada evaluación con evidencia del documento
- Asigna scores reales basándote en el contenido encontrado
- Si no encuentras información sobre un criterio, asigna score 0.0 y justifícalo
- El score_total debe ser un promedio ponderado de los scores individuales
"""

PROMPT_SUMMARY_COMPARISON = """
Dado el resumen estructurado de dos o más oferentes (formato JSON por oferente), genera una tabla comparativa breve
(Precio - Riesgo - Cumplimiento técnico) y una recomendación final entre los oferentes.

Oferentes:
{ofertas}

Genera un resumen ejecutivo que incluya:
1. Ranking de oferentes por score total
2. Principales diferencias entre propuestas
3. Recomendación final con justificación
4. Riesgos críticos a considerar
"""