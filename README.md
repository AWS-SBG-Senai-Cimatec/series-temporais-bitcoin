# Séries temporais do Bitcoin

Projeto de análise e previsão do fechamento diário do Bitcoin com dados da Bitstamp, comparando modelos de *machine learning* contra *baseline* com validação temporal e visualização interativa em Streamlit.

> Projeto com finalidade educacional e experimental. Não constitui recomendação financeira.

## Rodar localmente

1. Crie um ambiente Python 3.10+ e instale `requirements.txt`.
2. Baixe o CSV de candles de um minuto do [Bitcoin Historical Data no Kaggle](https://www.kaggle.com/datasets/mczielinski/bitcoin-historical-data).
3. Gere a base diária na raiz do projeto:

   ```bash
   python preparar_arquivos.py --entrada "caminho/bitcoin_minute.csv"
