import streamlit as st

def render_header():
    col1, col2 = st.columns([0.8, 0.2])
    with col1:
        st.markdown("<h1 style='color:#1A1415'>IA - Analizador de Licitaciones</h1>", unsafe_allow_html=True)
        st.markdown("**Reto1** - Optimización Inteligente de Procesos de Licitación")
    with col2:
        try:
            st.image("static/logo.png", width=60)
        except Exception:
            pass

def sidebar_project_creation():
    st.sidebar.header("Nueva licitación")
    project_name = st.sidebar.text_input("Nombre de la licitación", value="Licitación Ejemplo")
    create_proj = st.sidebar.button("Crear / Seleccionar licitación")
    return project_name, create_proj

def file_uploader_area():
    st.sidebar.markdown('### Subir documentos')
    pliego = st.sidebar.file_uploader("Pliego (1 PDF)", type="pdf", key="pliego_uploader")
    propuestas = st.sidebar.file_uploader("Propuestas (múltiples)", type="pdf", accept_multiple_files=True, key="propuestas_uploader")
    return pliego, propuestas

def show_semantic_badge(score: float):
    if score >= 0.75:
        st.success("Verde - Bajo riesgo")
    elif score >= 0.5:
        st.warning("Amarillo - Requiere revisión")
    else:
        st.error("Rojo - Alto riesgo")