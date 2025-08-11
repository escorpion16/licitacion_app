#!/usr/bin/env python3
"""
Script de debug para diagnosticar el problema de scores 0.0
"""

import json
import logging
import os
from dotenv import load_dotenv

# Configurar logging detallado
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def debug_evaluation():
    """Función de debug para evaluar el problema"""
    
    print("🔍 INICIANDO DEBUG DE EVALUACIÓN")
    print("=" * 50)
    
    # 1. Verificar configuración del entorno
    print("\n1️⃣ VERIFICANDO CONFIGURACIÓN DEL ENTORNO")
    load_dotenv()
    
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key:
        print(f"✅ OPENAI_API_KEY encontrada: {openai_key[:10]}...")
    else:
        print("❌ OPENAI_API_KEY NO encontrada")
        print("⚠️ Esto puede causar que el LLM no funcione correctamente")
    
    # 2. Verificar prompt
    print("\n2️⃣ VERIFICANDO PROMPT DE EVALUACIÓN")
    try:
        from prompts import PROMPT_CONSTRUCTION_EVALUATION
        
        # Simular prompt con datos de ejemplo
        test_prompt = PROMPT_CONSTRUCTION_EVALUATION.format(
            bidder="TEST_BIDDER",
            pliego="Este es un pliego de prueba con requisitos básicos de construcción.",
            propuesta="Esta es una propuesta de prueba que cumple parcialmente con los requisitos."
        )
        
        print(f"✅ Prompt generado correctamente")
        print(f"📏 Longitud del prompt: {len(test_prompt)} caracteres")
        print(f"🔍 Prompt contiene 'score_total': {'score_total' in test_prompt}")
        print(f"🔍 Prompt contiene 'puntuacion': {'puntuacion' in test_prompt}")
        
        # Verificar estructura del prompt
        if "score_total" not in test_prompt:
            print("⚠️ ADVERTENCIA: El prompt no contiene 'score_total'")
        if "puntuacion" not in test_prompt:
            print("⚠️ ADVERTENCIA: El prompt no contiene 'puntuacion'")
            
    except Exception as e:
        print(f"❌ Error verificando prompt: {e}")
    
    # 3. Verificar función de scoring
    print("\n3️⃣ VERIFICANDO FUNCIÓN DE SCORING")
    try:
        from scoring import compute_comprehensive_score
        
        # Datos de prueba
        test_evaluation = {
            "alcance_tecnico": {
                "estado": "Cumple",
                "puntuacion": 0.8,
                "justificacion": "Test",
                "riesgos": [],
                "evidencia": "Test"
            },
            "precio_finanzas": {
                "estado": "Cumple",
                "puntuacion": 0.7,
                "justificacion": "Test",
                "riesgos": [],
                "evidencia": "Test"
            },
            "cronograma": {
                "estado": "Cumple",
                "puntuacion": 0.6,
                "justificacion": "Test",
                "riesgos": [],
                "evidencia": "Test"
            },
            "garantias_legal": {
                "estado": "Cumple",
                "puntuacion": 0.5,
                "justificacion": "Test",
                "riesgos": [],
                "evidencia": "Test"
            },
            "capacidad_operativa": {
                "estado": "Cumple",
                "puntuacion": 0.4,
                "justificacion": "Test",
                "riesgos": [],
                "evidencia": "Test"
            },
            "score_total": 0.6,
            "recomendacion": "Test",
            "riesgos_criticos": []
        }
        
        result = compute_comprehensive_score(test_evaluation)
        print(f"✅ Scoring funcionando correctamente")
        print(f"🎯 Score calculado: {result['score_total']}")
        print(f"📊 Estructura del resultado: {list(result.keys())}")
        
        # Verificar que el score no sea 0.0
        if result['score_total'] == 0.0:
            print("⚠️ ADVERTENCIA: El score calculado es 0.0")
            print("🔍 Revisando estructura de datos...")
            for key, value in result.items():
                if isinstance(value, dict) and 'score_final' in value:
                    print(f"  {key}: {value['score_final']}")
        else:
            print(f"✅ Score calculado correctamente: {result['score_total']}")
            
    except Exception as e:
        print(f"❌ Error en scoring: {e}")
    
    # 4. Verificar función de mapeo de estado
    print("\n4️⃣ VERIFICANDO MAPEO DE ESTADO")
    try:
        from scoring import map_status_to_value
        
        test_cases = [
            ("Cumple", 1.0),
            ("Parcial", 0.6),
            ("No cumple", 0.0),
            ("Cumple parcialmente", 0.6),
            ("Error", 0.0)
        ]
        
        for status, expected in test_cases:
            result = map_status_to_value(status)
            if result == expected:
                print(f"✅ '{status}' -> {result} (esperado: {expected})")
            else:
                print(f"❌ '{status}' -> {result} (esperado: {expected})")
                
    except Exception as e:
        print(f"❌ Error en mapeo de estado: {e}")
    
    # 5. Verificar estructura de datos esperada
    print("\n5️⃣ VERIFICANDO ESTRUCTURA DE DATOS")
    print("📋 Estructura esperada para cada criterio:")
    expected_structure = {
        "estado": "Cumple|Parcial|No cumple",
        "puntuacion": "0.0-1.0",
        "justificacion": "Texto explicativo",
        "riesgos": "Lista de riesgos",
        "evidencia": "Texto de evidencia"
    }
    
    for key, description in expected_structure.items():
        print(f"  - {key}: {description}")
    
    print("\n" + "=" * 50)
    print("🏁 DEBUG COMPLETADO")
    
    # 6. Recomendaciones
    print("\n💡 RECOMENDACIONES:")
    print("1. Verificar que OPENAI_API_KEY esté configurada")
    print("2. Verificar que el LLM esté respondiendo en formato JSON válido")
    print("3. Verificar que la función de scoring esté procesando correctamente los datos")
    print("4. Verificar que no haya errores en el parseo de la respuesta del LLM")

if __name__ == "__main__":
    debug_evaluation()
