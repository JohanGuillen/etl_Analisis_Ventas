from __future__ import annotations
import pandas as pd

# ---------------------------
# Helpers de normalización
# ---------------------------

def _clean_str(s: pd.Series) -> pd.Series:
   
    return s.astype(str).str.strip().replace({"None": "", "nan": ""})

def _clip(s: pd.Series, max_len: int) -> pd.Series:
    s = _clean_str(s)
    return s.str.slice(0, max_len)

def _to_int(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce").astype("Int64")

def _to_float(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")

def _to_date(s: pd.Series) -> pd.Series:
    dt = pd.to_datetime(s, errors="coerce")
    return dt.dt.date

# ---------------------------
# Dimensiones automáticas
# ---------------------------

def build_dimensions(customers: pd.DataFrame, products: pd.DataFrame, orders: pd.DataFrame):
    """
    Construye:
      Countries(CountryID, CountryName)
      Cities(CityID, CityName, CountryID)
      Categories(CategoryID, CategoryName)
      OrderStatus(StatusID, StatusName)
    basado en:
      customers: City, Country
      products: Category
      orders: Status
    """

    c = customers.copy()
    c["Country"] = _clean_str(c["Country"])
    c["City"] = _clean_str(c["City"])

    # Countries
    countries = (
        c.loc[c["Country"] != "", ["Country"]]
        .drop_duplicates()
        .sort_values("Country")
        .reset_index(drop=True)
    )
    countries["CountryID"] = range(1, len(countries) + 1)
    countries = countries.rename(columns={"Country": "CountryName"})[["CountryID", "CountryName"]]

    # Cities (CityName + CountryID)
    cities_raw = c.loc[(c["City"] != "") & (c["Country"] != ""), ["City", "Country"]].drop_duplicates()
    cities_raw = cities_raw.merge(
        countries, left_on="Country", right_on="CountryName", how="left"
    )
    cities_raw = cities_raw.sort_values(["City", "CountryID"]).reset_index(drop=True)
    cities_raw["CityID"] = range(1, len(cities_raw) + 1)
    cities = cities_raw.rename(columns={"City": "CityName"})[["CityID", "CityName", "CountryID"]]

    # Categories
    p = products.copy()
    p["Category"] = _clean_str(p["Category"])
    categories = (
        p.loc[p["Category"] != "", ["Category"]]
        .drop_duplicates()
        .sort_values("Category")
        .reset_index(drop=True)
    )
    categories["CategoryID"] = range(1, len(categories) + 1)
    categories = categories.rename(columns={"Category": "CategoryName"})[["CategoryID", "CategoryName"]]

    # OrderStatus
    o = orders.copy()
    o["Status"] = _clean_str(o["Status"])
    statuses = (
        o.loc[o["Status"] != "", ["Status"]]
        .drop_duplicates()
        .sort_values("Status")
        .reset_index(drop=True)
    )
    statuses["StatusID"] = range(1, len(statuses) + 1)
    statuses = statuses.rename(columns={"Status": "StatusName"})[["StatusID", "StatusName"]]

    country_map = dict(zip(countries["CountryName"], countries["CountryID"]))
    city_map = dict(zip(zip(cities["CityName"], cities["CountryID"]), cities["CityID"]))
    category_map = dict(zip(categories["CategoryName"], categories["CategoryID"]))
    status_map = dict(zip(statuses["StatusName"], statuses["StatusID"]))

    maps = {
        "country_map": country_map,
        "city_map": city_map,
        "category_map": category_map,
        "status_map": status_map,
    }

    dims = {
        "countries": countries,
        "cities": cities,
        "categories": categories,
        "order_status": statuses,
    }

    return dims, maps


def transform_customers(customers: pd.DataFrame, maps: dict) -> pd.DataFrame:
    df = customers.copy()

   
    df["FirstName"] = _clip(df["FirstName"], 50)
    df["LastName"]  = _clip(df["LastName"], 50)
    df["Email"]     = _clip(df["Email"], 100).str.lower()
    df["Phone"]     = _clip(df["Phone"], 15)

    df["City"]    = _clean_str(df["City"])
    df["Country"] = _clean_str(df["Country"])

    df["CustomerID"] = _to_int(df["CustomerID"])

    # CountryID y CityID
    df["CountryID"] = df["Country"].map(maps["country_map"]).astype("Int64")
    df["CityID"] = [
        maps["city_map"].get((city, cid), pd.NA)
        for city, cid in zip(df["City"], df["CountryID"])
    ]
    df["CityID"] = pd.Series(df["CityID"], dtype="Int64")

    
    df = df.drop_duplicates(subset=["CustomerID"])
    df = df.dropna(subset=["CustomerID", "FirstName", "LastName", "CityID"])

    out = df[["CustomerID", "FirstName", "LastName", "Email", "Phone", "CityID"]].copy()
    return out

def transform_products(products: pd.DataFrame, maps: dict) -> pd.DataFrame:
    df = products.copy()

    df["ProductID"] = _to_int(df["ProductID"])
    df["ProductName"] = _clip(df["ProductName"], 75)  
    df["Category"] = _clean_str(df["Category"])
    df["Price"] = _to_float(df["Price"])
    df["Stock"] = _to_int(df["Stock"])

    df["CategoryID"] = df["Category"].map(maps["category_map"]).astype("Int64")

    df = df.drop_duplicates(subset=["ProductID"])
    df = df.dropna(subset=["ProductID", "ProductName", "Price", "Stock", "CategoryID"])

    out = df[["ProductID", "ProductName", "Price", "Stock", "CategoryID"]].copy()
    return out

def transform_orders(orders: pd.DataFrame, maps: dict) -> pd.DataFrame:
    df = orders.copy()

    df["OrderID"] = _to_int(df["OrderID"])
    df["CustomerID"] = _to_int(df["CustomerID"])
    df["OrderDate"] = _to_date(df["OrderDate"])
    df["Status"] = _clip(df["Status"], 50)  

    df["StatusID"] = df["Status"].map(maps["status_map"]).astype("Int64")

    df = df.drop_duplicates(subset=["OrderID"])
    df = df.dropna(subset=["OrderID", "CustomerID", "OrderDate", "StatusID"])

    out = df.rename(columns={"OrderID": "OrdenID"})[["OrdenID", "CustomerID", "OrderDate", "StatusID"]].copy()
    return out

def transform_order_details(details: pd.DataFrame) -> pd.DataFrame:
    df = details.copy()

    df["OrderID"] = _to_int(df["OrderID"])
    df["ProductID"] = _to_int(df["ProductID"])
    df["Quantity"] = _to_int(df["Quantity"])
    df["TotalPrice"] = _to_float(df["TotalPrice"])

    df = df.drop_duplicates(subset=["OrderID", "ProductID"])
    df = df.dropna(subset=["OrderID", "ProductID", "Quantity", "TotalPrice"])

    out = df[["OrderID", "ProductID", "Quantity", "TotalPrice"]].copy()
    return out

# ---------------------------
# Validación de integridad (FK)
# ---------------------------

def validate_fk(customers_sql: pd.DataFrame, products_sql: pd.DataFrame, orders_sql: pd.DataFrame, details_sql: pd.DataFrame):
    """
    Valida:
      Orden.CustomerID existe en Cliente
      DetalleOrden.OrderID existe en Orden
      DetalleOrden.ProductID existe en Producto
    Retorna versiones filtradas (sin huérfanos) para no romper FKs al cargar.
    """
    customer_ids = set(customers_sql["CustomerID"].dropna().astype(int).tolist())
    product_ids = set(products_sql["ProductID"].dropna().astype(int).tolist())

    orders_ok = orders_sql[orders_sql["CustomerID"].astype(int).isin(customer_ids)].copy()
    order_ids_ok = set(orders_ok["OrdenID"].astype(int).tolist())

    details_ok = details_sql[
        details_sql["OrderID"].astype(int).isin(order_ids_ok)
        & details_sql["ProductID"].astype(int).isin(product_ids)
    ].copy()

    return orders_ok, details_ok