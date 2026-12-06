# Data Pilot

O **Data Pilot** é uma aplicação de análise de vendas feita com Python, Pandas, Plotly, Streamlit e OpenRouter. O projeto pega uma base bruta em CSV, gera um painel interativo com métricas e gráficos e oferece um chat com IA para consultar os resultados em português.

![Visão geral do DataPilot](assets/print-painel-geral.png)

## O que o projeto faz

O funcionamento está dividido em quatro partes:

1. **Tratamento dos dados (`src/preprocess.py`)**: lê o CSV bruto, corrige espaços extras nos cabeçalhos, padroniza a coluna `status`, descarta datas inválidas e duplicatas, e cria as colunas `mes` e `receita`.
2. **Cálculo de indicadores (`src/metrics.py`)**: reúne as funções de regra de negócio sobre os pedidos concluídos (`receita_total`, `total_pedidos`, `ticket_medio`, `receita_por_mes`, `products_sold`, `unique_clients` e `cancellation_fee`).
3. **Painel interativo (`src/app.py`, página `Painel`)**: mostra os KPIs de receita total (com mini gráfico de área), quantidade de pedidos e ticket médio, além de um gráfico mensal feito em Plotly e um filtro de categorias na barra lateral.
4. **Chat com os dados (`src/app.py` e `src/llm.py`)**: usa a API do OpenRouter para responder perguntas em português com base apenas nos indicadores calculados, evitando que o modelo invente números.

## Origem dos dados

Os dados vêm do arquivo local [`data/sales.csv`](data/sales.csv), uma base fictícia com **30 pedidos** (`PED-0001` a `PED-0030`) feitos em 2025:

- **Colunas originais:** `pedido_id`, `data`, `produto`, `categoria`, `cliente_id`, `cidade`, `canal`, `quantidade`, `preco_unitario` e `status`.
- **Categorias:** Acessórios, Casa Inteligente, Eletrônicos, Móveis e Utilidades.
- **Canais de venda:** site, aplicativo, marketplace e loja física.
- **Problemas propositais na base bruta:** espaços sobrando nos nomes das colunas, variações de escrita no status (`CONCLUIDO`, `Concluido`, ` concluido`, `Cancelado`, `cancelado`) e uma data inválida (`data-invalida` no pedido `PED-0017`).

O script `src/preprocess.py` limpa esses dados, adiciona as colunas `mes` e `receita` e salva o resultado em [`data_processed/sales_clean.csv`](data_processed/sales_clean.csv) (usando `;` como separador e `,` para decimais). É esse arquivo tratado que a aplicação lê.

## Ferramentas do agente (Tool Calling)

No arquivo [`src/llm.py`](src/llm.py), o agente usa *Tool Calling* (*Function Calling*) via OpenRouter. O prompt de sistema instrui o modelo a responder em português do Brasil sem inventar valores, usando apenas as ferramentas abaixo como fonte (com limite de 3 chamadas por pergunta):

| Ferramenta | Funções usadas | O que retorna para o modelo |
| :--- | :--- | :--- |
| `sales_summary` | `completed_orders`, `receita_total`, `total_pedidos`, `products_sold`, `unique_clients`, `ticket_medio` | Resumo dos pedidos concluídos: quantidade de pedidos, receita total, pedidos únicos, unidades vendidas, clientes únicos e ticket médio. |
| `monthly_revenue` | `receita_por_mes` | Receita dos pedidos concluídos agrupada por mês (`mes` e `receita`), em ordem cronológica. |
| `cancellation_rate` | `cancellation_fee` | Percentual de pedidos cancelados sobre o total. |

### Fluxo do agente (`run_agent`)

1. O usuário envia uma pergunta.
2. O modelo decide (`tool_choice="auto"`) se precisa chamar alguma das ferramentas da tabela.
3. O código executa `execute_tool(...)` localmente no DataFrame de vendas e devolve o resultado em JSON.
4. O modelo monta a resposta final usando só os números retornados.

> Na interface atual do Streamlit (`src/app.py`), a página **Converse com os dados** faz uma chamada direta ao OpenRouter passando o resumo consolidado (receita total, pedidos concluídos, ticket médio, receita por mês e por categoria) no contexto do sistema. A estrutura completa de agente com *Tool Calling* fica mantida em [`src/llm.py`](src/llm.py).

## Melhoria escolhida

A melhoria escolhida para o projeto foi reorganizar o repositório e reescrever o `README.md` para facilitar o entendimento e a execução local. Isso incluiu:

