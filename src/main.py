"""
src/main.py
Punto de entrada principal del Asistente SQL IA ("Preguntale a tus datos").
Flujo: Pregunta en espanol -> Gemini genera SQL -> Validador revisa seguridad
       -> PostgreSQL (solo lectura) ejecuta -> Pandas muestra la tabla.
"""

import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from db import get_engine, get_schema_context
from llm import generar_sql
from validator import validar_sql_solo_lectura


def ejecutar_consulta(engine, sql: str) -> pd.DataFrame:
    """Ejecuta una consulta SELECT validada y devuelve un DataFrame de pandas."""
    with engine.connect() as conn:
        return pd.read_sql_query(text(sql), conn)


def iniciar_asistente():
    print("=" * 60)
    print("  ASISTENTE SQL IA - superstore_db (Solo Lectura)")
    print("=" * 60)
    print("Conectando a PostgreSQL y leyendo el esquema...")

    engine = get_engine()
    esquema = get_schema_context(engine)
    print("Listo. Escribe tu pregunta en espanol (o escribe 'salir' para terminar).\n")

    while True:
        pregunta = input("Tu pregunta: ").strip()

        if not pregunta:
            continue

        if pregunta.lower() in ("salir", "exit", "quit"):
            print("Cerrando asistente. Hasta luego.")
            break

        try:
            print("\n1. Generando SQL con Gemini...")
            sql_crudo = generar_sql(pregunta, esquema)

            print("2. Validando seguridad del SQL...")
            sql_seguro = validar_sql_solo_lectura(sql_crudo)

            print("\nSQL validado:")
            print(sql_seguro)

            print("\n3. Ejecutando en PostgreSQL...")
            df = ejecutar_consulta(engine, sql_seguro)

            print("\nResultado:")
            if df.empty:
                print("La consulta se ejecuto correctamente, pero no devolvio filas.")
            else:
                print(df.to_string(index=False))

        except ValueError as error_seguridad:
            print(f"\n[BLOQUEADO POR SEGURIDAD] {error_seguridad}")
        except SQLAlchemyError as error_bd:
            print(f"\n[ERROR EN POSTGRESQL] {error_bd}")
        except Exception as error_general:
            print(f"\n[ERROR INESPERADO] {error_general}")

        print("\n" + "-" * 60 + "\n")


if __name__ == "__main__":
    iniciar_asistente()