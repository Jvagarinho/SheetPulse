# SheetPulse

App desktop (Streamlit) que cruza clientes e vendas a partir de **uma única exportação de faturação (.xlsx)** e permite pesquisar, por palavra-chave, a quantidade vendida de determinado artigo a um determinado cliente, agregando automaticamente variantes de tamanho (ex.: luva modelo 422 em 7 tamanhos).

## Estrutura

```
SheetPulse/
  app.py           # UI Streamlit
  io_xlsx.py       # Parser do ficheiro de faturação (blocos por cliente) + leitura .xlsx
  matcher.py       # Normalização, busca por palavra-chave, agregação de quantidades
  requirements.txt # Dependências
  README.md        # Este ficheiro
  config.json      # (não utilizado nesta versão; reservado)
```

O ficheiro de origem deve conter uma folha com colunas: `Entidade`, `Artigo`, `Descrição`, `Quantidade` (e opcionalmente `V. Líquido`, `V. Bruto`, `Valor IVA`, `Data`). A estrutura espera blocos por cliente:

```
Nome: <cliente> (<n>)     <- cabeçalho do cliente
<cod_cliente> <artigo> <descrição> <quantidade> ...   <- n linhas de venda
(linha em branco)
Nome: <outro cliente> (<m>)
...
```

## Requisitos

- Python 3.11+
- `pip install -r requirements.txt`

## Como executar

```powershell
cd C:\Users\Comerciais\Desktop\Apps\SheetPulse
pip install -r requirements.txt
streamlit run app.py
```

A app abre no navegador local (geralmente `http://localhost:8501`).

## Fluxo de uso

1. Na barra lateral, escolha a origem:
   - **Enviar ficheiro .xlsx**: faça upload do seu ficheiro de faturação.
   - **Usar ficheiro na pasta da app**: selecione um .xlsx já presente na pasta (ex. `vendas.quantidade.cliente.xlsx`).
2. A app exibe estatísticas (linhas de venda, clientes distintos, quantidade total) e uma pré-visualização.
3. Informe uma palavra-chave de artigo/descrição (ex.: `luva 422` ou apenas `422`).
4. Escolha o modo:
   - **Por cliente específico**: filtre e selecione o cliente na lista suspensa, depois exiba o total agregado.
   - **Todos os clientes**: lista todos os clientes que venderam o artigo, ordenados por quantidade.
5. O resultado mostra a quantidade total somada e o detalhamento por linha (incluindo cada variante/tamanho).
6. Clique em **📥 Exportar resultados para .xlsx** para baixar um ficheiro Excel com:
   - Cabeçalho (palavra-chave, número de clientes)
   - Detalhe por cliente: artigo, descrição, quantidade
   - Subtotal por cliente e total geral

## Regras de negócio

- Busca é case-insensitive e por substring no **artigo** e na **descrição** (ex.: `422` encontra todas as variantes de tamanho da luva modelo 422).
- Quantidades são somadas entre todas as linhas correspondentes (todos os tamanhos).
- O nome do cliente é extraído das linhas cabeçalho `Nome: <cliente> (<n>)`; o código vem da coluna `Entidade` de cada linha de venda.

## Exemplo

| cliente | código | artigo | descrição | quantidade |
|---------|--------|--------|-----------|------------|
| C1      | R31986 | GA 422 P | Luva modelo 422 tamanho P | 10 |
| C1      | R31986 | GA 422 M | Luva modelo 422 tamanho M | 5 |
| C1      | R31986 | GA 422 G | Luva modelo 422 tamanho G | 8 |

Busca cliente `R31986` + palavra-chave `422` → **Quantidade total: 23**.
