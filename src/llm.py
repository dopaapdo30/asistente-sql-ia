"""
src/llm.py
Modulo encargado de traducir preguntas de negocio en espanol
a consultas SQL validas para PostgreSQL usando la API de Gemini.
"""

import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

MODELO_GEMINI = "gemini-3.5-flash-lite"

INSTRUCCIONES_SISTEMA = """
Eres un analista de datos experto en PostgreSQL.
Tu unica tarea es traducir preguntas de negocio en espanol a una consulta SQL valida.

Reglas estrictas:
1. Devuelve UNICAMENTE la consulta SQL, sin explicaciones, sin comentarios y sin bloques Markdown.
2. Usa exclusivamente las tablas, columnas y llaves foraneas del esquema proporcionado.
3. Genera SOLO consultas de lectura (SELECT o CTE con WITH). Nunca uses INSERT, UPDATE, DELETE, DROP ni ALTER.
4. Usa sintaxis valida de PostgreSQL y redondea montos de ventas con ROUND(SUM(...)::numeric, 2).
5. Ten en cuenta que los valores de texto en la base de datos estan en ingles:
   - category: 'Furniture', 'Office Supplies', 'Technology'
   - segment: 'Consumer', 'Corporate', 'Home Office'
   - region: 'Central', 'East', 'South', 'West'
6. Si la pregunta no indica un limite especifico y puede devolver muchas filas, agrega LIMIT 20.
"""


def generar_sql(pregunta: str, esquema_bd: str) -> str:
    """Envia la pregunta y el esquema a Gemini y devuelve el SQL generado."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("No se encontro GEMINI_API_KEY en el archivo .env.")

    client = genai.Client(api_key=api_key)

    prompt = (
        f"{esquema_bd}\n\n"
        f"Pregunta del usuario: {pregunta}\n\n"
        "Consulta SQL:"
    )

    response = client.models.generate_content(
        model=MODELO_GEMINI,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=INSTRUCCIONES_SISTEMA,
            temperature=0.0,
        ),
    )

    if not response.text:
        raise ValueError("Gemini no devolvio ninguna respuesta.")

    return response.text.strip()


if __name__ == "__main__":
    # Prueba directa integrando esquema real + Gemini + validador
    from db import get_engine, get_schema_context
    from validator import validar_sql_solo_lectura

    engine = get_engine()
    esquema = get_schema_context(engine)

    pregunta_prueba = "Cuales son las ventas totales por region ordenadas de mayor a menor?"
    print(f"Pregunta: {pregunta_prueba}\n")

    sql_crudo = generar_sql(pregunta_prueba, esquema)
    sql_seguro = validar_sql_solo_lectura(sql_crudo)

    print("SQL generado y validado:")
    print(sql_seguro)