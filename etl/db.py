import pyodbc
from typing import Iterable, Any, Optional
from .config import settings

def get_connection() -> pyodbc.Connection:
    """
    Conexión a SQL Server usando Windows Authentication.
    Requiere ODBC Driver instalado.
    """
    conn_str = (
        f"DRIVER={{{settings.SQL_DRIVER}}};"
        f"SERVER={settings.SQL_SERVER};"
        f"DATABASE={settings.SQL_DATABASE};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str, autocommit=False)

def exec_sql(conn: pyodbc.Connection, sql: str, params: Optional[Iterable[Any]] = None) -> None:
    cur = conn.cursor()
    if params is None:
        cur.execute(sql)
    else:
        cur.execute(sql, params)
    cur.close()

def fetch_one(conn: pyodbc.Connection, sql: str, params: Optional[Iterable[Any]] = None):
    cur = conn.cursor()
    if params is None:
        cur.execute(sql)
    else:
        cur.execute(sql, params)
    row = cur.fetchone()
    cur.close()
    return row

def executemany(conn: pyodbc.Connection, sql: str, rows: list[tuple]) -> int:
    """
    Inserción por lote.
    """
    if not rows:
        return 0
    cur = conn.cursor()
    cur.fast_executemany = True
    cur.executemany(sql, rows)
    affected = cur.rowcount
    cur.close()
    return affected