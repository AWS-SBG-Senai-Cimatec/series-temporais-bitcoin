# Séries temporais do Bitcoin

Projeto de análise e previsão do fechamento diário do Bitcoin com dados da Bitstamp, comparando modelos de *machine learning* (`Gradient Boosting`, `Ridge (retorno)` e `KNN`) contra *baseline* (`Naive`) com validação temporal e visualização interativa em Streamlit.

> Projeto com finalidade educacional e experimental desenvolvido pelo **AWS Student Builders Group (SBG) — SENAI CIMATEC**. Não constitui recomendação financeira.

---

## Como rodar o aplicativo localmente

O repositório já inclui a base de previsões gerada (`data/previsoes_modelos.csv`), permitindo abrir o dashboard imediatamente sem precisar reprocessar os dados brutos.

1. **Clone o repositório e acesse a pasta do projeto:**
   `git clone https://github.com/AWS-SBG-Senai-Cimatec/series-temporais-bitcoin.git`
   `cd series-temporais-bitcoin`

2. **Crie e ative um ambiente virtual Python (3.10+):**
   - Windows (PowerShell): `python -m venv .venv` e depois `.venv\Scripts\Activate.ps1`
   - Linux/macOS: `python3 -m venv .venv` e depois `source .venv/bin/activate`

3. **Instale as dependências:**
   `pip install -r requirements.txt`

4. **Inicie o dashboard em Streamlit:**
   `streamlit run app.py`

---

## Reproduzir o pipeline completo (opcional)

Caso queira baixar os dados brutos e executar todo o fluxo de processamento e treinamento desde o início:

1. Baixe o CSV de candles de 1 minuto do [Bitcoin Historical Data no Kaggle](https://www.kaggle.com/datasets/mczielinski/bitcoin-historical-data).
2. Gere a base diária (`data/btc_diario.csv`):
   `python preparar_arquivos.py --entrada "caminho/bitcoin_minute.csv"`
3. Execute os notebooks na pasta `notebooks/` em sequência:
   - `01_exploracao.ipynb` — Análise exploratória da série histórica.
   - `02_features.ipynb` — Engenharia de atributos e divisão temporal (treino/teste).
   - `03_baselines.ipynb` — Avaliação do modelo de referência (*Naive*).
   - `04a_lineares_e_knn.ipynb` — Treinamento, validação e exportação de `data/previsoes_modelos.csv`.

---

## Estrutura do repositório

- `app.py` — Aplicação web interativa em Streamlit (comparação de curvas, ranking de erro percentual, maiores desvios e exportação CSV).
- `preparar_arquivos.py` — Script de agregação dos candles de 1 minuto para fechamento diário.
- `src/` — Módulos auxiliares de engenharia de features e métricas.
- `notebooks/` — Cadernos Jupyter com exploração, features, baselines e modelos.
- `data/` — Base de previsões consolidadas (`previsoes_modelos.csv`).
- `models/` — Artefatos treinados salvos (`.joblib`) e registro de experimentos.
- `design/` — Telas e componentes exportados do protótipo visual.

---

## Design, Protótipo e Apresentação

- **Telas exportadas no repositório:** pasta [`design/`](./design) (`01 · Curvas no Tempo`, `02 · Ranking e Maiores Erros`, `03 · Tabela e Download` e `Componentes v2`).
- **Protótipo interativo (Figma):** [Acessar protótipo no Figma](https://www.figma.com/design/nUfUvmgM3eROCdZuftpicu/Bitcoin?node-id=46-2&t=oqUVDl26ghW1KGgH-1)
- **Kit base de conteúdo (Canva):** [Acessar apresentação no Canva](https://canva.link/7ahrtoix600fpdl)

---

## Equipe — AWS SBG SENAI CIMATEC

- **Mateus Pauperio** — Liderança Técnica, Pipeline e Dashboard Streamlit
- **Lucas Mercês** — Preparação de Dados e Análise Exploratória
- **Lucca** — Modelagem de Séries Temporais (`Naive`, `Gradient Boosting`, `Ridge` e `KNN`)
- **Marcos** — Prototipação UI/UX (Figma) e Material de Apresentação