- Explicar o fluxo completo dos dados, da leitura do CSV bruto até o painel e o chat.
- Documentar as ferramentas disponíveis no `llm.py` (`sales_summary`, `monthly_revenue` e `cancellation_rate`) e como o *Tool Calling* funciona.
- Montar o passo a passo de instalação com `uv`, configuração do `.env` (ou `.streamlit/secrets.toml`) e execução do ETL e do app.
- Adicionar o diagrama de arquitetura em Mermaid, a árvore de diretórios comentada e os prints do painel, dos filtros e do chat.

## Demonstração

### 1. Painel com filtros por categoria

![Painel filtrado por categoria](assets/print-painel-filtrado.png)

### 2. Converse com os dados (Chat com IA)

![Chat com os dados](assets/print-chat-ia.png)

## Arquitetura e fluxo de dados

```mermaid
flowchart LR
    A[data/sales.csv<br/>Dados brutos] --> B[src/preprocess.py<br/>Pipeline ETL]
    B --> C[data_processed/sales_clean.csv<br/>Dados tratados]
    C --> D[src/metrics.py<br/>Regras e KPIs]
    D --> E[src/app.py<br/>Interface Streamlit]
    E --> F[Painel<br/>Filtros + Métricas + Plotly]
    E --> G[Converse com os dados<br/>OpenRouter API]
    D --> H[src/llm.py<br/>Agente com Tool Calling]
```

## Estrutura do repositório

```text
data-pilot/
├── .streamlit/
│   ├── config.toml            # Tema escuro da interface
│   └── secrets.toml           # Credenciais locais do Streamlit (ignorado pelo Git)
├── data/
│   └── sales.csv              # Base de vendas bruta
├── data_processed/
│   └── sales_clean.csv        # Base tratada gerada pelo ETL
├── src/
│   ├── preprocess.py          # Script de ETL (leitura, limpeza e exportação)
│   ├── metrics.py             # Cálculo dos indicadores de vendas
│   ├── app.py                 # Aplicação Streamlit (Painel e Chat)
│   └── llm.py                 # Agente com Tool Calling via OpenRouter
├── .env.example               # Exemplo de variáveis de ambiente
├── .gitignore                 # Arquivos ignorados no versionamento
├── main.py                    # Ponto de entrada da aplicação
├── pyproject.toml             # Metadados e dependências do projeto
├── README.md                  # Documentação do projeto
└── uv.lock                    # Lockfile de dependências (uv)
```

## Como instalar e rodar

### Pré-requisitos

- Python `>= 3.13.14`
- [uv](https://docs.astral.sh/uv/) para gerenciar o ambiente virtual e os pacotes
- Uma chave de API do [OpenRouter](https://openrouter.ai/) (gratuita ou paga)

### 1. Clone o repositório e instale as dependências

```bash
git clone <url-do-repositorio>
cd data-pilot
uv sync
```

O `uv sync` cria o ambiente virtual (`.venv`) e instala os pacotes listados no `pyproject.toml` (`streamlit`, `pandas`, `plotly`, `openrouter` e `python-dotenv`).

### 2. Configure o arquivo `.env`

Crie um `.env` na raiz do projeto a partir do `.env.example`:

- **Windows (PowerShell):**
  ```powershell
  Copy-Item .env.example .env
  ```
- **Linux / macOS:**
  ```bash
  cp .env.example .env
  ```

Abra o `.env` e coloque sua chave e o modelo do OpenRouter:

```env
OPENROUTER_API_KEY=sk-or-v1-sua-chave-aqui
OPENROUTER_MODEL=google/gemini-2.5-flash-lite-preview-09-2025
```

> Também dá para colocar essas mesmas variáveis em `.streamlit/secrets.toml` (o arquivo já está no `.gitignore`). Se `OPENROUTER_MODEL` não for definido, o app usa `openrouter/free` por padrão.

### 3. Rode o ETL (opcional se `data_processed/sales_clean.csv` já existir)

Sempre que alterar `data/sales.csv`, gere o arquivo limpo novamente com:

```bash
uv run python src/preprocess.py
```

### 4. Inicie a aplicação

```bash
uv run streamlit run main.py
```

Depois de iniciar, abra no navegador o endereço que aparecer no terminal (geralmente `http://localhost:8501`).

## Tecnologias usadas

- **Python** (`>= 3.13.14`)
- **[uv](https://docs.astral.sh/uv/):** gerenciamento de dependências e execução
- **[Pandas](https://pandas.pydata.org/):** ETL e manipulação de dados
- **[Plotly](https://plotly.com/python/):** gráfico interativo de receita mensal
- **[Streamlit](https://streamlit.io/):** interface web (painel e chat)
- **[OpenRouter](https://openrouter.ai/):** conexão com LLMs e Tool Calling
- **python-dotenv:** leitura das variáveis do `.env`