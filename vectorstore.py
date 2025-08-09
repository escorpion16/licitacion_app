from langchain.embeddings import OpenAIEmbeddings
from langchain.vectorstores import Chroma
from typing import List
from config import CHROMA_DB_DIR, OPENAI_API_KEY, EMBEDDING_MODEL
import os

def get_embeddings():
    return OpenAIEmbeddings(openai_api_key=OPENAI_API_KEY, model=EMBEDDING_MODEL)

def create_or_load_collection(collection_name: str):
    """Crea o carga una coleccion Chroma persistida en CHROMA_DB_DIR"""
    os.makedirs(CHROMA_DB_DIR, exist_ok=True)
    embeddings = get_embeddings()
    vectordb = Chroma(persist_directory=CHROMA_DB_DIR, collection_name=collection_name, embedding_function=embeddings)
    return vectordb

def add_documents_to_collection(vectordb, docs_texts: List[str], metadatas: List[dict], ids: List[str]):
    """
    Agrega documentos (chunks) a la colección
    docs_texts: lista de strings
    metadatas: lista de dicts
    ids: lista de ids (únicos)
    """
    vectordb.add_documents(docs_texts, metadatas=metadatas, ids=ids)
    # Chroma via LangChain gestiona persistencia; pero si tu chroma client necesita persist, se llama
    try:
        vectordb.persist()
    except Exception:
        pass

def similarity_search(vectordb, query: str, k: int = 5, filter: dict = None):
    """
    Retorna documents por similaridad. Si filter no es None, se pasa como metadata filter.
    Ejemplo filter: {"doc_type": "propuesta", "bidder":"Constructora X"}
    """
    if filter:
        return vectordb.similarity_search(query, k=k, filter=filter)
    return vectordb.similarity_search(query, k= k)