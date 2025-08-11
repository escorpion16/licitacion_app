#!/usr/bin/env python3
"""
Script simple para probar la función de scoring
"""

from scoring import compute_comprehensive_score, map_status_to_value

def test_simple():
    print("🔍 PRUEBA SIMPLE DE SCORING")
    
    # Datos de prueba simples
    test_data = {
        "alcance_tecnico": {
            "estado": "Cumple",
            "puntuacion": 0.8,
            "justificacion": "Test",
            "riesgos": [],
            "evidencia": "Test"
        },
        "precio_finanzas": {
            "estado": "Parcial",
            "puntuacion": 0.6,
            "justificacion": "Test",
            "riesgos": ["Riesgo 1"],
            "evidencia": "Test"
        }
    }
    
    print(f"📊 Datos de entrada:")
    for key, value in test_data.items():
        print(f"  {key}: {value['estado']} (score: {value['puntuacion']})")
    
    try:
        result = compute_comprehensive_score(test_data)
        print(f"\n✅ RESULTADO:")
        print(f"  Score Total: {result['score_total']}")
        print(f"  Score sin ajuste: {result['score_sin_ajuste']}")
        print(f"  Nivel de Riesgo: {result['nivel_riesgo']}")
        print(f"  Total Riesgos: {result['total_riesgos']}")
        
        if result['score_total'] == 0.0:
            print("❌ PROBLEMA: Score es 0.0")
        else:
            print(f"✅ Score correcto: {result['score_total']}")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_simple()
