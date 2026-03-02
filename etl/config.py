from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Settings:
    # SQL Server (Windows Authentication)
    SQL_SERVER: str = "JOHAN0901"
    SQL_DATABASE: str = "Analisis_Ventas"
    SQL_DRIVER: str = "ODBC Driver 17 for SQL Server"  

    # Paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    LOG_DIR: Path = BASE_DIR / "logs"

    # CSV filenames (esperados)
    CUSTOMERS_CSV: str = "customers.csv"
    PRODUCTS_CSV: str = "products.csv"
    ORDERS_CSV: str = "orders.csv"
    ORDER_DETAILS_CSV: str = "order_details.csv"

settings = Settings()