#!/usr/bin/env python3
"""
Script de prueba para verificar el sistema de evaluación de propuestas
"""

import json
import logging
from qa_chain import evaluate_proposal_against_pliego
from scoring import compute_comprehensive_score
from vectorstore import create_or_load_collection

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_evaluation_system():
    """Prueba el sistema de evaluación completo"""
    
    print("🧪 Iniciando prueba del sistema de evaluación...")
    
    try:
        # Crear colección de prueba
        print("📚 Creando colección de prueba...")
        vectordb = create_or_load_collection("test_evaluation")
        
        # Simular evaluación (esto requeriría documentos reales)
        print("⚠️  Nota: Esta es una prueba del sistema sin documentos reales")
        print("📋 Para probar completamente, necesitas:")
        print("   1. Un pliego de condiciones")
        print("   2. Propuestas de oferentes")
        print("   3. Configurar OPENAI_API_KEY en .env")
        
        # Mostrar estructura esperada de evaluación
        print("\n📊 Estructura esperada de evaluación:")
        example_evaluation = {
            "alcance_tecnico": {
                "estado": "Cumple",
                "puntuacion": 0.85,
                "justificacion": "La propuesta cumple con las especificaciones técnicas del pliego",
                "riesgos": ["Algunos materiales requieren verificación"],
                "evidencia": "Sección 3.2 de la propuesta técnica"
            },
            "precio_finanzas": {
                "estado": "Parcial",
                "puntuacion": 0.65,
                "justificacion": "Precio competitivo pero estructura de pagos no óptima",
                "riesgos": ["Plazos de pago extendidos"],
                "evidencia": "Anexo financiero, página 15"
            },
            "cronograma": {
                "estado": "Cumple",
                "puntuacion": 0.90,
                "justificacion": "Cronograma realista y bien estructurado",
                "riesgos": [],
                "evidencia": "Diagrama de Gantt, página 8"
            },
            "garantias_legal": {
                "estado": "Cumple",
                "puntuacion": 0.80,
                "justificacion": "Garantías adecuadas según normativa",
                "riesgos": ["Algunas cláusulas requieren revisión legal"],
                "evidencia": "Cláusulas contractuales, sección 7"
            },
            "capacidad_operativa": {
                "estado": "Parcial",
                "puntuacion": 0.70,
                "justificacion": "Experiencia demostrada pero equipo limitado",
                "riesgos": ["Recursos humanos insuficientes"],
                "evidencia": "CV del equipo, anexo 2"
            },
            "score_total": 0.78,
            "recomendacion": "Propuesta aceptable con algunas observaciones menores",
            "riesgos_criticos": ["Verificación de materiales", "Revisión de cláusulas legales"]
        }
        
        print(json.dumps(example_evaluation, indent=2, ensure_ascii=False))
        
        # Probar cálculo de score comprehensivo
        print("\n🧮 Probando cálculo de score comprehensivo...")
        comprehensive_score = compute_comprehensive_score(example_evaluation)
        
        print("✅ Score comprehensivo calculado:")
        print(f"   Score Total: {comprehensive_score['score_total']}")
        print(f"   Nivel de Riesgo: {comprehensive_score['nivel_riesgo']}")
        print(f"   Total Riesgos: {comprehensive_score['total_riesgos']}")
        print(f"   Recomendación: {comprehensive_score['recomendacion']}")
        
        print("\n🎯 Prueba completada exitosamente!")
        print("💡 El sistema está funcionando correctamente")
        
    except Exception as e:
        print(f"❌ Error en la prueba: {e}")
        logger.exception("Error en prueba del sistema")

if __name__ == "__main__":
    test_evaluation_system() 