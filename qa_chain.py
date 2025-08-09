from langchain.chat_models import ChatOpenAI
from langchain.chains import RetrievalQA
from langchain.propmpts import PromptTemplate
from config import OPENAI_API_KEY, LLM_MODEL
from prompts import PROMPT_CHECK_REQUIREMENTS, PROMPT_SUMMARY_COMPARISON, PROMPT_CLASSIFY_SECTION
import json

def get_llm(temperature: float = 0.0):
    return ChatOpenAI(model=LLM_MODEL, temperature=temperature, openai_api_key=OPENAI_API_KEY)

def build_retrieval_qa(vectordb, k: int = 5, chain_type: str = "map_rerank"):
    """Construye un RetrievalQA usando la colección dada."""
    retriever = vectordb.as_retriever(search_type="similarity", search_kwargs={"k": k})
    llm = get_llm()
    qa = RetrievalQA.from_chain_type(llm=llm, chain_type=chain_type, retriever=retriever, return_source_documents=True)
    return qa

def evaluate_proposal_against_pliego(vectordb, bidder: str, top_k: int = 6):
    """
    Recupera fragmentos de pliego y de propuesta (filtrando por metadata)
    arma el prompt y manda al LLM para que devuelva la estructura JSON esperada.
    """
    llm= get_llm()
    # Recuperar fragmentos del pliego
    pliego_frags = vectordb.similarity_search("", k=top_k, filter={"doc_type":"pliego"}) #query vacio -> top-k por embedding
    propuesta_frags = vectordb.similarity_search("", k=top_k, filter={"doc_type":"propuesta", "bidder": bidder})
    pliego_text = "\n\n".join([d.page_content for d in pliego_frags])
    propuesta_text = "\n\n".join([d.page_content for d in propuesta_frags])
    prompt = PROMPT_CHECK_REQUIREMENTS.format(pliego=pliego_text, propuesta=propuesta_text)
    # Llamada LLM
    resp = llm.predict(prompt)
    # intentar parsear JSON
    try:
        parsed = json.loads(resp)
    except Exception:
        # Si no es JSON, devolver raw con una clave de error
        parsed = {"raw": resp}
    # incluir evidencias de los frags (metadatos) para trazabilidad
    evidence = {
        "pliego_sources": [{"text": d.page_content[:300], "meta": d.metadata} for d in pliego_frags],
        "propuesta_sources": [{"text": d.page_content[:300], "meta": d.metadata} for d in propuesta_frags]
    }
    return {"evaluation": parsed, "evidence": evidence}