# app.py - VERSIÓN FINAL CORREGIDA Y MEJORADA
import streamlit as st
import os, uuid, json
from ui_components import render_header, sidebar_project_creation, file_uploader_area, show_semantic_badge
from ingest import load_pdf_with_fallback, chunk_documents
from vectorstore import create_or_load_collection, add_documents_to_collection, get_all_documents
from qa_chain import evaluate_proposal_against_pliego
from scoring import compute_comprehensive_score, score_to_semantic, get_risk_color, analyze_proposal_strengths_weaknesses, generate_comparison_summary
from utils import export_detailed_report_pdf, create_project_directory, save_uploaded_file
import shutil

def clean_database_safely():
    """Limpia la base de datos de manera segura"""
    try:
        from config import CHROMA_DB_DIR
        
        # Limpiar session_state primero
        for key in ["collection", "evaluations", "scores", "comprehensive_scores"]:
            if key in st.session_state:
                del st.session_state[key]
        
        if not os.path.exists(CHROMA_DB_DIR):
            return True, "Base de datos ya estaba limpia"
        
        # Intentar eliminar archivos individualmente
        import time
        time.sleep(0.5)
        
        try:
            # En Windows, usar rmtree con manejo de errores
            shutil.rmtree(CHROMA_DB_DIR, ignore_errors=True)
            
            # Verificar si se eliminó completamente
            if os.path.exists(CHROMA_DB_DIR):
                # Si aún existe, intentar eliminar archivos individuales
                deleted_files = 0
                for root, dirs, files in os.walk(CHROMA_DB_DIR, topdown=False):
                    for file in files:
                        try:
                            os.remove(os.path.join(root, file))
                            deleted_files += 1
                        except:
                            pass
                    for dir in dirs:
                        try:
                            os.rmdir(os.path.join(root, dir))
                        except:
                            pass
                
                # Intentar eliminar el directorio principal
                try:
                    os.rmdir(CHROMA_DB_DIR)
                except:
                    pass
                
                # Si aún existe después de intentar limpiar
                if os.path.exists(CHROMA_DB_DIR):
                    return False, f"Algunos archivos están en uso. Se eliminaron {deleted_files} archivos. Usa 'Reiniciar' para completar."
            
            return True, "Base de datos limpiada exitosamente"
            
        except Exception as e:
            return False, f"Error al eliminar archivos: {e}"
            
    except Exception as e:
        return False, f"Error general: {e}"

st.set_page_config(page_title="Analizador de Licitaciones", layout="wide", initial_sidebar_state="expanded")

render_header()

# Agregar botón de limpieza de BD en sidebar
st.sidebar.markdown("### Gestión de Datos")
st.sidebar.info("💡 **Orden recomendado:** 1) Cerrar Conexiones, 2) Limpiar BD, 3) Reiniciar si es necesario")

col1, col2, col3 = st.sidebar.columns(3)

with col1:
    if st.sidebar.button("🗑️ Limpiar BD", help="Elimina todos los embeddings almacenados", type="secondary"):
        success, message = clean_database_safely()
        if success:
            st.sidebar.success(f"✅ {message}")
            st.rerun()
        else:
            st.sidebar.error(f"❌ {message}")
            st.sidebar.info("💡 Si persiste el error, usa el botón 'Reiniciar'")

