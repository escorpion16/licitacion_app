# app.py - VERSIÓN FINAL CORREGIDA
import streamlit as st
import os, uuid, json
from ui_components import render_header, sidebar_project_creation, file_uploader_area, show_semantic_badge
from ingest import load_pdf_with_fallback, chunk_documents
from vectorstore import create_or_load_collection, add_documents_to_collection, get_all_documents
from qa_chain import evaluate_proposal_against_pliego
from scoring import compute_weighted_score, score_to_semantic
from utils import export_report_pdf
import shutil

st.set_page_config(page_title="Analizador de Licitaciones", layout="wide", initial_sidebar_state="expanded")

render_header()

# Agregar botón de limpieza de BD en sidebar
st.sidebar.markdown("### Gestión de Datos")
if st.sidebar.button("🗑️ Limpiar Base de Datos", help="Elimina todos los embeddings almacenados"):
    try:
        from config import CHROMA_DB_DIR

        if os.path.exists(CHROMA_DB_DIR):
            shutil.rmtree(CHROMA_DB_DIR)
            st.sidebar.success("Base de datos limpiada")
            # Limpiar session_state
            for key in ["collection", "evaluations", "scores"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()
    except Exception as e:
        st.sidebar.error(f"Error: {e}")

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

        st.markdown("## 📊 Dashboard de Análisis")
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
                                    "Precio": {"estado": "Error", "justification": "No se pudo evaluar"},
                                    "Garantía": {"estado": "Error", "justification": "No se pudo evaluar"},
                                    "Cronograma": {"estado": "Error", "justification": "No se pudo evaluar"},
                                    "Alcance técnico": {"estado": "Error", "justification": "No se pudo evaluar"}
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
                scores = {}

                for b, data in evals.items():
                    evaluation = data.get("evaluation", {})
                    criteria_status = {
                        "Precio": evaluation.get("Precio", {}).get("estado", "No cumple"),
                        "Alcance técnico": evaluation.get("Alcance técnico", {}).get("estado", "No cumple"),
                        "Garantía": evaluation.get("Garantía", {}).get("estado", "No cumple"),
                        "Cronograma": evaluation.get("Cronograma", {}).get("estado", "No cumple"),
                    }
                    scores[b] = compute_weighted_score(criteria_status)

                st.session_state["scores"] = scores

                st.markdown("### 🏆 Ranking de Oferentes")
                ranking = sorted(scores.items(), key=lambda x: x[1], reverse=True)

                # Mostrar ranking con colores
                for i, (bidder, score) in enumerate(ranking):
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
                    with col3:
                        show_semantic_badge(score)

        with right:
            st.subheader("⚖️ Comparar Oferentes")
            if bidders:
                selected = st.multiselect(
                    "Selecciona oferentes:",
                    bidders,
                    default=bidders[:2] if len(bidders) >= 2 else bidders
                )

                if selected and "scores" in st.session_state:
                    for b in selected:
                        with st.container():
                            st.markdown(f"### {b}")
                            score = st.session_state["scores"].get(b, 0)
                            st.metric("Score Total", f"{score:.3f}")
                            show_semantic_badge(score)

                            # Mostrar detalles de evaluación
                            if "evaluations" in st.session_state:
                                eval_data = st.session_state["evaluations"].get(b, {})
                                evaluation = eval_data.get("evaluation", {})

                                for criterio in ["Precio", "Garantía", "Cronograma", "Alcance técnico"]:
                                    if criterio in evaluation:
                                        estado = evaluation[criterio].get("estado", "N/A")
                                        st.caption(f"**{criterio}**: {estado}")

                            st.markdown("---")

                    if st.button("📄 Exportar Comparativa"):
                        content = f"COMPARATIVA DE OFERENTES\n"
                        content += f"Proyecto: {st.session_state.get('project', 'Sin nombre')}\n\n"

                        for b in selected:
                            score = st.session_state['scores'].get(b, 0)
                            content += f"OFERENTE: {b}\n"
                            content += f"Score: {score:.3f}\n"
                            content += f"Clasificación: {score_to_semantic(score)}\n\n"

                        try:
                            path = export_report_pdf("comparativa.pdf", "Comparativa de Licitación", content)
                            with open(path, "rb") as fh:
                                st.download_button(
                                    "📥 Descargar PDF",
                                    fh.read(),
                                    file_name=f"comparativa_{col_name}.pdf",
                                    mime="application/pdf"
                                )
                        except Exception as e:
                            st.error(f"Error generando PDF: {e}")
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
    4. 🔍 Evalúa y compara automáticamente
    """)
    st.info("👈 Usa el panel lateral para comenzar")