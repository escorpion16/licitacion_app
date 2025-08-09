PROMPT_CLASSIFY_SECTION = """
Eres un asistente experto en contratos y licitaciones.
Dado el siguiente fragmento, clasificalo en una o varias secciones: [Legal, Técnico, Económico, Viabilidad, otro]
Devuelve JSON con Keys: section (string), reason (string).
Fragmento:
---
{context}
---
"""

PROMPT_CHECK_REQUIREMENTS = """
Eres un analista que compara una propuesta con el pliego.
Responde en JSON con esta estructura:
{{
    "Garantía": {{"estado":"Cumple|Parcial|No cumple", "justificación":"...", "evidencia":"...."}},
    "Cronograma": {{ ... }},
    "Alcance técnico": {{ ... }},
    "Precio": {{ "estado": "Comparar", "value": <numero or null>, "justificación": "...", "evidencia":"..."}}
}}
Pliego (fragmentos relevantes):
{pliego}

Propuesta (fragmentos relevantes):
{propuesta}
"""

PROMPT_SUMMARY_COMPARISON = """
Dado el resumen estructurado de dos o más oferentes (formato JSON por oferente), genera una tabla comparativa breve
(Precio - Riesgo - Cumplimiento técnico) y una recomendación final entre los oferentes.
Oferentes:
{ofertas}
"""