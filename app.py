# app.py
import streamlit as st
import os, uuid, json
from ui_components import render_header, sidebar_project_creation, file_uploader_area, show_semantic_badge
from ingest import load_pdf_with_fallback, chunk_documents
from vectorstore import create_or_load_collection, add_documents_to_collection, similarity_search
from qa_chain import evaluate_proposal_against_pliego, build_retrieval_qa
from scoring import compute_weighted_score, score_to_semantic
from utils import export_report_pdf
from prompts import PROMPT_SUMMARY_COMPARISON
from config import CHROMA_DB_DIR

st.set_page_config(page_title="Analizador de Licitaciones", layout="wide", initial_sidebar_state="expanded")
render_header()

# Sidebar: crear / seleccionar proyecto
project_name, create_proj = sidebar_project_creation()
if create_proj:
    st.session_state["project"] = project_name
    st.success(f"Licitación seleccionada: {project_name}")

# Uploads
pliego_file, propuestas_files = file_uploader_area()

# Procesar Pliego
if pliego_file:
    if st.sidebar.button("Procesar pliego"):
        proj = st.session_state.get("project", "default_project")
        col_name = proj.replace(" ", "_")
        vectordb = create_or_load_collection(col_name)
        # guardar temporal
        os.makedirs("data/tmp", exist_ok=True)
        pl_path = os.path.join("data", "tmp", f"{uuid.uuid4().hex}_{pliego_file.name}")
        with open(pl_path, "wb") as f:
            f.write(pliego_file.getbuffer())
        docs = load_pdf_with_fallback(pl_path)
        chunks = chunk_documents(docs)
        texts = [c.page_content for c in chunks]
        metadatas = [{"doc_type":"pliego", "file_name":pliego_file.name, "page": c.metadata.get("page")} for c in chunks]
        ids = [f"pliego_{i}" for i in range(len(texts))]
        add_documents_to_collection(vectordb, texts, metadatas=metadatas, ids=ids)
        st.success("Pliego procesado e indexado.")
        st.session_state["collection"] = col_name

# Procesar propuestas (múltiples)
if propuestas_files:
    st.sidebar.markdown("Ingrese nombre del oferente para cada propuesta:")
    bidder_map = {}
    for f in propuestas_files:
        bidder = st.sidebar.text_input(f"Nombre del oferente para {f.name}", key=f"bidder_{f.name}")
        bidder_map[f.name] = bidder or f.name.replace(".pdf","")

    if st.sidebar.button("Procesar propuestas"):
        proj = st.session_state.get("project", "default_project")
        col_name = st.session_state.get("collection", proj.replace(" ", "_"))
        vectordb = create_or_load_collection(col_name)
        os.makedirs("data/tmp", exist_ok=True)
        progress = st.sidebar.progress(0)
        total = len(propuestas_files)
        for idx, f in enumerate(propuestas_files):
            tmp_path = os.path.join("data", "tmp", f"{uuid.uuid4().hex}_{f.name}")
            with open(tmp_path, "wb") as out:
                out.write(f.getbuffer())
            docs = load_pdf_with_fallback(tmp_path)
            chunks = chunk_documents(docs)
            texts = [c.page_content for c in chunks]
            bidder = bidder_map.get(f.name)
            metadatas = [{"doc_type":"propuesta", "file_name": f.name, "bidder": bidder, "page": c.metadata.get("page")} for c in chunks]
            ids = [f"{bidder}_{i}" for i in range(len(texts))]
            add_documents_to_collection(vectordb, texts, metadatas=metadatas, ids=ids)
            progress.progress(int((idx+1)/total*100))
        st.success(f"{total} propuestas procesadas e indexadas.")
        st.session_state["collection"] = col_name

# Dashboard: análisis y comparativa
if "collection" in st.session_state:
    col_name = st.session_state["collection"]
    vectordb = create_or_load_collection(col_name)
    st.markdown("## Dashboard")
    left, right = st.columns([2,1])

    # Listar oferentes (leer metadatas)
    try:
        # Obtén metadatas (este método depende de la versión de Chroma/langchain)
        all_docs = vectordb._collection.get(include=["metadatas"])  # acceso directo al cliente Chroma
        bidders = set()
        for m in all_docs["metadatas"]:
            if m.get("doc_type") == "propuesta":
                bidders.add(m.get("bidder"))
        bidders = sorted(list(bidders))
    except Exception:
        bidders = []  # fallback; implementa otro mecanismo si necessary

    with left:
        st.subheader("Evaluar propuestas")
        if st.button("Evaluar todas las propuestas"):
            results = {}
            for b in bidders:
                st.info(f"Evaluando {b} ...")
                res = evaluate_proposal_against_pliego(vectordb, b, top_k=6)
                results[b] = res
            st.session_state["evaluations"] = results
            st.success("Evaluaciones completadas.")

        if "evaluations" in st.session_state:
            evals = st.session_state["evaluations"]
            # calcular scores
            scores = {}
            for b, data in evals.items():
                evaluation = data.get("evaluation", {})
                # extraer campos (puede variar según el JSON devuelto)
                criteria_status = {
                    "Precio": evaluation.get("Precio", {}).get("estado", "No cumple"),
                    "Alcance técnico": evaluation.get("Alcance técnico", {}).get("estado", "No cumple"),
                    "Garantía": evaluation.get("Garantía", {}).get("estado", "No cumple"),
                    "Cronograma": evaluation.get("Cronograma", {}).get("estado", "No cumple"),
                }
                scores[b] = compute_weighted_score(criteria_status)
            st.session_state["scores"] = scores
            st.write("### Ranking (basado en scoring heurístico)")
            ranking = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            st.table(ranking)

    with right:
        st.subheader("Comparar oferentes")
        selected = st.multiselect("Selecciona oferentes para comparar", bidders, default=bidders[:2])
        if selected and "evaluations" in st.session_state and "scores" in st.session_state:
            cols = st.columns(len(selected))
            for i, b in enumerate(selected):
                with cols[i]:
                    st.markdown(f"#### {b}")
                    sc = st.session_state["scores"].get(b, 0)
                    st.metric("Score", sc)
                    show_semantic_badge(sc)
                    # mostrar evidencia: top 3 fragments
                    try:
                        frags = vectordb.similarity_search("", k=3, filter={"doc_type":"propuesta", "bidder":b})
                        for fr in frags:
                            st.markdown(f"> {fr.page_content[:300]}...")
                            st.caption(f"Fuente: {fr.metadata.get('file_name')} p:{fr.metadata.get('page')}")
                    except Exception:
                        st.write("No hay evidencia recuperada (ajusta filter API)")

            if st.button("Exportar comparativa (PDF)"):
                # generar contenido simple
                content = "Comparativa de oferentes\n\n"
                for b in selected:
                    content += f"Oferente: {b}\nScore: {st.session_state['scores'].get(b)}\n\n"
                path = export_report_pdf("comparativa.pdf", f"Comparativa_{col_name}", content)
                with open(path, "rb") as fh:
                    st.download_button("Descargar comparativa", fh, file_name=f"comparativa_{col_name}.pdf")

    st.markdown("---")
    st.markdown("### Notas")
    st.info("Las evaluaciones dependen de la calidad del pliego y de las propuestas. Donde la IA no es concluyente, marcar 'Requiere revisión' y revisar manualmente.")
