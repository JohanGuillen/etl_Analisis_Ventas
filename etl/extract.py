from pathlib import Path
import pandas as pd

def _read_csv(path: Path) -> pd.DataFrame:
    # keep_default_na=False evita que strings vacíos se vuelvan NaN automáticamente
    return pd.read_csv(path, keep_default_na=False)

def extract_all(data_dir: Path, filenames: dict) -> dict[str, pd.DataFrame]:
    """
    filenames keys esperadas:
      customers, products, orders, order_details
    """
    customers = _read_csv(data_dir / filenames["customers"])
    products = _read_csv(data_dir / filenames["products"])
    orders = _read_csv(data_dir / filenames["orders"])
    order_details = _read_csv(data_dir / filenames["order_details"])

    return {
        "customers": customers,
        "products": products,
        "orders": orders,
        "order_details": order_details,
    }