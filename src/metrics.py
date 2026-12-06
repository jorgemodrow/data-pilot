from decimal import Decimal
import pandas as pd


def completed_orders(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["status"] == "concluido"].copy()


def receita_total(df: pd.DataFrame) -> Decimal:
    validos = completed_orders(df)
    return Decimal(validos["receita"].sum())


def total_pedidos(df: pd.DataFrame) -> int:
    return completed_orders(df)["pedido_id"].nunique()


def products_sold(df: pd.DataFrame) -> int:
    return int(completed_orders(df)["quantidade"].sum())


def unique_clients(df: pd.DataFrame) -> int:
    return completed_orders(df)["cliente_id"].nunique()


def ticket_medio(df: pd.DataFrame) -> Decimal:
    orders = total_pedidos(df)
    if orders == 0:
        return Decimal(0)
    return receita_total(df) / orders


def cancellation_fee(df: pd.DataFrame) -> float:
    total = df["pedido"].nunique()
    cancelled = df.loc[df["status"] == "cancelado", "pedido"].nunique()
    return (cancelled / total * 100) if total else 0.0


def receita_por_mes(df: pd.DataFrame) -> pd.DataFrame:
    valid = completed_orders(df)
    return valid.groupby("mes", as_index=False)[["receita"]].sum().sort_values(by="mes")