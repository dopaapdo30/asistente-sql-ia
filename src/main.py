"""
src/main.py
Punto de entrada principal del Asistente SQL IA ("Preguntale a tus datos").
Flujo: Pregunta en espanol -> Gemini genera SQL -> Validador revisa seguridad
       -> PostgreSQL (solo lectura + limite de filas en codigo) ejecuta
       -> Pandas muestra la tabla.
"""

import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from db import get_engine, get_schema_context
from llm import generar_sql
from validator import validar_sql_solo_lectura

# Tope duro de seguridad en Python: aunque la IA olvide poner LIMIT,
# el programa nunca cargara ni mostrara mas de 100 filas.
MAX_FILAS = 100


def ejecutar_consulta(
    engine, sql: str, max_filas: int = MAX_FILAS
) -> tuple[pd.DataFrame, bool]:
    """
    Ejecuta una consulta SELECT validada aplicando un limite real de filas en Python.
    Devuelve una tupla: (DataFrame con hasta max_filas, indicador de si hubo recorte).
    """
    with engine.connect() as conn:
        # stream_results=True usa un cursor de servidor en PostgreSQL para evitar
        # cargar tablas gigantes completas en la memoria RAM de Python.
        resultado = conn.execution_options(stream_results=True).execute(text(sql))

        # Pedimos max_filas + 1 (101) para comprobar si existen mas registros
        # sin tener que traer el resto de la tabla.
        filas = resultado.fetchmany(max_filas + 1)
        columnas = list(resultado.keys())

    # Si llegaron mas filas que el tope, marcamos el recorte y cortamos a max_filas.
    fue_recortado = len(filas) > max_filas
    df = pd.DataFrame(filas[:max_filas], columns=columnas)
    return df, fue_recortado


def iniciar_asistente():
    print("=" * 60)
    print(f"  ASISTENTE SQL IA - superstore_db (Solo Lectura | Max {MAX_FILAS} filas)")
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
            df, fue_recortado = ejecutar_consulta(engine, sql_seguro)

            print("\nResultado:")
            if df.empty:
                print("La consulta se ejecuto correctamente, pero no devolvio filas.")
            else:
                print(df.to_string(index=False))
                if fue_recortado:
                    print(
                        f"\n[AVISO DE SEGURIDAD] Se mostraron solo las primeras {MAX_FILAS} filas "
                        "(la consulta devolvia mas registros)."
                    )

        except ValueError as error_seguridad:
            print(f"\n[BLOQUEADO POR SEGURIDAD] {error_seguridad}")
        except SQLAlchemyError as error_bd:
            print(f"\n[ERROR EN POSTGRESQL] {error_bd}")
        except Exception as error_general:
            print(f"\n[ERROR INESPERADO] {error_general}")

        print("\n" + "-" * 60 + "\n")


if __name__ == "__main__":
    iniciar_asistente()