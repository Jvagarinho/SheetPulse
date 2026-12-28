"""Matching and aggregation for SheetPulse — single flattened sales dataframe."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from typing import List

import pandas as pd


def normalize_text(value) -> str:
    """Lowercase, strip accents, collapse whitespace."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.lower().split())


@dataclass
class SaleRow:
    customer_name: str
    customer_code: str
    article: str
    description: str
    quantity: float


@dataclass
class SearchResult:
    customer_name: str
    customer_code: str
    keyword: str
    total_quantity: float
    matches: List[SaleRow] = field(default_factory=list)


def _prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["_norm_article"] = df["article"].apply(normalize_text)
    df["_norm_desc"] = df["description"].apply(normalize_text)
    df["_norm_name"] = df["customer_name"].apply(normalize_text)
    df["_norm_code"] = df["customer_code"].apply(normalize_text)
    return df


def _tokenize(text: str) -> List[str]:
    """Split normalized text into non-empty tokens."""
    return [t for t in text.split() if t]


def _matches_keyword(norm_article: str, norm_desc: str, tokens: List[str]) -> bool:
    """True if every token appears in the article or description."""
    combined = norm_article + " " + norm_desc
    return all(tok in combined for tok in tokens)


def search(
    sales_df: pd.DataFrame,
    customer_name: str,
    customer_code: str,
    keyword: str,
) -> SearchResult:
    """Aggregate quantities for a customer whose article/description matches keyword."""
    if sales_df.empty:
        return SearchResult(
            customer_name="", customer_code="", keyword=keyword, total_quantity=0.0
        )

    tokens = _tokenize(normalize_text(keyword))
    if not tokens:
        return SearchResult(
            customer_name="", customer_code="", keyword=keyword, total_quantity=0.0
        )

    df = _prepare(sales_df)

    kw_mask = df.apply(
        lambda r: _matches_keyword(r["_norm_article"], r["_norm_desc"], tokens),
        axis=1,
    )
    df = df[kw_mask]
    if df.empty:
        return SearchResult(
            customer_name="", customer_code="", keyword=keyword, total_quantity=0.0
        )

    # Filtrar pelo cliente selecionado: match exato no nome normalizado (e código se disponível)
    name_q = normalize_text(customer_name) if customer_name else ""
    code_q = normalize_text(customer_code) if customer_code else ""

    if name_q:
        df = df[df["_norm_name"] == name_q]
    elif code_q:
        df = df[df["_norm_code"] == code_q]

    matches: List[SaleRow] = []
    for _, r in df.iterrows():
        matches.append(
            SaleRow(
                customer_name=r.get("customer_name") or "",
                customer_code=r.get("customer_code") or "",
                article=r["article"],
                description=r["description"],
                quantity=float(r["quantity"]),
            )
        )
    total = sum(m.quantity for m in matches)

    if matches:
        name = matches[0].customer_name
        code = matches[0].customer_code
    else:
        name = customer_name or ""
        code = customer_code or ""

    return SearchResult(
        customer_name=name,
        customer_code=code,
        keyword=keyword,
        total_quantity=total,
        matches=matches,
    )


def search_all_customers(sales_df: pd.DataFrame, keyword: str) -> List[SearchResult]:
    """Return every customer with matching sales, ordered by total quantity desc."""
    if sales_df.empty:
        return []

    tokens = _tokenize(normalize_text(keyword))
    if not tokens:
        return []

    df = _prepare(sales_df)

    kw_mask = df.apply(
        lambda r: _matches_keyword(r["_norm_article"], r["_norm_desc"], tokens),
        axis=1,
    )
    df = df[kw_mask]
    if df.empty:
        return []

    grouped = (
        df.groupby(["customer_code", "customer_name"], dropna=False)["quantity"]
        .sum()
        .reset_index()
    )

    results: List[SearchResult] = []
    for _, r in grouped.iterrows():
        code = r["customer_code"]
        name = r["customer_name"]
        sub = df[(df["customer_code"] == code) & (df["customer_name"] == name)]
        matches = [
            SaleRow(
                customer_name=m.get("customer_name") or "",
                customer_code=m.get("customer_code") or "",
                article=m["article"],
                description=m["description"],
                quantity=float(m["quantity"]),
            )
            for _, m in sub.iterrows()
        ]
        results.append(
            SearchResult(
                customer_name=name or "",
                customer_code=code or "",
                keyword=keyword,
                total_quantity=float(r["quantity"]),
                matches=matches,
            )
        )

    results.sort(key=lambda x: x.total_quantity, reverse=True)
    return results
