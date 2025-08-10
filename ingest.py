from langchain_community.document_loaders import PDFPlumberLoader
from langchain.text_splitter import CharacterTextSplitter
from langchain.schema import Document
from typing import List
from utils import ocr_pdf_to_text
import os

def load_pdf_native(path: str) -> List[Document]:
    """Carga un PDF nativo (texto seleccionable) usando PDFPlumberLoader."""
    loader = PDFPlumberLoader(path)
    docs = loader.load()
    return docs

def load_pdf_with_fallback(path: str) -> List[Document]:
    """
    Intenta cargar el PDF de forma nativa; si extrae poco texto,
    hace OCR de todas las páginas y devuelve como un solo Document.
    """
    docs = load_pdf_native(path)
    # si los docs estan vacios o muy cortos, usar OCR
    total_chars = sum(len(d.page_content.strip()) for d in docs) if docs else 0
    if total_chars < 200: # umbral heuristico
        print("PDF parece escaneado. Ejecutando OCR...")
        ocr_text = ocr_pdf_to_text(path)
        return [Document(page_content=ocr_text, meta={"source": os.path.basename(path)})]
    return docs

def chunk_documents(docs: List[Document], chunk_size: int = 1200, chunk_overlap: int = 200) -> List[Document]:
    """Divide documentos en chunks para embeddings"""
    splitter = CharacterTextSplitter(chunk_size=chunk_size,chunk_overlap=chunk_overlap)
    chunks = splitter.split_documents(docs)
    return chunks
