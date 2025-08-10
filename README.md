# Analizador de Licitaciones - Reto 1

## Requisitos
- Python 3.10+
- OpenAI API key

## Instalación
pip install -r requirements.txt
copiar .env con OPENAI_API_KEY

## Ejecución
streamlit run app.py

## Flujo
1. Crear licitación.
2. Subir pliego (1 PDF).
3. Subir N propuestas (PDF).
4. Evaluar propuestas.
5. Comparar y exportar.

## Notas
- OCR activado si documento parece escaneado.
- Metadatos: cada chunk guarda doc_type y bidder.
