"""Excel IO for SheetPulse — single invoicing export with customer-name blocks.

The source .xlsx has one sheet with this repeating block structure:

    Nome: <cliente> (<n>)     <- customer header row (rest of columns empty)
    <cod_cliente> <artigo> <descricao> <quantidade> ...   <- n sales rows
    (blank row)
    Nome: <outro cliente> (<m>)
    ...

Each sales row is flattened into: customer_name, customer_code, article, description, quantity.
"""

from __future__ import annotations

import io
import re
from typing import Optional

import pandas as pd


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    return df


def _extract_customer_name(raw: str) -> Optional[str]:
    """Extract customer name from a 'Nome: <name> (<n>)' header cell."""
    if not raw or not raw.startswith("Nome:"):
        return None
    name = raw[len("Nome:"):].strip()
    name = re.sub(r"\s*\([^)]*\)\s*$", "", name).strip()
    return name or None


def parse_sales_file(df: pd.DataFrame) -> pd.DataFrame:
    """Parse the block-structured invoicing export into a flat sales dataframe."""
    df = _normalize_columns(df)

    required = {"entidade", "artigo", "quantidade"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Colunas em falta no ficheiro: {', '.join(sorted(missing))}")

    rows = []
    current_name: Optional[str] = None

    for _, row in df.iterrows():
        ent = str(row.get("entidade") or "").strip()
        if ent.lower() == "nan":
            ent = ""

        # Customer-name header starts a new block
        if ent.startswith("Nome:"):
            current_name = _extract_customer_name(ent)
            continue

        # Skip fully blank separator rows
        if ent == "" and row.isna().all():
            continue

        # Sales row: must have an article
        article = str(row.get("artigo") or "").strip()
        if article == "" or article.lower() == "nan":
            continue

        description = str(row.get("descrição") or row.get("descricao") or "").strip()
        quantity = pd.to_numeric(row.get("quantidade"), errors="coerce")
        if pd.isna(quantity):
            continue

        rows.append(
            {
                "customer_name": current_name,
                "customer_code": ent or None,
                "article": article,
                "description": description,
                "quantity": float(quantity),
            }
        )

    if not rows:
        return pd.DataFrame(
            columns=["customer_name", "customer_code", "article", "description", "quantity"]
        )
    return pd.DataFrame(rows)


def load_excel_bytes(data: bytes, name: str) -> pd.DataFrame:
    """Read .xlsx bytes and return the flattened sales dataframe."""
    df = pd.read_excel(io.BytesIO(data), dtype=str)
    df = df.dropna(how="all")
    if df.empty:
        return pd.DataFrame(
            columns=["customer_name", "customer_code", "article", "description", "quantity"]
        )
    return parse_sales_file(df)
