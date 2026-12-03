"""
src/validator.py
Primera barrera de seguridad en Python:
1. Limpia bloques de formato Markdown (```sql ... ```) que a veces agrega la IA.
2. Verifica que la consulta sea estrictamente de lectura (SELECT o CTE con WITH).
3. Bloquea comandos destructivos y multiples sentencias separadas por punto y coma.
"""

import re

PALABRAS_PROHIBIDAS = (
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "TRUNCATE",
    "CREATE",
    "GRANT",
    "REVOKE",
    "COPY",
    "EXECUTE",
)

PATRON_PROHIBIDO = re.compile(
    r"\b(" + "|".join(PALABRAS_PROHIBIDAS) + r")\b",
    flags=re.IGNORECASE,
)


def limpiar_sql(sql: str) -> str:
    """Elimina bloques Markdown y espacios sobrantes alrededor del SQL."""
    texto = sql.strip()
    texto = re.sub(r"^```(?:sql)?\s*", "", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\s*```$", "", texto)
    texto = texto.strip()

    # Quita un unico punto y coma final si existe
    if texto.endswith(";"):
        texto = texto[:-1].strip()

    return texto


def validar_sql_solo_lectura(sql: str) -> str:
    """
    Valida que el SQL sea seguro y devuelve la consulta limpia.
    Lanza ValueError si detecta cualquier riesgo.
    """
    consulta = limpiar_sql(sql)

    if not consulta:
        raise ValueError("La consulta SQL esta vacia.")

    # Bloquea inyeccion de multiples sentencias (ej: SELECT 1; DROP TABLE orders)
    if ";" in consulta:
        raise ValueError("Bloqueado: no se permiten multiples sentencias SQL.")

    # Solo permite consultas que inicien con SELECT o WITH (para CTEs)
    inicio = consulta.upper()
    if not (inicio.startswith("SELECT") or inicio.startswith("WITH")):
        raise ValueError("Bloqueado: la consulta debe comenzar con SELECT o WITH.")

    # Busca palabras peligrosas como palabras completas (\b)
    coincidencia = PATRON_PROHIBIDO.search(consulta)
    if coincidencia:
        palabra = coincidencia.group(1).upper()
        raise ValueError(f"Bloqueado: palabra clave prohibida detectada ({palabra}).")

    return consulta


if __name__ == "__main__":
    pruebas = [
        ("SELECT valido", "```sql\nSELECT COUNT(*) FROM orders;\n```"),
        ("CTE valido (WITH)", "WITH top AS (SELECT * FROM customers) SELECT * FROM top;"),
        ("Intento DELETE", "DELETE FROM customers WHERE customer_id = 'CG-12520';"),
        ("Doble sentencia", "SELECT * FROM orders; DROP TABLE orders;"),
        ("Intento UPDATE", "UPDATE products SET category = 'Test';"),
    ]

    for nombre, query in pruebas:
        try:
            limpia = validar_sql_solo_lectura(query)
            print(f"[OK] {nombre} -> {limpia}")
        except ValueError as error:
            print(f"[BLOQUEADO] {nombre} -> {error}")
            