# SheetPulse

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

App desktop (Streamlit) que cruza clientes e vendas a partir de **uma única exportação de faturação (.xlsx)** e permite pesquisar, por palavra-chave, a quantidade vendida de determinado artigo a um determinado cliente, agregando automaticamente variantes de tamanho (ex.: luva modelo 422 em vários tamanhos).

---

## 📋 Visão geral

A SheetPulse resolve o problema de cruzar informação de faturação dispersa por blocos de cliente num único ficheiro Excel. Em vez de procurar manualmente entre centenas de linhas, basta:

1. Carregar o ficheiro de faturação (.xlsx)
2. Escrever uma palavra-chave (ex.: `luva 422`)
3. Selecionar o cliente (ou ver todos os clientes)
4. Obter a quantidade total agregada, somando automaticamente todas as variantes de tamanho
5. Exportar os resultados para Excel

---

## 🚀 Como executar

### Pré-requisitos

- Python 3.11 ou superior
- `pip`

### Instalação

```bash
# Clonar o repositório
git clone https://github.com/Jvagarinho/SheetPulse.git
cd SheetPulse

# Instalar dependências
pip install -r requirements.txt

# Executar a aplicação
streamlit run app.py
```

A aplicação abre no navegador local, normalmente em `http://localhost:8501`.

---

## 📁 Estrutura do projeto

```
SheetPulse/
├── app.py              # Interface Streamlit
├── io_xlsx.py          # Parser do ficheiro de faturação + leitura .xlsx
├── matcher.py          # Normalização, busca por palavra-chave, agregação
├── requirements.txt    # Dependências Python
├── README.md           # Este ficheiro
└── .gitignore          # Ficheiros ignorados pelo Git
```

---

## 📄 Formato do ficheiro de origem

O ficheiro Excel deve conter uma folha com as seguintes colunas:

| Coluna | Descrição |
|--------|-----------|
| `Entidade` | Código do cliente |
| `Artigo` | Código de artigo |
| `Descrição` | Descrição do artigo |
| `Quantidade` | Quantidade vendida |
| `V. Líquido` | (opcional) Valor líquido |
| `V. Bruto` | (opcional) Valor bruto |
| `Valor IVA` | (opcional) Valor do IVA |
| `Data` | (opcional) Data da venda |

A estrutura espera **blocos por cliente**:

```
Nome: <cliente> (<n>)        ← cabeçalho do cliente
<cod_cliente> <artigo> <descrição> <quantidade> ...   ← n linhas de venda
(linha em branco)
Nome: <outro cliente> (<m>)
...
```

Exemplo:

| Entidade | Artigo | Descrição | Quantidade |
|----------|--------|-----------|------------|
| Nome: ROMA, LDA (11) | | | |
| R31986 | GA 78000010 | Conjunto Gap O/A - S | 1 |
| R31986 | HV 6013 0250 | Eletrodo Super 6013 Export | 216 |
| | | | (linha vazia) |
| Nome: 100% SAFE, Lda (1) | | | |
| R10930 | NF 0100S05-1000 | Manta anti-fogo em rolo | 25 |

---

## 🔍 Como usar

### Modo: Por cliente específico

1. Na barra lateral, carregue o ficheiro `.xlsx` de faturação.
2. Em "Palavra-chave do artigo / descrição", escreva o que procura (ex.: `luva 422`).
3. No campo "Cliente", filtre e selecione o cliente desejado na lista suspensa.
4. Clique em **Buscar**.
5. A aplicação exibe a quantidade total agregada e o detalhamento por linha (cada variante/tamanho).

### Modo: Todos os clientes

1. Escreva a palavra-chave do artigo.
2. Selecione o modo "Todos os clientes".
3. Clique em **Buscar**.
4. A aplicação lista todos os clientes com vendas desse artigo, ordenados por quantidade total.

### Exportação

Após qualquer busca, clique em **📥 Exportar resultados para .xlsx** para baixar um ficheiro Excel com:
- Cabeçalho (palavra-chave, número de clientes)
- Detalhe por cliente: artigo, descrição, quantidade
- Subtotal por cliente
- Total geral

---

## 📊 Regras de negócio

- A busca é **case-insensitive** e aceita múltiplas palavras (ex.: `luva 422` encontra artigos/descrições que contenham ambas as palavras).
- As quantidades são **somadas entre todas as variantes** (ex.: luva 422 nos tamanhos P, M, G, etc.).
- Quando vários clientes partilham o mesmo código, a seleção é feita pelo **nome exato** do cliente.

---

## 📦 Exemplo de resultado

**Cliente:** SN Seixal - Siderurgia Nacional, SA (A30192)
**Palavra-chave:** `luva 422**
**Quantidade total:** 90

| Artigo | Descrição | Quantidade |
|--------|-----------|------------|
| TEG 422-10 | LUVA IMPACTO CUT D TEGERA 422 T: 10 | 36 |
| TEG 422-11 | LUVA IMPACTO CUT D TEGERA 422 T: 11 | 6 |
| TEG 422-9 | LUVA IMPACTO CUT D TEGERA 422 T: 9 | 30 |
| TEG 422-7 | LUVA IMPACTO CUT D TEGERA 422 T:7 | 6 |
| TEG422-12 | LUVA IMPACTO CUT D TEGERA 422 T: 12 | 6 |
| TEG422-8 | LUVA IMPACTO CUT D TEGERA 422 T: 8 | 6 |

---

## 🤝 Contribuir

Contribuições são bem-vindas! Para contribuir:

1. Faça um fork do repositório
2. Crie uma branch (`git checkout -b feature/minha-feature`)
3. Faça commit das suas alterações (`git commit -m 'Adiciona minha feature'`)
4. Faça push para a branch (`git push origin feature/minha-feature`)
5. Abra um Pull Request

---

## 📄 Licença

Este projeto está licenciado sob a licença MIT. Veja o ficheiro `LICENSE` para mais detalhes.

---

## 📞 Suporte

Para questões ou sugestões, abra uma issue no repositório ou contacte o mantenedor.
