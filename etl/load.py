import pyodbc
import pandas as pd

# Orden de borrado (hijos -> padres) para no violar FKs
DELETE_ORDER = [
    "dbo.DetalleOrden",
    "dbo.Orden",
    "dbo.Producto",
    "dbo.Cliente",
    "dbo.Cities",
    "dbo.Countries",
    "dbo.Categories",
    "dbo.OrderStatus",
]

def delete_all(conn: pyodbc.Connection, logger) -> None:
    cur = conn.cursor()
    for tbl in DELETE_ORDER:
        logger.info(f"DELETE FROM {tbl} ...")
        cur.execute(f"DELETE FROM {tbl};")
    cur.close()

def insert_countries(conn: pyodbc.Connection, df: pd.DataFrame, logger) -> int:
    sql = "INSERT INTO dbo.Countries (CountryID, CountryName) VALUES (?, ?);"
    rows = list(df[["CountryID", "CountryName"]].itertuples(index=False, name=None))
    return _bulk_insert(conn, sql, rows, logger, "Countries")

def insert_cities(conn: pyodbc.Connection, df: pd.DataFrame, logger) -> int:
    sql = "INSERT INTO dbo.Cities (CityID, CityName, CountryID) VALUES (?, ?, ?);"
    rows = list(df[["CityID", "CityName", "CountryID"]].itertuples(index=False, name=None))
    return _bulk_insert(conn, sql, rows, logger, "Cities")

def insert_categories(conn: pyodbc.Connection, df: pd.DataFrame, logger) -> int:
    sql = "INSERT INTO dbo.Categories (CategoryID, CategoryName) VALUES (?, ?);"
    rows = list(df[["CategoryID", "CategoryName"]].itertuples(index=False, name=None))
    return _bulk_insert(conn, sql, rows, logger, "Categories")

def insert_order_status(conn: pyodbc.Connection, df: pd.DataFrame, logger) -> int:
    sql = "INSERT INTO dbo.OrderStatus (StatusID, StatusName) VALUES (?, ?);"
    rows = list(df[["StatusID", "StatusName"]].itertuples(index=False, name=None))
    return _bulk_insert(conn, sql, rows, logger, "OrderStatus")

def insert_customers(conn: pyodbc.Connection, df: pd.DataFrame, logger) -> int:
    sql = """
    INSERT INTO dbo.Cliente (CustomerID, FirstName, LastName, Email, Phone, CityID)
    VALUES (?, ?, ?, ?, ?, ?);
    """
    rows = list(
        df[["CustomerID", "FirstName", "LastName", "Email", "Phone", "CityID"]]
        .itertuples(index=False, name=None)
    )
    return _bulk_insert(conn, sql, rows, logger, "Cliente")

def insert_products(conn: pyodbc.Connection, df: pd.DataFrame, logger) -> int:
    sql = """
    INSERT INTO dbo.Producto (ProductID, ProductName, Price, Stock, CategoryID)
    VALUES (?, ?, ?, ?, ?);
    """
    rows = list(
        df[["ProductID", "ProductName", "Price", "Stock", "CategoryID"]]
        .itertuples(index=False, name=None)
    )
    return _bulk_insert(conn, sql, rows, logger, "Producto")

def insert_orders(conn: pyodbc.Connection, df: pd.DataFrame, logger) -> int:
    sql = """
    INSERT INTO dbo.Orden (OrdenID, CustomerID, OrderDate, StatusID)
    VALUES (?, ?, ?, ?);
    """
    rows = list(
        df[["OrdenID", "CustomerID", "OrderDate", "StatusID"]]
        .itertuples(index=False, name=None)
    )
    return _bulk_insert(conn, sql, rows, logger, "Orden")

def insert_order_details(conn: pyodbc.Connection, df: pd.DataFrame, logger) -> int:
    sql = """
    INSERT INTO dbo.DetalleOrden (OrderID, ProductID, Quantity, TotalPrice)
    VALUES (?, ?, ?, ?);
    """
    rows = list(
        df[["OrderID", "ProductID", "Quantity", "TotalPrice"]]
        .itertuples(index=False, name=None)
    )
    return _bulk_insert(conn, sql, rows, logger, "DetalleOrden")

# ---------- FIX: conversión de tipos numpy/pandas a tipos nativos ----------
def _py(v):
    """
    Convierte valores pandas/numpy a tipos nativos de Python para que pyodbc no falle.
    - pd.NA / NaN -> None
    - numpy.int64/float64/etc -> int/float
    """
    # pd.NA -> None
    if v is pd.NA:
        return None

    # NaN (float)
    if isinstance(v, float) and (v != v):
        return None

    # numpy scalar -> python scalar (int/float/bool)
    try:
        import numpy as np
        if isinstance(v, np.generic):
            return v.item()
    except Exception:
        pass

    return v

def _bulk_insert(conn: pyodbc.Connection, sql: str, rows: list[tuple], logger, label: str) -> int:
    if not rows:
        logger.info(f"{label}: 0 filas (nada que insertar).")
        return 0

    # Convertir cada fila a tipos nativos de Python
    clean_rows = [tuple(_py(x) for x in r) for r in rows]

    cur = conn.cursor()
    cur.fast_executemany = True
    cur.executemany(sql, clean_rows)
    affected = cur.rowcount
    cur.close()

    logger.info(f"{label}: insertadas {len(clean_rows)} filas.")
    return affected
# ------------------------------------------------------------------------

def count_rows(conn: pyodbc.Connection) -> dict[str, int]:
    tables = {
        "Countries": "dbo.Countries",
        "Cities": "dbo.Cities",
        "Categories": "dbo.Categories",
        "OrderStatus": "dbo.OrderStatus",
        "Cliente": "dbo.Cliente",
        "Producto": "dbo.Producto",
        "Orden": "dbo.Orden",
        "DetalleOrden": "dbo.DetalleOrden",
    }
    cur = conn.cursor()
    counts = {}
    for name, tbl in tables.items():
        cur.execute(f"SELECT COUNT(*) FROM {tbl};")
        counts[name] = int(cur.fetchone()[0])
    cur.close()
    return counts

def sample_selects(conn: pyodbc.Connection, logger, top_n: int = 10) -> None:
    """
    Útil para tu 'result set' de evidencia. Te imprime TOP N de cada tabla.
    """
    queries = [
        ("Countries", f"SELECT TOP {top_n} * FROM dbo.Countries ORDER BY CountryID;"),
        ("Cities", f"SELECT TOP {top_n} * FROM dbo.Cities ORDER BY CityID;"),
        ("Categories", f"SELECT TOP {top_n} * FROM dbo.Categories ORDER BY CategoryID;"),
        ("OrderStatus", f"SELECT TOP {top_n} * FROM dbo.OrderStatus ORDER BY StatusID;"),
        ("Cliente", f"SELECT TOP {top_n} * FROM dbo.Cliente ORDER BY CustomerID;"),
        ("Producto", f"SELECT TOP {top_n} * FROM dbo.Producto ORDER BY ProductID;"),
        ("Orden", f"SELECT TOP {top_n} * FROM dbo.Orden ORDER BY OrdenID;"),
        ("DetalleOrden", f"SELECT TOP {top_n} * FROM dbo.DetalleOrden ORDER BY OrderID, ProductID;"),
    ]
    cur = conn.cursor()
    for name, q in queries:
        logger.info(f"RESULT SET ({name}) -> {q}")
        cur.execute(q)
        rows = cur.fetchmany(top_n)
        for r in rows:
            logger.info(f"{name}: {tuple(r)}")
    cur.close()