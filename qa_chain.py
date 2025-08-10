import json
from config import OPENAI_API_KEY, LLM_MODEL
from prompts import PROMPT_CHECK_REQUIREMENTS
from langchain_community.chat_models import ChatOpenAI


def get_llm(temperature: float = 0.0):
    return ChatOpenAI(model=LLM_MODEL, temperature=temperature, openai_api_key=OPENAI_API_KEY)


def evaluate_proposal_against_pliego(vectordb, bidder: str, top_k: int = 6):
    llm = get_llm()

    # Recuperar fragmentos del pliego y de la propuesta
    try:
        # Buscar documentos del pliego
        pliego_docs = []
        propuesta_docs = []

        # Obtener todos los documentos y filtrar manualmente
        all_docs = vectordb.similarity_search("", k=top_k * 3)  # Buscar más documentos para filtrar

        for doc in all_docs:
            if doc.metadata.get("doc_type") == "pliego":
                pliego_docs.append(doc)
            elif doc.metadata.get("doc_type") == "propuesta" and doc.metadata.get("bidder") == bidder:
                propuesta_docs.append(doc)

        # Limitar a top_k documentos
        pliego_frags = pliego_docs[:top_k]
        propuesta_frags = propuesta_docs[:top_k]

    except Exception as e:
        print(f"Error retrieving documents: {e}")
        # Fallback: obtener documentos sin filtro
        all_docs = vectordb.similarity_search("", k=top_k * 2)
        pliego_frags = [d for d in all_docs if d.metadata.get("doc_type") == "pliego"][:top_k]
        propuesta_frags = [d for d in all_docs if d.metadata.get("doc_type") == "propuesta"
                           and d.metadata.get("bidder") == bidder][:top_k]

    pliego_text = "\n\n".join([d.page_content for d in pliego_frags])
    propuesta_text = "\n\n".join([d.page_content for d in propuesta_frags])

    prompt = PROMPT_CHECK_REQUIREMENTS.format(pliego=pliego_text, propuesta=propuesta_text)

    try:
        resp = llm.predict(prompt)
        parsed = json.loads(resp)
    except json.JSONDecodeError:
        # Si no puede parsear JSON, crear estructura básica
        parsed = {
            "Garantía": {"estado": "No evaluado", "justification": "Error en evaluación", "evidence": "N/A"},
            "Cronograma": {"estado": "No evaluado", "justification": "Error en evaluación", "evidence": "N/A"},
            "Alcance técnico": {"estado": "No evaluado", "justification": "Error en evaluación", "evidence": "N/A"},
            "Precio": {"estado": "No evaluado", "value": None, "justification": "Error en evaluación",
                       "evidence": "N/A"}
        }
    except Exception as e:
        print(f"Error in LLM evaluation: {e}")
        parsed = {"error": str(e)}

    evidence = {
        "pliego_sources": [{"text": d.page_content[:300], "meta": d.metadata} for d in pliego_frags],
        "propuesta_sources": [{"text": d.page_content[:300], "meta": d.metadata} for d in propuesta_frags]
    }

    return {"evaluation": parsed, "evidence": evidence}