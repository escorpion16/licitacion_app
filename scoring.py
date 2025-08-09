def map_status_to_value(status: str):
    s = status.strip().lower() if isinstance(status, str) else ""
    if "cumple" in s and "parcial" not in s:
        return 1.0
    if "parcial" in s or "parcialmente" in s:
        return 0.6
    return 0.0

def compute_weighted_score(criteria_status: dict):
    """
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

def score_to_semantic(score: float):
    if score >= 0.75:
        return "Verde"
    if score >= 0.5:
        return "Amarillo"
    return "Rojo"