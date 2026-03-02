from etl.config import settings
from etl.logger import build_logger
from etl.db import get_connection, fetch_one
from etl.extract import extract_all
from etl.transform import (
    build_dimensions,
    transform_customers,
    transform_products,
    transform_orders,
    transform_order_details,
    validate_fk,
)
from etl.load import (
    delete_all,
    insert_countries,
    insert_cities,
    insert_categories,
    insert_order_status,
    insert_customers,
    insert_products,
    insert_orders,
    insert_order_details,
    count_rows,
    sample_selects,
)

def main():
    logger = build_logger(settings.LOG_DIR)

    logger.info("=== ETL Analisis_Ventas: INICIO ===")
    logger.info(f"Server: {settings.SQL_SERVER} | DB: {settings.SQL_DATABASE}")

    # Validar CSVs
    expected = [
        settings.DATA_DIR / settings.CUSTOMERS_CSV,
        settings.DATA_DIR / settings.PRODUCTS_CSV,
        settings.DATA_DIR / settings.ORDERS_CSV,
        settings.DATA_DIR / settings.ORDER_DETAILS_CSV,
    ]
    missing = [str(p) for p in expected if not p.exists()]
    if missing:
        logger.error("Faltan CSV en /data/:")
        for m in missing:
            logger.error(f" - {m}")
        return

    # Probar conexión
    try:
        conn = get_connection()
        row = fetch_one(conn, "SELECT DB_NAME() AS CurrentDB;")
        conn.close()
        logger.info(f"Conexión OK. DB actual: {row[0] if row else 'desconocida'}")
    except Exception as e:
        logger.exception(f"Error conectando a SQL Server: {e}")
        return

    # =========================
    # PARTE 2: Extract + Transform
    # =========================
    files = {
        "customers": settings.CUSTOMERS_CSV,
        "products": settings.PRODUCTS_CSV,
        "orders": settings.ORDERS_CSV,
        "order_details": settings.ORDER_DETAILS_CSV,
    }
    raw = extract_all(settings.DATA_DIR, files)

    logger.info(f"RAW customers: {raw['customers'].shape}")
    logger.info(f"RAW products: {raw['products'].shape}")
    logger.info(f"RAW orders: {raw['orders'].shape}")
    logger.info(f"RAW order_details: {raw['order_details'].shape}")

    dims, maps = build_dimensions(raw["customers"], raw["products"], raw["orders"])

    customers_sql = transform_customers(raw["customers"], maps)
    products_sql = transform_products(raw["products"], maps)
    orders_sql = transform_orders(raw["orders"], maps)
    details_sql = transform_order_details(raw["order_details"])

    # Validar FK (filtra huérfanos si existieran)
    orders_sql, details_sql = validate_fk(customers_sql, products_sql, orders_sql, details_sql)

    logger.info(f"DIM Countries: {dims['countries'].shape}")
    logger.info(f"DIM Cities: {dims['cities'].shape}")
    logger.info(f"DIM Categories: {dims['categories'].shape}")
    logger.info(f"DIM OrderStatus: {dims['order_status'].shape}")

    logger.info(f"SQL Cliente: {customers_sql.shape}")
    logger.info(f"SQL Producto: {products_sql.shape}")
    logger.info(f"SQL Orden: {orders_sql.shape}")
    logger.info(f"SQL DetalleOrden: {details_sql.shape}")

    # =========================
    # PARTE 3: LOAD (DELETE + INSERT)
    # =========================
    conn = None
    try:
        conn = get_connection()
        logger.info("Iniciando transacción...")

        # 1) Limpiar tablas (para carga limpia y conteos exactos)
        delete_all(conn, logger)

        # 2) Insertar en orden correcto (padres -> hijos)
        insert_countries(conn, dims["countries"], logger)
        insert_cities(conn, dims["cities"], logger)
        insert_categories(conn, dims["categories"], logger)
        insert_order_status(conn, dims["order_status"], logger)

        insert_customers(conn, customers_sql, logger)
        insert_products(conn, products_sql, logger)
        insert_orders(conn, orders_sql, logger)
        insert_order_details(conn, details_sql, logger)

        # 3) Commit
        conn.commit()
        logger.info("COMMIT OK ")

       
        counts = count_rows(conn)
        logger.info("=== CONTEO DE REGISTROS POR TABLA ===")
        for k, v in counts.items():
            logger.info(f"{k}: {v}")

        
        sample_selects(conn, logger, top_n=10)

    except Exception as e:
        if conn is not None:
            conn.rollback()
        logger.exception(f"Error en LOAD. Se hizo ROLLBACK: {e}")
    finally:
        if conn is not None:
            conn.close()

    logger.info("=== ETL Analisis_Ventas: FIN ===")

if __name__ == "__main__":
    main()