with col2:
    if st.sidebar.button("🔒 Cerrar Conexiones", help="Cierra conexiones activas antes de limpiar", type="secondary"):
        try:
            # Limpiar session_state para cerrar conexiones
            for key in ["collection", "evaluations", "scores", "comprehensive_scores"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.sidebar.success("✅ Conexiones cerradas")
        except Exception as e:
            st.sidebar.error(f"❌ Error: {e}")

with col3:
    if st.sidebar.button("🔄 Reiniciar", help="Reinicia la aplicación para limpiar completamente", type="secondary"):
        st.rerun()

st.sidebar.markdown("---")

project_name, create_proj = sidebar_project_creation()

if create_proj:
    st.session_state["project"] = project_name
    st.success(f"Licitación seleccionada: {project_name}")

pliego_file, propuestas_files = file_uploader_area()

# Procesar pliego
if pliego_file:
    if st.sidebar.button("Procesar pliego"):
        try:
            with st.spinner("Procesando pliego..."):
                proj = st.session_state.get("project", "default_project")

                # Usar un nombre más simple y seguro para la colección
                col_name = f"licitacion_{hash(proj) % 10000}"  # Generar nombre seguro

                st.info(f"Creando colección: {col_name}")
                vectordb = create_or_load_collection(col_name)

                # Crear directorio temporal
                os.makedirs("data/tmp", exist_ok=True)
                pl_path = os.path.join("data", "tmp", f"{uuid.uuid4().hex}_{pliego_file.name}")

                # Guardar archivo
                with open(pl_path, "wb") as f:
                    f.write(pliego_file.getbuffer())

                st.info("Extrayendo texto del PDF...")
                docs = load_pdf_with_fallback(pl_path)

                st.info("Dividiendo en chunks...")
                chunks = chunk_documents(docs)

                # Añadir metadata a cada chunk
                for i, chunk in enumerate(chunks):
                    chunk.metadata.update({
                        "doc_type": "pliego",
                        "file_name": pliego_file.name,
                        "chunk_id": i,
                        "project": proj
                    })

                st.info(f"Indexando {len(chunks)} fragmentos...")

                # Generar IDs únicos para el pliego
                ids = [f"pliego_{i}_{uuid.uuid4().hex[:8]}" for i in range(len(chunks))]

                # Llamar a la función corregida
                add_documents_to_collection(vectordb, chunks, ids=ids)
                st.success("✅ Pliego procesado e indexado correctamente")
                st.session_state["collection"] = col_name

                # Limpiar archivo temporal
                try:
                    os.remove(pl_path)
                except:
                    pass

        except Exception as e:
            st.error(f"Error procesando pliego: {e}")
            st.error("Detalle del error:")
            st.exception(e)

# Procesar propuestas
if propuestas_files:
    st.sidebar.markdown("### Nombres de Oferentes")
    bidder_map = {}
    for i, f in enumerate(propuestas_files):
        default_bidder = f"Oferente_{i + 1}"
        bidder = st.sidebar.text_input(
            f"Oferente para {f.name}",
            value=default_bidder,
            key=f"bidder_{f.name}"
        )
        bidder_map[f.name] = bidder

    if st.sidebar.button("Procesar propuestas"):
        if "collection" not in st.session_state:
            st.error("❌ Debes procesar el pliego primero")
        else:
            try:
                with st.spinner("Procesando propuestas..."):
                    col_name = st.session_state["collection"]
                    vectordb = create_or_load_collection(col_name)

                    os.makedirs("data/tmp", exist_ok=True)
                    progress = st.sidebar.progress(0)
                    total = len(propuestas_files)

                    for idx, f in enumerate(propuestas_files):
                        st.info(f"Procesando {f.name}...")

                        tmp_path = os.path.join("data", "tmp", f"{uuid.uuid4().hex}_{f.name}")
                        with open(tmp_path, "wb") as out:
                            out.write(f.getbuffer())

                        docs = load_pdf_with_fallback(tmp_path)
                        chunks = chunk_documents(docs)

                        bidder = bidder_map.get(f.name, f"Oferente_{idx + 1}")

                        for i, chunk in enumerate(chunks):
                            chunk.metadata.update({
                                "doc_type": "propuesta",
                                "file_name": f.name,
                                "bidder": bidder,
                                "chunk_id": i,
                                "project": st.session_state.get("project", "default")
                            })

                        # Generar IDs únicos para cada propuesta
                        ids = [f"{bidder}_{i}_{uuid.uuid4().hex[:8]}" for i in range(len(chunks))]

                        # Llamar a la función corregida
                        add_documents_to_collection(vectordb, chunks, ids=ids)

                        progress.progress((idx + 1) / total)

                        # Limpiar archivo temporal
                        try:
                            os.remove(tmp_path)
                        except:
                            pass

                    st.success(f"✅ {total} propuestas procesadas correctamente")
                    st.session_state["collection"] = col_name

            except Exception as e:
                st.error(f"Error procesando propuestas: {e}")
                st.exception(e)

# Dashboard principal
if "collection" in st.session_state:
    col_name = st.session_state["collection"]

    try:
        vectordb = create_or_load_collection(col_name)

        st.markdown("## 📊 Dashboard de Análisis Comprehensivo")
        left, right = st.columns([2, 1])

        # Obtener lista de oferentes
        st.info("Obteniendo lista de oferentes...")
        propuesta_docs = get_all_documents(vectordb, doc_type="propuesta")
        bidders = set()
        for doc in propuesta_docs:
            bidder = doc.metadata.get("bidder")
            if bidder:
                bidders.add(bidder)
        bidders = sorted(list(bidders))

        st.success(f"Encontrados {len(bidders)} oferentes: {', '.join(bidders)}")

        with left:
            st.subheader("🔍 Evaluar Propuestas")
            if bidders and st.button("🚀 Evaluar todas las propuestas"):
                results = {}
                progress_bar = st.progress(0)

                for idx, b in enumerate(bidders):
                    with st.expander(f"Evaluando {b}...", expanded=False):
                        try:
                            res = evaluate_proposal_against_pliego(vectordb, b, top_k=6)
                            results[b] = res
                            st.success(f"✅ {b} evaluado")
                        except Exception as e:
                            st.error(f"❌ Error evaluando {b}: {e}")
                            results[b] = {
                                "evaluation": {
                                    "error": str(e),
                                    "alcance_tecnico": {"estado": "Error", "puntuacion": 0.0, "justificacion": "No se pudo evaluar", "riesgos": ["Error en evaluación"], "evidencia": "N/A"},
                                    "precio_finanzas": {"estado": "Error", "puntuacion": 0.0, "justificacion": "No se pudo evaluar", "riesgos": ["Error en evaluación"], "evidencia": "N/A"},
                                    "cronograma": {"estado": "Error", "puntuacion": 0.0, "justificacion": "No se pudo evaluar", "riesgos": ["Error en evaluación"], "evidencia": "N/A"},
                                    "garantias_legal": {"estado": "Error", "puntuacion": 0.0, "justificacion": "No se pudo evaluar", "riesgos": ["Error en evaluación"], "evidencia": "N/A"},
                                    "capacidad_operativa": {"estado": "Error", "puntuacion": 0.0, "justificacion": "No se pudo evaluar", "riesgos": ["Error en evaluación"], "evidencia": "N/A"},
                                    "score_total": 0.0,
                                    "recomendacion": "Error en evaluación automática",
                                    "riesgos_criticos": ["Error en evaluación"]
                                },
                                "evidence": {}
                            }

                    progress_bar.progress((idx + 1) / len(bidders))

                st.session_state["evaluations"] = results
                st.success("🎉 Evaluaciones completadas")

            elif not bidders:
                st.warning("⚠️ No se encontraron oferentes. Procesa las propuestas primero.")

            # Mostrar evaluaciones y ranking
            if "evaluations" in st.session_state:
                evals = st.session_state["evaluations"]
                comprehensive_scores = {}

                # Calcular scores comprehensivos
                for b, data in evals.items():
                    if "evaluation" in data:
                        evaluation = data["evaluation"]
                        comprehensive_score = compute_comprehensive_score(evaluation)
                        comprehensive_scores[b] = comprehensive_score

                st.session_state["comprehensive_scores"] = comprehensive_scores

                # Generar resumen comparativo
                comparison_summary = generate_comparison_summary(evals)
                st.session_state["comparison_summary"] = comparison_summary

                st.markdown("### 🏆 Ranking de Oferentes (Score Comprehensivo)")
                
                # Mostrar ranking con información detallada
                for i, (bidder, score_data) in enumerate(sorted(comprehensive_scores.items(), key=lambda x: x[1]["score_total"], reverse=True)):
                    with st.expander(f"🥇 {bidder} - Score: {score_data['score_total']:.3f}", expanded=(i==0)):
                        col1, col2, col3 = st.columns([1, 2, 1])
                        
                        with col1:
                            if i == 0:
                                st.markdown("🥇")
                            elif i == 1:
                                st.markdown("🥈")
                            elif i == 2:
                                st.markdown("🥉")
                            else:
                                st.markdown(f"#{i + 1}")
                        
                        with col2:
                            st.markdown(f"**{bidder}**")
                            st.metric("Score Total", f"{score_data['score_total']:.3f}")
                            
                            # Mostrar nivel de riesgo
                            risk_level = score_data.get("nivel_riesgo", "N/A")
                            risk_icon = get_risk_color(risk_level)
                            st.markdown(f"{risk_icon} **Nivel de Riesgo:** {risk_level}")
                            
                            # Mostrar total de riesgos
                            total_risks = score_data.get("total_riesgos", 0)
                            st.markdown(f"⚠️ **Total Riesgos:** {total_risks}")
                        
                        with col3:
                            show_semantic_badge(score_data['score_total'])
                            
                            # Botón para ver detalles
                            if st.button(f"Ver Detalles", key=f"details_{bidder}"):
                                st.session_state[f"show_details_{bidder}"] = True
                        
                        # Mostrar detalles si se solicita
                        if st.session_state.get(f"show_details_{bidder}", False):
                            st.markdown("#### 📋 Detalles de Evaluación")
                            
                            # Mostrar scores por criterio
                            scores_por_criterio = score_data.get("scores_por_criterio", {})
                            for criterio, crit_data in scores_por_criterio.items():
                                if isinstance(crit_data, dict):
                                    st.markdown(f"**{criterio.replace('_', ' ').title()}:**")
                                    st.markdown(f"- Estado: {crit_data.get('estado', 'N/A')}")
                                    st.markdown(f"- Score: {crit_data.get('score_final', 'N/A'):.2f}")
                                    
                                    riesgos = crit_data.get('riesgos', [])
                                    if riesgos:
                                        st.markdown(f"- Riesgos: {', '.join(riesgos[:3])}")
                            
                            # Mostrar recomendación
                            if "recomendacion" in score_data:
                                st.markdown(f"**💡 Recomendación:** {score_data['recomendacion']}")
                            
                            # Mostrar riesgos críticos
                            riesgos_criticos = score_data.get("riesgos_criticos", [])
                            if riesgos_criticos:
                                st.markdown("**🚨 Riesgos Críticos:**")
                                for riesgo in riesgos_criticos:
                                    st.markdown(f"- {riesgo}")

        with right:
            st.subheader("⚖️ Comparar Oferentes")
            if bidders:
                selected = st.multiselect(
                    "Selecciona oferentes:",
                    bidders,
                    default=bidders[:2] if len(bidders) >= 2 else bidders
                )

                if selected and "comprehensive_scores" in st.session_state:
                    for b in selected:
                        with st.container():
                            st.markdown(f"### {b}")
                            score_data = st.session_state["comprehensive_scores"].get(b, {})
                            score_total = score_data.get("score_total", 0)
                            
                            st.metric("Score Total", f"{score_total:.3f}")
                            show_semantic_badge(score_total)
                            
                            # Mostrar nivel de riesgo
                            risk_level = score_data.get("nivel_riesgo", "N/A")
                            risk_icon = get_risk_color(risk_level)
                            st.markdown(f"{risk_icon} **Riesgo:** {risk_level}")
                            
                            # Mostrar total de riesgos
                            total_risks = score_data.get("total_riesgos", 0)
                            st.markdown(f"⚠️ **Riesgos:** {total_risks}")

                            st.markdown("---")

                    # Botón para exportar reporte detallado
                    if st.button("📄 Exportar Reporte Detallado"):
                        try:
                            project_name = st.session_state.get("project", "Sin nombre")
                            evaluations = st.session_state.get("evaluations", {})
                            # Usar comprehensive_scores completo para mantener consistencia con la app
                            comprehensive_scores = st.session_state.get("comprehensive_scores", {})
                            
                            path = export_detailed_report_pdf(project_name, evaluations, comprehensive_scores)
                            
                            with open(path, "rb") as fh:
                                st.download_button(
                                    "📥 Descargar Reporte PDF",
                                    fh.read(),
                                    file_name=f"reporte_detallado_{project_name}_{col_name}.pdf",
                                    mime="application/pdf"
                                )
                            
                            st.success("✅ Reporte generado correctamente")
                            
                        except Exception as e:
                            st.error(f"Error generando reporte: {e}")
                            st.exception(e)
                            
            else:
                st.info("Procesa las propuestas para compararlas")

    except Exception as e:
        st.error(f"Error en dashboard: {e}")
        st.exception(e)
else:
    st.markdown("## 👋 Bienvenido al Analizador de Licitaciones")
    st.markdown("""
    ### Para comenzar:
    1. 📝 Crea una nueva licitación en el panel lateral
    2. 📄 Sube el pliego (documento base)
    3. 📋 Sube las propuestas de los oferentes  
    4. 🔍 Evalúa y compara automáticamente con IA
    5. 📊 Visualiza scores comprehensivos y análisis de riesgos
    6. 📄 Exporta reportes detallados con justificaciones
    """)
    st.info("👈 Usa el panel lateral para comenzar")
    
    # Mostrar características del sistema
    st.markdown("### 🚀 Características del Sistema:")
    st.markdown("""
    - **Evaluación Comprehensiva**: Análisis de 5 criterios clave con IA
    - **Detección de Riesgos**: Identificación automática de riesgos críticos
    - **Validación de Contratistas**: Verificación de RUC y capacidad legal
    - **Scoring Inteligente**: Sistema ponderado con penalización por riesgos
    - **Reportes Detallados**: Exportación PDF con justificaciones completas
    - **Comparativa Avanzada**: Análisis comparativo entre oferentes
    """)