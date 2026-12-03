"""
src/db.py
Módulo encargado de:
1. Conectarse a PostgreSQL usando las credenciales del archivo .env (usuario de solo lectura).
2. Leer automáticamente la estructura (tablas, columnas y relaciones) de superstore_db.
"""

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import URL

# Carga las variables del archivo secreto .env en memoria
load_dotenv()


def get_engine():
    """Crea y devuelve el motor de conexión seguro a PostgreSQL."""
    connection_url = URL.create(
        drivername="postgresql+psycopg2",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME"),
    )
    return create_engine(connection_url)


def get_schema_context(engine) -> str:
    """Lee tablas, columnas, tipos y llaves foráneas del esquema public."""
    inspector = inspect(engine)
    tablas = sorted(inspector.get_table_names(schema="public"))

    lineas = ["Esquema de la base de datos PostgreSQL (superstore_db):"]
    for tabla in tablas:
        lineas.append(f"\nTabla: {tabla}")

        columnas = inspector.get_columns(tabla, schema="public")
        for col in columnas:
            lineas.append(f"  - {col['name']} ({col['type']})")

        fks = inspector.get_foreign_keys(tabla, schema="public")
        for fk in fks:
            col_origen = ", ".join(fk["constrained_columns"])
            col_destino = ", ".join(fk["referred_columns"])
            lineas.append(
                f"  * FK: {col_origen} -> {fk['referred_table']}({col_destino})"
            )

    return "\n".join(lineas)


if __name__ == "__main__":
    # Prueba directa al ejecutar: python src/db.py
    engine = get_engine()
    with engine.connect() as conn:
        total_ordenes = conn.execute(text("SELECT COUNT(*) FROM orders")).scalar()
        print(f"Conexión exitosa como solo lectura. Total de filas en 'orders': {total_ordenes}\n")

    print(get_schema_context(engine))