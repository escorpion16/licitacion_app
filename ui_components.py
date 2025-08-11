import streamlit as st
from scoring import score_to_semantic, get_risk_color

def render_header():
    """Renderiza el header principal de la aplicación"""
    st.markdown("""
    <div style="text-align: center; padding: 20px; background: linear-gradient(90deg, #1f77b4, #ff7f0e); border-radius: 10px; margin-bottom: 30px;">
        <h1 style="color: white; margin: 0; font-size: 2.5em;">🏗️ Analizador de Licitaciones IA</h1>
        <p style="color: white; margin: 10px 0 0 0; font-size: 1.2em;">Evaluación Comprehensiva de Propuestas con Inteligencia Artificial</p>
    </div>
    """, unsafe_allow_html=True)

def sidebar_project_creation():
    """Componente para crear/seleccionar proyecto en el sidebar"""
    st.sidebar.markdown("### 🚀 Nueva Licitación")
    
    project_name = st.sidebar.text_input(
        "Nombre del Proyecto:",
        placeholder="Ej: Construcción Hospital Central",
        help="Ingresa un nombre descriptivo para tu licitación"
    )
    
    create_proj = st.sidebar.button("Crear/Seleccionar Proyecto", type="primary")
    
    return project_name, create_proj

def file_uploader_area():
    """Área para subir archivos PDF"""
    st.markdown("### 📄 Carga de Documentos")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 📋 Pliego de Condiciones")
        st.markdown("Sube el documento base que contiene los requisitos y especificaciones del proyecto.")
        pliego_file = st.file_uploader(
            "Pliego (PDF)",
            type=['pdf'],
            help="Documento base con requisitos del proyecto"
        )
    
    with col2:
        st.markdown("#### 📊 Propuestas de Oferentes")
        st.markdown("Sube las propuestas técnicas y económicas de los oferentes.")
        propuestas_files = st.file_uploader(
            "Propuestas (PDF)",
            type=['pdf'],
            accept_multiple_files=True,
            help="Propuestas de los oferentes (múltiples archivos)"
        )
    
    return pliego_file, propuestas_files

def show_semantic_badge(score: float):
    """Muestra badge semántico basado en el score"""
    classification = score_to_semantic(score)
    
    # Definir colores y estilos para cada clasificación
    badge_styles = {
        "Excelente": {
            "bg_color": "#28a745",
            "text_color": "white",
            "icon": "🏆"
        },
        "Bueno": {
            "bg_color": "#17a2b8",
            "text_color": "white",
            "icon": "👍"
        },
        "Aceptable": {
            "bg_color": "#ffc107",
            "text_color": "black",
            "icon": "✅"
        },
        "Requiere Mejoras": {
            "bg_color": "#fd7e14",
            "text_color": "white",
            "icon": "⚠️"
        },
        "No Recomendado": {
            "bg_color": "#dc3545",
            "text_color": "white",
            "icon": "❌"
        }
    }
    
    style = badge_styles.get(classification, badge_styles["Aceptable"])
    
    st.markdown(f"""
    <div style="
        background-color: {style['bg_color']};
        color: {style['text_color']};
        padding: 8px 12px;
        border-radius: 20px;
        text-align: center;
        font-weight: bold;
        font-size: 0.9em;
        display: inline-block;
        min-width: 120px;
    ">
        {style['icon']} {classification}
    </div>
    """, unsafe_allow_html=True)

def show_risk_badge(risk_level: str):
    """Muestra badge para nivel de riesgo"""
    risk_styles = {
        "BAJO": {
            "bg_color": "#28a745",
            "text_color": "white",
            "icon": "🟢"
        },
        "MEDIO": {
            "bg_color": "#ffc107",
            "text_color": "black",
            "icon": "🟡"
        },
        "ALTO": {
            "bg_color": "#dc3545",
            "text_color": "white",
            "icon": "🔴"
        }
    }
    
    style = risk_styles.get(risk_level, risk_styles["MEDIO"])
    
    st.markdown(f"""
    <div style="
        background-color: {style['bg_color']};
        color: {style['text_color']};
        padding: 6px 10px;
        border-radius: 15px;
        text-align: center;
        font-weight: bold;
        font-size: 0.8em;
        display: inline-block;
        min-width: 80px;
    ">
        {style['icon']} {risk_level}
    </div>
    """, unsafe_allow_html=True)

