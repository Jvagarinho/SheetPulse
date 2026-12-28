"""SheetPulse — Streamlit app to cross client and sales data from one invoicing export."""

from __future__ import annotations

import os
from typing import Optional

import pandas as pd
import streamlit as st

from io_xlsx import load_excel_bytes
from matcher import search, search_all_customers, normalize_text

st.set_page_config(page_title="SheetPulse", page_icon="📊", layout="wide")

st.title("📊 SheetPulse")
st.caption("Cruze clientes e vendas de uma única exportação de faturação e busque por palavra-chave.")

APP_DIR = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "sales_df" not in st.session_state:
    st.session_state.sales_df: Optional[pd.DataFrame] = None
if "source_name" not in st.session_state:
    st.session_state.source_name = ""
if "last_results" not in st.session_state:
    st.session_state.last_results: list = []


def _list_local_xlsx() -> list[str]:
    if not os.path.isdir(APP_DIR):
        return []
    return sorted(
        f for f in os.listdir(APP_DIR) if f.lower().endswith(".xlsx")
    )


# ---------------------------------------------------------------------------
# Sidebar: data source
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("1. Origem dos dados")
    mode = st.radio(
        "Escolha a origem",
        options=["Enviar ficheiro .xlsx", "Usar ficheiro na pasta da app"],
        horizontal=False,
    )

    loaded = False
    if mode == "Enviar ficheiro .xlsx":
        up = st.file_uploader("Ficheiro de vendas (.xlsx)", type=["xlsx"])
        if up is not None:
            st.session_state.sales_df = load_excel_bytes(up.read(), up.name)
            st.session_state.source_name = up.name
            loaded = True
    else:
        local_files = _list_local_xlsx()
        if not local_files:
            st.info("Nenhum ficheiro .xlsx encontrado na pasta da app.")
        else:
            choice = st.selectbox("Selecionar ficheiro", options=local_files)
            if st.button("Carregar ficheiro selecionado", type="primary"):
                path = os.path.join(APP_DIR, choice)
                with open(path, "rb") as f:
                    st.session_state.sales_df = load_excel_bytes(f.read(), choice)
                st.session_state.source_name = choice
                loaded = True

    if loaded:
        st.success(f"Carregado: {st.session_state.source_name}")

    st.divider()
    st.header("2. Estatísticas")
    if st.session_state.sales_df is not None:
        df = st.session_state.sales_df
        st.write(f"Linhas de venda: {len(df):,}")
        st.write(f"Clientes distintos: {df['customer_code'].nunique():,}")
        st.write(f"Quantidade total: {df['quantity'].sum():,.0f}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
sales_df: Optional[pd.DataFrame] = st.session_state.sales_df

if sales_df is None or sales_df.empty:
    st.info("Carregue um ficheiro de vendas para começar.")
    st.divider()
    st.markdown(
        "<div style='text-align:center; color:#888; font-size:0.9rem; margin-top:2rem;'>"
        "Built with ❤️ by IterioTech de Jorge Vagarinho"
        "</div>",
        unsafe_allow_html=True,
    )
    st.stop()

st.subheader(f"Pré-visualização — {st.session_state.source_name}")
preview = sales_df[
    ["customer_code", "customer_name", "article", "description", "quantity"]
].head(10)
st.dataframe(preview, use_container_width=True, hide_index=True)

st.divider()
st.subheader("3. Buscar quantidade vendida")

search_mode = st.radio(
    "Modo de busca",
    options=["Por cliente específico", "Todos os clientes"],
    horizontal=True,
)

keyword = st.text_input(
    "Palavra-chave do artigo / descrição",
    placeholder="Ex.: luva 422",
    help="Busca por palavra(s) no artigo e na descrição, case-insensitive. "
    "Ex.: 'luva 422' encontra artigos/descrições que contenham ambas as palavras "
    "(todas as variantes de tamanho da luva modelo 422).",
)

customer_query = ""
selected_customer = None
if search_mode == "Por cliente específico":
    customer_options = sales_df[
        ["customer_code", "customer_name"]
    ].drop_duplicates().sort_values("customer_name")
    customer_labels = (
        customer_options["customer_name"].fillna("")
        + "  ("
        + customer_options["customer_code"].fillna("")
        + ")"
    )
    customer_map = dict(zip(customer_labels, customer_options["customer_code"]))

    st.markdown("**Cliente (nome ou código)**")
    cust_filter = st.text_input(
        "Filtrar clientes",
        placeholder="Escreva parte do nome ou código…",
        key="cust_filter",
    )
    if cust_filter:
        f = normalize_text(cust_filter)
        filtered = customer_labels[
            customer_labels.apply(lambda x: f in normalize_text(x))
        ]
    else:
        filtered = customer_labels.head(50)

    if len(filtered) == 0:
        st.warning("Nenhum cliente corresponde ao filtro.")
    else:
        chosen = st.selectbox(
            "Selecionar cliente",
            options=list(filtered),
            index=0,
            key="cust_select",
        )
        selected_customer = customer_map[chosen]
        selected_customer_name = chosen.split("  (")[0]

def _show_result(result) -> None:
    with st.container(border=True):
        label = result.customer_name or result.customer_code or "(sem nome)"
        st.markdown(
            f"**Cliente:** {label} "
            + (f"`({result.customer_code})`" if result.customer_code else "")
            + f"  |  **Palavra-chave:** `{result.keyword}`  |  "
            + f"**Quantidade total:** {result.total_quantity:g}"
        )
        if result.matches:
            match_df = pd.DataFrame(
                [
                    {
                        "código": m.customer_code,
                        "artigo": m.article,
                        "descrição": m.description,
                        "quantidade": m.quantity,
                    }
                    for m in result.matches
                ]
            )
            st.dataframe(match_df, use_container_width=True, hide_index=True)
        else:
            st.caption("Sem correspondências.")


def _export_to_xlsx(results: list, keyword: str) -> bytes:
    """Build an in-memory .xlsx with the search results and return its bytes."""
    import io as _io

    from openpyxl import Workbook
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Resultados"

    # Header info
    ws["A1"] = "SheetPulse — Resultado da pesquisa"
    ws["A2"] = f"Palavra-chave: {keyword}"
    ws["A3"] = f"Total de clientes com correspondência: {len(results)}"
    ws["A4"] = ""

    row = 6
    headers = ["Cliente", "Código", "Artigo", "Descrição", "Quantidade"]
    for col, h in enumerate(headers, start=1):
        ws.cell(row=row, column=col, value=h)
    row += 1

    for result in results:
        label = result.customer_name or result.customer_code or "(sem nome)"
        code = result.customer_code or ""
        if not result.matches:
            ws.cell(row=row, column=1, value=label)
            ws.cell(row=row, column=2, value=code)
            ws.cell(row=row, column=3, value="(sem correspondência)")
            ws.cell(row=row, column=4, value="")
            ws.cell(row=row, column=5, value=0)
            row += 1
        else:
            first = True
            for m in result.matches:
                if first:
                    ws.cell(row=row, column=1, value=label)
                    ws.cell(row=row, column=2, value=code)
                    first = False
                else:
                    ws.cell(row=row, column=1, value="")
                    ws.cell(row=row, column=2, value="")
                ws.cell(row=row, column=3, value=m.article)
                ws.cell(row=row, column=4, value=m.description)
                ws.cell(row=row, column=5, value=m.quantity)
                row += 1
            # Total row for this client
            ws.cell(row=row, column=1, value=f"TOTAL — {label}")
            ws.cell(row=row, column=2, value="")
            ws.cell(row=row, column=3, value="")
            ws.cell(row=row, column=4, value="Quantidade total")
            ws.cell(row=row, column=5, value=result.total_quantity)
            row += 1
            row += 1  # blank line between clients

    # Grand total
    grand_total = sum(r.total_quantity for r in results)
    ws.cell(row=row, column=1, value="TOTAL GERAL")
    ws.cell(row=row, column=5, value=grand_total)

    # Auto-width columns
    for col in range(1, 6):
        max_len = 0
        col_letter = get_column_letter(col)
        for r in range(1, row + 1):
            cell = ws[f"{col_letter}{r}"]
            if cell.value is not None:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max(max_len + 2, 12), 60)

    buf = _io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()


run = st.button("Buscar", type="primary")

if run:
    if not keyword:
        st.warning("Informe uma palavra-chave de artigo/descrição.")
        st.stop()

    if search_mode == "Por cliente específico":
        if not selected_customer:
            st.warning("Selecione um cliente na lista.")
            st.stop()
        result = search(sales_df, selected_customer_name, selected_customer, keyword)
        st.session_state.last_results = [result]
        _show_result(result)
    else:
        results = search_all_customers(sales_df, keyword)
        if not results:
            st.info("Nenhuma venda encontrada para essa palavra-chave.")
            st.session_state.last_results = []
            st.stop()
        st.session_state.last_results = results
        st.write(f"{len(results)} cliente(s) com vendas desse artigo:")
        for result in results:
            _show_result(result)

st.divider()

if st.session_state.last_results:
    xlsx_bytes = _export_to_xlsx(
        st.session_state.last_results, keyword if keyword else ""
    )
    st.download_button(
        label="📥 Exportar resultados para .xlsx",
        data=xlsx_bytes,
        file_name=f"sheetpulse_resultado_{keyword if keyword else 'todos'}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
else:
    st.button("📥 Exportar resultados para .xlsx", disabled=True)
