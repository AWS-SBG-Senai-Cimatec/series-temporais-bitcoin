# Previsão de Séries Temporais do Bitcoin com Machine Learning

Projeto voltado ao estudo prático de **séries temporais** aplicadas ao histórico diário do **Bitcoin** (`close`, em US$), comparando modelos de *machine learning* contra um *baseline* *Naive* com divisão temporal estrita para evitar vazamento de dados.

> **Aviso:** Projeto com finalidade estritamente educacional e experimental. Não constitui recomendação financeira ou de investimento.

---

## Estrutura do projeto

- `src/`: funções de preparação de variáveis (`features.py`), métricas de erro (`metricas.py`) e classes/funções de modelagem (`modelos.py`).
- `notebooks/`: experimentos, validação cruzada temporal (`TimeSeriesSplit`), comparação de modelos e geração das previsões.
- `models/`: modelos salvos com `joblib` (`naive`, `ridge_retorno` e `gradient_boosting`) e metadados em `models/registro.json`.
- `docs/conceitos.md`: documentação aprofundada sobre divisão temporal, vazamento de dados, métricas, experimentos e resultados.
- `app.py`: aplicação interativa em **Streamlit** para explorar curvas, rankings de erro e tabelas do recorte selecionado.
- `data/`: arquivos gerados localmente (ignorados no Git), como `data/btc_diario.csv` e `data/previsoes_modelos.csv`.

---

## Como executar localmente

1. **Ative o ambiente virtual e instale as dependências** (caso ainda não estejam instaladas):
   ```bash
   python -m venv .venv
   # Windows (PowerShell):
   .venv\Scripts\Activate.ps1
   # Linux / macOS:
   source .venv/bin/activate

   pip install -r requirements.txt