def show_evaluation_summary(evaluation_data: dict):
    """Muestra resumen de evaluación en formato compacto"""
    if not evaluation_data:
        st.warning("No hay datos de evaluación disponibles")
        return
    
    # Crear métricas visuales
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        score_total = evaluation_data.get("score_total", 0)
        st.metric("Score Total", f"{score_total:.3f}")
    
    with col2:
        total_riesgos = evaluation_data.get("total_riesgos", 0)
        st.metric("Total Riesgos", total_riesgos)
    
    with col3:
        riesgos_criticos = len(evaluation_data.get("riesgos_criticos", []))
        st.metric("Riesgos Críticos", riesgos_criticos)
    
    with col4:
        nivel_riesgo = evaluation_data.get("nivel_riesgo", "N/A")
        show_risk_badge(nivel_riesgo)

def show_criteria_breakdown(evaluation_data: dict):
    """Muestra desglose detallado por criterios"""
    if not evaluation_data:
        return
    
    criteria_mapping = {
        "alcance_tecnico": "Alcance Técnico",
        "precio_finanzas": "Precio y Finanzas",
        "cronograma": "Cronograma",
        "garantias_legal": "Garantías y Legal",
        "capacidad_operativa": "Capacidad Operativa"
    }
    
    st.markdown("#### 📊 Desglose por Criterios")
    
    for criterion_key, criterion_name in criteria_mapping.items():
        if criterion_key in evaluation_data:
            crit_data = evaluation_data[criterion_key]
            
            with st.expander(f"{criterion_name}", expanded=False):
                col1, col2 = st.columns([1, 2])
                
                with col1:
                    estado = crit_data.get('estado', 'N/A')
                    puntuacion = crit_data.get('puntuacion', 0)
                    
                    st.markdown(f"**Estado:** {estado}")
                    if isinstance(puntuacion, (int, float)):
                        st.progress(puntuacion)
                        st.caption(f"Puntuación: {puntuacion:.2f}/1.00")
                
                with col2:
                    justificacion = crit_data.get('justificacion', 'N/A')
                    if justificacion and justificacion != 'N/A':
                        st.markdown(f"**Justificación:** {justificacion}")
                    
                    riesgos = crit_data.get('riesgos', [])
                    if riesgos:
                        st.markdown("**Riesgos:**")
                        for riesgo in riesgos[:3]:  # Mostrar solo los primeros 3
                            st.markdown(f"• {riesgo}")

def show_comparison_chart(scores: dict):
    """Muestra gráfico comparativo de scores"""
    if not scores:
        return
    
    import plotly.express as px
    import pandas as pd
    
    # Preparar datos para el gráfico
    data = []
    for bidder, score_data in scores.items():
        if isinstance(score_data, dict) and "score_total" in score_data:
            data.append({
                "Oferente": bidder,
                "Score": score_data["score_total"],
                "Nivel Riesgo": score_data.get("nivel_riesgo", "N/A")
            })
    
    if data:
        df = pd.DataFrame(data)
        
        # Gráfico de barras
        fig = px.bar(
            df, 
            x="Oferente", 
            y="Score",
            color="Nivel Riesgo",
            color_discrete_map={
                "BAJO": "#28a745",
                "MEDIO": "#ffc107", 
                "ALTO": "#dc3545"
            },
            title="Comparativa de Scores por Oferente",
            labels={"Score": "Score Total", "Oferente": "Oferente"}
        )
        
        fig.update_layout(
            yaxis_range=[0, 1],
            showlegend=True
        )
        
        st.plotly_chart(fig, use_container_width=True)