#!/usr/bin/env python3
"""
Script de prueba específico para diagnosticar el problema del scoring
"""

import json
import logging
from scoring import compute_comprehensive_score, map_status_to_value

# Configurar logging detallado
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_scoring_functions():
    """Prueba las funciones de scoring paso a paso"""
    
    print("🔍 PRUEBA DE FUNCIONES DE SCORING")
    print("=" * 50)
    
    # 1. Probar función de mapeo de estado
    print("\n1️⃣ PROBANDO MAPEO DE ESTADO")
    test_cases = [
        ("Cumple", 1.0),
        ("Parcial", 0.6),
        ("No cumple", 0.0),
        ("Cumple parcialmente", 0.6),
        ("Error", 0.0),
        ("No evaluado", 0.0)
    ]
    
    for status, expected in test_cases:
        result = map_status_to_value(status)
        if result == expected:
            print(f"✅ '{status}' -> {result} (esperado: {expected})")
        else:
            print(f"❌ '{status}' -> {result} (esperado: {expected})")
    
    # 2. Probar con datos reales de evaluación
    print("\n2️⃣ PROBANDO CON DATOS REALES DE EVALUACIÓN")
    
    # Simular datos de evaluación reales (como los que vendrían del LLM)
    real_evaluation_data = {
        "alcance_tecnico": {
            "estado": "Cumple",
            "puntuacion": 0.85,
            "justificacion": "La propuesta cumple con los requisitos técnicos especificados",
            "riesgos": ["Algunos materiales no especificados claramente"],
            "evidencia": "Documentos técnicos presentados"
        },
        "precio_finanzas": {
            "estado": "Parcial",
            "puntuacion": 0.70,
            "justificacion": "El precio está dentro del rango pero requiere justificación adicional",
            "riesgos": ["Precio elevado", "Falta de desglose detallado"],
            "evidencia": "Presupuesto presentado"
        },
        "cronograma": {
            "estado": "Cumple",
            "puntuacion": 0.90,
            "justificacion": "Cronograma realista y bien estructurado",
            "riesgos": [],
            "evidencia": "Plan de trabajo detallado"
        },
        "garantias_legal": {
            "estado": "No cumple",
            "puntuacion": 0.30,
            "justificacion": "Faltan garantías importantes y documentos legales",
            "riesgos": ["Garantías insuficientes", "Documentación legal incompleta"],
            "evidencia": "Documentos presentados incompletos"
        },
        "capacidad_operativa": {
            "estado": "Cumple",
            "puntuacion": 0.80,
            "justificacion": "Empresa con experiencia comprobada en proyectos similares",
            "riesgos": ["Equipo limitado"],
            "evidencia": "Referencias y experiencia previa"
        },
        "score_total": 0.71,  # Score calculado por el LLM
        "recomendacion": "Propuesta aceptable con observaciones menores",
        "riesgos_criticos": ["Garantías insuficientes"]
    }
    
    print("📊 Datos de evaluación simulados:")
    for key, value in real_evaluation_data.items():
        if isinstance(value, dict) and "puntuacion" in value:
            print(f"  {key}: {value['estado']} (score: {value['puntuacion']})")
    
    # 3. Calcular score comprehensivo
    print("\n3️⃣ CALCULANDO SCORE COMPREHENSIVO")
    try:
        result = compute_comprehensive_score(real_evaluation_data)
        
        print(f"✅ Score calculado exitosamente")
        print(f"🎯 Score Total: {result['score_total']}")
        print(f"📊 Score sin ajuste: {result['score_sin_ajuste']}")
        print(f"⚠️ Nivel de Riesgo: {result['nivel_riesgo']}")
        print(f"🔢 Total Riesgos: {result['total_riesgos']}")
        print(f"💡 Recomendación: {result['recomendacion']}")
        
        # Verificar que el score no sea 0.0
        if result['score_total'] == 0.0:
            print("❌ PROBLEMA: El score calculado es 0.0")
            print("🔍 Revisando estructura de datos...")
            for key, value in result.items():
                if isinstance(value, dict) and 'score_final' in value:
                    print(f"  {key}: score_final = {value['score_final']}")
        else:
            print(f"✅ Score calculado correctamente: {result['score_total']}")
            
        # Mostrar scores por criterio
        print("\n📋 Scores por criterio:")
        scores_por_criterio = result.get("scores_por_criterio", {})
        for criterio, crit_data in scores_por_criterio.items():
            if isinstance(crit_data, dict):
                print(f"  {criterio}:")
                print(f"    - Score base: {crit_data.get('score_base', 'N/A')}")
                print(f"    - Score final: {crit_data.get('score_final', 'N/A')}")
                print(f"    - Estado: {crit_data.get('estado', 'N/A')}")
                print(f"    - Riesgos: {crit_data.get('riesgos', [])}")
                
    except Exception as e:
        print(f"❌ Error calculando score: {e}")
        import traceback
        traceback.print_exc()
    
    # 4. Probar con datos mínimos
    print("\n4️⃣ PROBANDO CON DATOS MÍNIMOS")
    minimal_data = {
        "alcance_tecnico": {
            "estado": "Cumple",
            "puntuacion": 0.8,
            "justificacion": "Test",
            "riesgos": [],
            "evidencia": "Test"
        }
    }
    
    try:
        result = compute_comprehensive_score(minimal_data)
        print(f"✅ Score con datos mínimos: {result['score_total']}")
    except Exception as e:
        print(f"❌ Error con datos mínimos: {e}")

if __name__ == "__main__":
    test_scoring_functions()
