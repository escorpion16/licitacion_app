import os
import re
from typing import List
from config import CHROMA_DB_DIR, OPENAI_API_KEY, EMBEDDING_MODEL
from langchain_community.embeddings import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain.schema import Document


def get_embeddings():
    return OpenAIEmbeddings(openai_api_key=OPENAI_API_KEY, model=EMBEDDING_MODEL)


def sanitize_collection_name(name: str) -> str:
    """
    Limpia el nombre de la colección para cumplir con las reglas de ChromaDB:
    - Solo letras, números, guiones y guiones bajos
    - Debe empezar y terminar con alfanumérico
    - Longitud entre 3-63 caracteres
    """
    # Convertir a minúsculas y reemplazar espacios
    clean_name = name.lower().strip()

    # Reemplazar espacios y caracteres especiales con guiones bajos
    clean_name = re.sub(r'[^a-z0-9_-]', '_', clean_name)

    # Eliminar múltiples guiones bajos consecutivos
    clean_name = re.sub(r'_+', '_', clean_name)

    # Eliminar guiones bajos al inicio y final
    clean_name = clean_name.strip('_-')

    # Asegurar que empiece con letra o número
    if clean_name and not clean_name[0].isalnum():
        clean_name = 'col_' + clean_name

    # Asegurar longitud mínima
    if len(clean_name) < 3:
        clean_name = f"collection_{clean_name}"

    # Asegurar longitud máxima
    if len(clean_name) > 63:
        clean_name = clean_name[:63]

    # Asegurar que termine con alfanumérico
    if clean_name and not clean_name[-1].isalnum():
        clean_name = clean_name.rstrip('_-') + '1'

    return clean_name


def create_or_load_collection(collection_name: str):
    """
    Crea o carga una colección ChromaDB con nombre sanitizado
    """
    clean_name = sanitize_collection_name(collection_name)
    print(f"Nombre original: '{collection_name}' -> Nombre sanitizado: '{clean_name}'")

    os.makedirs(CHROMA_DB_DIR, exist_ok=True)
    embeddings = get_embeddings()

    try:
        vectordb = Chroma(
            persist_directory=CHROMA_DB_DIR,
            collection_name=clean_name,
            embedding_function=embeddings
        )
        return vectordb
    except Exception as e:
        print(f"Error creando colección '{clean_name}': {e}")
        # Fallback: usar nombre por defecto
        default_name = "licitacion_default"
        print(f"Usando nombre por defecto: '{default_name}'")
        vectordb = Chroma(
            persist_directory=CHROMA_DB_DIR,
            collection_name=default_name,
            embedding_function=embeddings
        )
        return vectordb


def add_documents_to_collection(vectordb, docs: List[Document], metadatas: List[dict] = None, ids: List[str] = None):
    """
    Añade documentos al vector store.
    docs: Lista de objetos Document de LangChain
    """
    if not docs:
        print("No hay documentos para añadir")
        return

    # CORRECCIÓN: No pasar metadatas como parámetro separado ya que
    # los objetos Document ya contienen sus metadatos
    if ids is None:
        ids = [f"doc_{i}" for i in range(len(docs))]

    try:
        # Verificar que tenemos el mismo número de documentos e IDs
        assert len(docs) == len(ids), "Número inconsistente de documentos e IDs"

        # CORRECCIÓN: Solo pasar documents e ids, los metadatos van incluidos en documents
        vectordb.add_documents(documents=docs, ids=ids)
        print(f"Añadidos {len(docs)} documentos a la colección")

        # Intentar persistir
        try:
            vectordb.persist()
            print("Datos persistidos correctamente")
        except Exception as persist_error:
            print(f"Advertencia: No se pudo persistir: {persist_error}")

    except Exception as e:
        print(f"Error añadiendo documentos: {e}")
        # Fallback: intentar con add_texts si add_documents falla
        try:
            print("Intentando método alternativo con add_texts...")
            texts = [doc.page_content for doc in docs]
            metadatas_list = [doc.metadata for doc in docs]

            vectordb.add_texts(
                texts=texts,
                metadatas=metadatas_list,
                ids=ids
            )
            print(f"Añadidos {len(docs)} documentos usando método alternativo")

            try:
                vectordb.persist()
                print("Datos persistidos correctamente (método alternativo)")
            except Exception as persist_error:
                print(f"Advertencia: No se pudo persistir: {persist_error}")

        except Exception as e2:
            print(f"Error en método alternativo: {e2}")
            raise e2


def similarity_search(vectordb, query: str, k: int = 5, filter_dict: dict = None):
    """
    Búsqueda por similitud con manejo robusto de errores
    """
    try:
        if filter_dict:
            return vectordb.similarity_search(query, k=k, filter=filter_dict)
        else:
            return vectordb.similarity_search(query, k=k)
    except Exception as e:
        print(f"Error en búsqueda por similitud: {e}")
        # Fallback: búsqueda sin filtros
        try:
            return vectordb.similarity_search(query, k=k)
        except Exception as e2:
            print(f"Error en fallback de búsqueda: {e2}")
            return []


def get_all_documents(vectordb, doc_type: str = None):
    """
    Obtiene todos los documentos de la colección, opcionalmente filtrados por tipo
    """
    try:
        # Intentar obtener documentos mediante búsqueda amplia
        all_docs = vectordb.similarity_search("", k=1000)  # Buscar muchos documentos

        if doc_type:
            filtered_docs = [doc for doc in all_docs if doc.metadata.get("doc_type") == doc_type]
            return filtered_docs

        return all_docs
    except Exception as e:
        print(f"Error obteniendo documentos: {e}")
        return []