# Conceitos da modelagem

Este documento explica, de forma simples, os conceitos usados na frente de Modelos do projeto.

## O problema

O projeto prevê o preço de fechamento (`close`) do Bitcoin no dia seguinte, em dólares, a partir do histórico diário de preços e volume (arquivo `btc_diario.csv`, de 2018 em diante). Cada linha dos dados tem o preço de hoje, e o alvo é o preço de amanhã.

## Divisão temporal

Em uma série temporal, a ordem dos dias importa: o preço de hoje depende do que aconteceu antes. Por isso os dados são divididos no tempo: o modelo treina com o passado (de 2018 até a data de corte) e é testado no futuro (depois da data de corte).

Os dados nunca são embaralhados. Se fossem, o modelo poderia treinar com dias de 2026 e ser testado em dias de 2020, ou seja, "veria o futuro" durante o treino. O erro medido ficaria artificialmente baixo e não mostraria como o modelo se sairia em dias realmente novos.

A data de fim do treino é fixada, para que todos os modelos sejam comparados no mesmo período de teste. Nos primeiros testes foi usada a data provisória 31/12/2024. A data de corte vale para o dia em que a previsão é feita: a linha dessa data, que prevê o fechamento do dia seguinte, fica no treino, e as linhas com datas posteriores ficam no teste. Com a data provisória, o treino ficou com 2527 linhas e o teste com 680.

## Vazamento de dados

Vazamento de dados acontece quando o modelo recebe, sem querer, informação que ele não teria na hora de fazer a previsão real. Ele "cola" a resposta, e o resultado parece bom demais.

Neste projeto, um exemplo seria usar o preço de amanhã como variável para prever o preço de amanhã. Outro seria calcular uma média que inclua dias futuros. Por isso, todas as variáveis são criadas apenas com informações do passado e a divisão treino/teste respeita a ordem do tempo.

## Baseline

Baseline é um modelo de referência que serve de régua. O baseline mais básico é o naive: a previsão de amanhã é simplesmente o preço de hoje.

Um modelo mais complexo só se justifica se errar menos que o baseline no mesmo período de teste. Se não errar, o modelo simples vence e a complexidade não valeu a pena.

Resultados dos baselines no período de teste (a partir de 01/01/2025, data de corte provisória):

| Baseline | MAE (US$) | RMSE (US$) | MAPE (%) |
|---|---|---|---|
| Naive (amanhã = hoje) | 80,43 | 99,68 | 0,50 |
| Média móvel de 7 dias | 138,27 | 169,01 | 0,85 |

O naive errou menos que a média de 7 dias em todas as métricas. A média usa preços de até uma semana atrás e, por isso, fica "atrasada" em relação ao preço de hoje, que é a informação mais recente. Qualquer modelo treinado precisa bater o MAE de 80,43 para se justificar.

## Métricas de erro

As métricas medem o tamanho do erro entre o preço real e o previsto. Quanto menor, melhor. Elas são calculadas sempre no período de teste, que o modelo não viu no treino.

- **MAE** (erro absoluto médio): em média, quantos dólares o modelo errou por dia.
- **RMSE** (raiz do erro quadrático médio): parecido com o MAE, mas erros grandes pesam mais. Se o RMSE for bem maior que o MAE, o modelo tem alguns dias de erro muito grande.
- **MAPE** (erro percentual absoluto médio): o erro médio em porcentagem do preço real. Ajuda a comparar erros quando o preço muda muito ao longo dos anos.

No código, as três são calculadas pela função `metricas(y_real, y_prev)`, em `src/metricas.py`.


## Variáveis e alvo

Um modelo recebe **variáveis** (também chamadas de *features*, as "pistas") e tenta acertar o **alvo** (a "resposta"). Por convenção, as variáveis ficam em `X` e o alvo em `y`.

Neste projeto, cada linha de `X` descreve o que se sabe em um dia, e o `y` dessa linha é o preço de fechamento do dia seguinte. As variáveis são *lags* (valores de dias anteriores):

| Variável | O que é |
|---|---|
| `close_lag_1` | fechamento de hoje |
| `close_lag_7` | fechamento de 7 dias atrás |
| `close_lag_30` | fechamento de 30 dias atrás |
| `volume_lag_1` | volume negociado hoje |
| `retorno_1d` | variação percentual do preço no dia |

Todas usam apenas informação até hoje, para evitar vazamento de dados. As funções que as criam ficam em `src/features.py`.

## Modelos

Um modelo é uma fórmula que aprende com exemplos. No treino (`fit`), ele recebe as variáveis e as respostas certas do passado e se ajusta para errar pouco. Na previsão (`predict`), recebe só as variáveis de dias novos e devolve a sua estimativa do alvo. Todos os modelos do scikit-learn seguem esse mesmo padrão.

Dois termos importantes: **pesos** são os valores que o modelo aprende sozinho durante o treino, e **hiperparâmetros** são configurações que nós escolhemos antes do treino.

### Regressão Linear

Faz uma soma ponderada das variáveis: previsão = peso1 × variável1 + peso2 × variável2 + ... No treino, escolhe os pesos que deixam o erro menor.

### Ridge

É uma Regressão Linear com uma penalidade para pesos grandes. A força da penalidade é o hiperparâmetro `alpha`: com `alpha = 0` é igual à Regressão Linear, e com um valor muito grande os pesos ficam quase zerados. Ajuda a evitar o overfitting. Primeiro foi usado `alpha = 1.0` como valor inicial; depois o `alpha` foi escolhido por validação (veja "Ajuste de hiperparâmetros").

### KNN

Para prever um dia, procura no treino os `k` dias mais parecidos (pela distância entre as variáveis) e faz a média do alvo desses dias. Usamos `k = 5`. O KNN não monta uma fórmula: ele guarda os dias do treino. Por isso só consegue devolver valores dentro da faixa que viu no treino, e é sensível à escala das variáveis (o preço vale dezenas de milhares, e o `retorno_1d` fica perto de 0,01).

### Regressão mediana

Parecida com a Regressão Linear, mas treinada para minimizar o erro absoluto (o mesmo que o MAE mede), em vez do erro quadrático. O valor que minimiza o erro absoluto é a mediana, por isso o nome. É menos sensível a dias extremos.

### Gradient Boosting

Constrói várias árvores de decisão, uma de cada vez, e cada árvore nova tenta corrigir os erros das anteriores. Os hiperparâmetros ajustados foram o número de árvores (`n_estimators`) e a profundidade de cada árvore (`max_depth`). Árvores rasas ajudam a evitar overfitting em dados com muito ruído. Foi treinado para minimizar o erro absoluto e, como o KNN, só devolve valores dentro da faixa vista no treino, por isso prevê o retorno (veja abaixo).

### Random Forest

*A completar.*

## Prever o preço ou a variação

O preço do Bitcoin subiu ao longo dos anos: no treino, o maior fechamento foi cerca de 15.138, e no teste chegou a cerca de 20.099. O KNN só devolve médias de valores que viu no treino, então, ao prever o preço, ficou preso perto do teto do treino nos dias mais caros e errou muito (MAE de 1789 dólares).

A solução foi prever a **variação** (preço de amanhã menos o de hoje) e depois somar o preço de hoje de volta. As variações têm tamanho mais estável ao longo do tempo, e o MAE caiu para 92 dólares. A lição é que, quando o alvo muda de nível com o tempo, modelos que não extrapolam precisam prever mudanças, e não níveis. Modelos de árvore têm a mesma limitação do KNN.

## Overfitting

Overfitting é quando o modelo "decora" o treino: acerta bem nos dias que já viu e erra em dias novos. Por isso o erro é sempre medido no teste. O Ridge e a escolha cuidadosa dos hiperparâmetros são formas de reduzir esse risco.

## Comparação dos modelos

Resultados no período de teste (680 dias; corte provisório em 31/12/2024):

| Modelo | MAE (US$) | RMSE (US$) | MAPE (%) |
|---|---|---|---|
| Naive (amanhã = hoje) | 80,43 | 99,68 | 0,498 |
| Naive + deriva | 80,22 | 99,29 | 0,497 |
| Regressão Linear | 82,08 | 101,92 | 0,507 |
| Ridge (`alpha = 1.0`) | 82,07 | 101,92 | 0,507 |
| KNN (prevendo o preço) | 1789,36 | 2498,00 | 9,871 |
| KNN (prevendo a variação) | 92,03 | 115,43 | 0,572 |
| Ridge sobre retornos | 80,35 | 99,50 | 0,498 |
| Regressão mediana | 80,30 | 99,34 | 0,497 |
| Gradient Boosting (retorno) | 80,21 | 99,23 | 0,497 |

A "deriva" é a variação mediana diária do treino (cerca de 4,54 dólares): a previsão é o preço de hoje mais essa constante, que vem só do treino.

## Retornos em vez de preços

O retorno é a variação percentual do preço: preço de amanhã dividido pelo de hoje, menos 1. Ele tem tamanho parecido em 2018 e em 2026, ao contrário do preço, que mudou de nível ao longo dos anos. Por isso o Ridge, a regressão mediana e o Gradient Boosting foram treinados para prever o retorno, usando como variáveis os retornos de 1, 7 e 30 dias.

Nesses modelos as variáveis também foram padronizadas (`StandardScaler`): cada uma fica com média 0 e desvio 1, para nenhuma dominar só por ter números maiores. A padronização é aprendida só com o treino.

## Ajuste de hiperparâmetros

Os hiperparâmetros foram escolhidos só com o treino, por validação cruzada temporal (`TimeSeriesSplit` com 5 divisões): em cada rodada, o modelo treina com um pedaço do passado e é validado no bloco seguinte, sem embaralhar. O teste só entra no final, uma vez, para medir o modelo já escolhido. Escolher o hiperparâmetro olhando o teste deixaria o resultado otimista.

Os valores escolhidos foram `alpha = 10000` no Ridge, `alpha = 0,001` na regressão mediana e 50 árvores com profundidade 1 no Gradient Boosting. Em todos os casos, foi o valor que deixa o modelo mais simples, o que indica que as variáveis não ajudam a prever o dia seguinte e o modelo prefere ficar quase constante.

## A diferença para o naive é significativa?

A diferença entre o naive e os melhores modelos (cerca de 20 centavos) é pequena perto do erro diário (cerca de 80 dólares). Para medir se ela é real, calculou-se, dia a dia, o erro do naive menos o erro do modelo, e o erro-padrão da média dessa diferença. A regra prática é exigir uma melhora de pelo menos 2 erros-padrão.

| Modelo | Melhora média por dia (US$) | Erro-padrão (US$) | Razão |
|---|---|---|---|
| Naive + deriva | 0,20 | 0,17 | 1,2 |
| Gradient Boosting | 0,22 | 0,26 | 0,9 |

Nenhum passa de 2. Há dois cuidados: dias seguidos tendem a ter erros parecidos, então o erro-padrão real é maior que o calculado, e escolher o melhor entre vários candidatos olhando o teste deixa o resultado otimista.

## Deriva móvel (experimento descartado)

Testou-se usar, em vez da mediana das variações do treino inteiro, a mediana das variações dos últimos 30, 90, 180 ou 365 dias. Só entram variações já conhecidas no dia da previsão, para não haver vazamento. O erro (MAE) no treino foi:

| Janela | MAE no treino (US$) |
|---|---|
| Naive (referência) | 80,32 |
| 30 dias | 82,07 |
| 90 dias | 81,05 |
| 180 dias | 80,79 |
| 365 dias | 80,48 |

Nenhuma janela superou o naive no treino, então o experimento foi encerrado e não foi medido no teste. Janelas curtas pioram porque a mediana de poucos dias é uma estimativa ruidosa de um valor pequeno. Essa regra de parada foi definida antes de rodar.

## Conclusão

Foram testados modelos lineares, KNN, árvores e baselines com deriva. Nenhum superou o naive de forma significativa. Com preços e volume passados como variáveis, o preço de hoje (mais uma deriva pequena) é praticamente o melhor preditor simples do preço de amanhã, o que é coerente com o preço do Bitcoin se comportar quase como um passeio aleatório de um dia para o outro.

O projeto tem finalidade de aprendizado: o valor está no método (divisão temporal, baseline, ausência de vazamento e ajuste só com o treino). Não é recomendação financeira.

## Versionamento de modelos com Joblib

*A completar: para que serve salvar o modelo treinado e como o `models/registro.json` guarda as versões.*


# Conceitos da modelagem

Este documento explica, de forma simples, os conceitos usados na frente de Modelos do projeto.

## O problema

O projeto prevê o preço de fechamento (`close`) do Bitcoin no dia seguinte, em dólares, a partir do histórico diário de preços e volume (arquivo `btc_diario.csv`, de 2018 em diante). Cada linha dos dados tem o preço de hoje, e o alvo é o preço de amanhã.

## Divisão temporal

Em uma série temporal, a ordem dos dias importa: o preço de hoje depende do que aconteceu antes. Por isso os dados são divididos no tempo: o modelo treina com o passado (de 2018 até a data de corte) e é testado no futuro (depois da data de corte).

Os dados nunca são embaralhados. Se fossem, o modelo poderia treinar com dias de 2026 e ser testado em dias de 2020, ou seja, "veria o futuro" durante o treino. O erro medido ficaria artificialmente baixo e não mostraria como o modelo se sairia em dias realmente novos.

A data de fim do treino é fixada, para que todos os modelos sejam comparados no mesmo período de teste. Nos primeiros testes foi usada a data provisória 31/12/2024. A data de corte vale para o dia em que a previsão é feita: a linha dessa data, que prevê o fechamento do dia seguinte, fica no treino, e as linhas com datas posteriores ficam no teste. Com a data provisória, o treino ficou com 2527 linhas e o teste com 680.

## Vazamento de dados

Vazamento de dados acontece quando o modelo recebe, sem querer, informação que ele não teria na hora de fazer a previsão real. Ele "cola" a resposta, e o resultado parece bom demais.

Neste projeto, um exemplo seria usar o preço de amanhã como variável para prever o preço de amanhã. Outro seria calcular uma média que inclua dias futuros. Por isso, todas as variáveis são criadas apenas com informações do passado e a divisão treino/teste respeita a ordem do tempo.

## Baseline

Baseline é um modelo de referência que serve de régua. O baseline mais básico é o naive: a previsão de amanhã é simplesmente o preço de hoje.

Um modelo mais complexo só se justifica se errar menos que o baseline no mesmo período de teste. Se não errar, o modelo simples vence e a complexidade não valeu a pena.

Resultados dos baselines no período de teste (a partir de 01/01/2025, data de corte provisória):

| Baseline | MAE (US$) | RMSE (US$) | MAPE (%) |
|---|---|---|---|
| Naive (amanhã = hoje) | 80,43 | 99,68 | 0,50 |
| Média móvel de 7 dias | 138,27 | 169,01 | 0,85 |

O naive errou menos que a média de 7 dias em todas as métricas. A média usa preços de até uma semana atrás e, por isso, fica "atrasada" em relação ao preço de hoje, que é a informação mais recente. Qualquer modelo treinado precisa bater o MAE de 80,43 para se justificar.

## Métricas de erro

As métricas medem o tamanho do erro entre o preço real e o previsto. Quanto menor, melhor. Elas são calculadas sempre no período de teste, que o modelo não viu no treino.

- **MAE** (erro absoluto médio): em média, quantos dólares o modelo errou por dia.
- **RMSE** (raiz do erro quadrático médio): parecido com o MAE, mas erros grandes pesam mais. Se o RMSE for bem maior que o MAE, o modelo tem alguns dias de erro muito grande.
- **MAPE** (erro percentual absoluto médio): o erro médio em porcentagem do preço real. Ajuda a comparar erros quando o preço muda muito ao longo dos anos.

No código, as três são calculadas pela função `metricas(y_real, y_prev)`, em `src/metricas.py`.


## Variáveis e alvo

Um modelo recebe **variáveis** (também chamadas de *features*, as "pistas") e tenta acertar o **alvo** (a "resposta"). Por convenção, as variáveis ficam em `X` e o alvo em `y`.

Neste projeto, cada linha de `X` descreve o que se sabe em um dia, e o `y` dessa linha é o preço de fechamento do dia seguinte. As variáveis são *lags* (valores de dias anteriores):

| Variável | O que é |
|---|---|
| `close_lag_1` | fechamento de hoje |
| `close_lag_7` | fechamento de 7 dias atrás |
| `close_lag_30` | fechamento de 30 dias atrás |
| `volume_lag_1` | volume negociado hoje |
| `retorno_1d` | variação percentual do preço no dia |

Todas usam apenas informação até hoje, para evitar vazamento de dados. As funções que as criam ficam em `src/features.py`.

## Modelos

Um modelo é uma fórmula que aprende com exemplos. No treino (`fit`), ele recebe as variáveis e as respostas certas do passado e se ajusta para errar pouco. Na previsão (`predict`), recebe só as variáveis de dias novos e devolve a sua estimativa do alvo. Todos os modelos do scikit-learn seguem esse mesmo padrão.

Dois termos importantes: **pesos** são os valores que o modelo aprende sozinho durante o treino, e **hiperparâmetros** são configurações que nós escolhemos antes do treino.

### Regressão Linear

Faz uma soma ponderada das variáveis: previsão = peso1 × variável1 + peso2 × variável2 + ... No treino, escolhe os pesos que deixam o erro menor.

### Ridge

É uma Regressão Linear com uma penalidade para pesos grandes. A força da penalidade é o hiperparâmetro `alpha`: com `alpha = 0` é igual à Regressão Linear, e com um valor muito grande os pesos ficam quase zerados. Ajuda a evitar o overfitting. Primeiro foi usado `alpha = 1.0` como valor inicial; depois o `alpha` foi escolhido por validação (veja "Ajuste de hiperparâmetros").

### KNN

Para prever um dia, procura no treino os `k` dias mais parecidos (pela distância entre as variáveis) e faz a média do alvo desses dias. Usamos `k = 5`. O KNN não monta uma fórmula: ele guarda os dias do treino. Por isso só consegue devolver valores dentro da faixa que viu no treino, e é sensível à escala das variáveis (o preço vale dezenas de milhares, e o `retorno_1d` fica perto de 0,01).

### Regressão mediana

Parecida com a Regressão Linear, mas treinada para minimizar o erro absoluto (o mesmo que o MAE mede), em vez do erro quadrático. O valor que minimiza o erro absoluto é a mediana, por isso o nome. É menos sensível a dias extremos.

### Gradient Boosting

Constrói várias árvores de decisão, uma de cada vez, e cada árvore nova tenta corrigir os erros das anteriores. Os hiperparâmetros ajustados foram o número de árvores (`n_estimators`) e a profundidade de cada árvore (`max_depth`). Árvores rasas ajudam a evitar overfitting em dados com muito ruído. Foi treinado para minimizar o erro absoluto e, como o KNN, só devolve valores dentro da faixa vista no treino, por isso prevê o retorno (veja abaixo).

### Random Forest

*A completar.*

## Prever o preço ou a variação

O preço do Bitcoin subiu ao longo dos anos: no treino, o maior fechamento foi cerca de 15.138, e no teste chegou a cerca de 20.099. O KNN só devolve médias de valores que viu no treino, então, ao prever o preço, ficou preso perto do teto do treino nos dias mais caros e errou muito (MAE de 1789 dólares).

A solução foi prever a **variação** (preço de amanhã menos o de hoje) e depois somar o preço de hoje de volta. As variações têm tamanho mais estável ao longo do tempo, e o MAE caiu para 92 dólares. A lição é que, quando o alvo muda de nível com o tempo, modelos que não extrapolam precisam prever mudanças, e não níveis. Modelos de árvore têm a mesma limitação do KNN.

## Overfitting

Overfitting é quando o modelo "decora" o treino: acerta bem nos dias que já viu e erra em dias novos. Por isso o erro é sempre medido no teste. O Ridge e a escolha cuidadosa dos hiperparâmetros são formas de reduzir esse risco.

## Comparação dos modelos

Resultados no período de teste (680 dias; corte provisório em 31/12/2024):

| Modelo | MAE (US$) | RMSE (US$) | MAPE (%) |
|---|---|---|---|
| Naive (amanhã = hoje) | 80,43 | 99,68 | 0,498 |
| Naive + deriva | 80,22 | 99,29 | 0,497 |
| Regressão Linear | 82,08 | 101,92 | 0,507 |
| Ridge (`alpha = 1.0`) | 82,07 | 101,92 | 0,507 |
| KNN (prevendo o preço) | 1789,36 | 2498,00 | 9,871 |
| KNN (prevendo a variação) | 92,03 | 115,43 | 0,572 |
| Ridge sobre retornos | 80,35 | 99,50 | 0,498 |
| Regressão mediana | 80,30 | 99,34 | 0,497 |
| Gradient Boosting (retorno) | 80,21 | 99,23 | 0,497 |

A "deriva" é a variação mediana diária do treino (cerca de 4,54 dólares): a previsão é o preço de hoje mais essa constante, que vem só do treino.

## Retornos em vez de preços

O retorno é a variação percentual do preço: preço de amanhã dividido pelo de hoje, menos 1. Ele tem tamanho parecido em 2018 e em 2026, ao contrário do preço, que mudou de nível ao longo dos anos. Por isso o Ridge, a regressão mediana e o Gradient Boosting foram treinados para prever o retorno, usando como variáveis os retornos de 1, 7 e 30 dias.

Nesses modelos as variáveis também foram padronizadas (`StandardScaler`): cada uma fica com média 0 e desvio 1, para nenhuma dominar só por ter números maiores. A padronização é aprendida só com o treino.

## Ajuste de hiperparâmetros

Os hiperparâmetros foram escolhidos só com o treino, por validação cruzada temporal (`TimeSeriesSplit` com 5 divisões): em cada rodada, o modelo treina com um pedaço do passado e é validado no bloco seguinte, sem embaralhar. O teste só entra no final, uma vez, para medir o modelo já escolhido. Escolher o hiperparâmetro olhando o teste deixaria o resultado otimista.

Os valores escolhidos foram `alpha = 10000` no Ridge, `alpha = 0,001` na regressão mediana e 50 árvores com profundidade 1 no Gradient Boosting. Em todos os casos, foi o valor que deixa o modelo mais simples, o que indica que as variáveis não ajudam a prever o dia seguinte e o modelo prefere ficar quase constante.

## A diferença para o naive é significativa?

A diferença entre o naive e os melhores modelos (cerca de 20 centavos) é pequena perto do erro diário (cerca de 80 dólares). Para medir se ela é real, calculou-se, dia a dia, o erro do naive menos o erro do modelo, e o erro-padrão da média dessa diferença. A regra prática é exigir uma melhora de pelo menos 2 erros-padrão.

| Modelo | Melhora média por dia (US$) | Erro-padrão (US$) | Razão |
|---|---|---|---|
| Naive + deriva | 0,20 | 0,17 | 1,2 |
| Gradient Boosting | 0,22 | 0,26 | 0,9 |

Nenhum passa de 2. Há dois cuidados: dias seguidos tendem a ter erros parecidos, então o erro-padrão real é maior que o calculado, e escolher o melhor entre vários candidatos olhando o teste deixa o resultado otimista.

## Deriva móvel (experimento descartado)

Testou-se usar, em vez da mediana das variações do treino inteiro, a mediana das variações dos últimos 30, 90, 180 ou 365 dias. Só entram variações já conhecidas no dia da previsão, para não haver vazamento. O erro (MAE) no treino foi:

| Janela | MAE no treino (US$) |
|---|---|
| Naive (referência) | 80,32 |
| 30 dias | 82,07 |
| 90 dias | 81,05 |
| 180 dias | 80,79 |
| 365 dias | 80,48 |

Nenhuma janela superou o naive no treino, então o experimento foi encerrado e não foi medido no teste. Janelas curtas pioram porque a mediana de poucos dias é uma estimativa ruidosa de um valor pequeno. Essa regra de parada foi definida antes de rodar.

## Conclusão

Foram testados modelos lineares, KNN, árvores e baselines com deriva. Nenhum superou o naive de forma significativa. Com preços e volume passados como variáveis, o preço de hoje (mais uma deriva pequena) é praticamente o melhor preditor simples do preço de amanhã, o que é coerente com o preço do Bitcoin se comportar quase como um passeio aleatório de um dia para o outro.

O projeto tem finalidade de aprendizado: o valor está no método (divisão temporal, baseline, ausência de vazamento e ajuste só com o treino). Não é recomendação financeira.

## Versionamento de modelos com Joblib

*A completar: para que serve salvar o modelo treinado e como o `models/registro.json` guarda as versões.*


# Conceitos da modelagem

Este documento explica, de forma simples, os conceitos usados na frente de Modelos do projeto.

## O problema

O projeto prevê o preço de fechamento (`close`) do Bitcoin no dia seguinte, em dólares, a partir do histórico diário de preços e volume (arquivo `btc_diario.csv`, de 2018 em diante). Cada linha dos dados tem o preço de hoje, e o alvo é o preço de amanhã.

## Divisão temporal

Em uma série temporal, a ordem dos dias importa: o preço de hoje depende do que aconteceu antes. Por isso os dados são divididos no tempo: o modelo treina com o passado (de 2018 até a data de corte) e é testado no futuro (depois da data de corte).

Os dados nunca são embaralhados. Se fossem, o modelo poderia treinar com dias de 2026 e ser testado em dias de 2020, ou seja, "veria o futuro" durante o treino. O erro medido ficaria artificialmente baixo e não mostraria como o modelo se sairia em dias realmente novos.

A data de fim do treino é fixada, para que todos os modelos sejam comparados no mesmo período de teste. Nos primeiros testes foi usada a data provisória 31/12/2024. A data de corte vale para o dia em que a previsão é feita: a linha dessa data, que prevê o fechamento do dia seguinte, fica no treino, e as linhas com datas posteriores ficam no teste. Com a data provisória, o treino ficou com 2527 linhas e o teste com 680.

## Vazamento de dados

Vazamento de dados acontece quando o modelo recebe, sem querer, informação que ele não teria na hora de fazer a previsão real. Ele "cola" a resposta, e o resultado parece bom demais.

Neste projeto, um exemplo seria usar o preço de amanhã como variável para prever o preço de amanhã. Outro seria calcular uma média que inclua dias futuros. Por isso, todas as variáveis são criadas apenas com informações do passado e a divisão treino/teste respeita a ordem do tempo.

## Baseline

Baseline é um modelo de referência que serve de régua. O baseline mais básico é o naive: a previsão de amanhã é simplesmente o preço de hoje.

Um modelo mais complexo só se justifica se errar menos que o baseline no mesmo período de teste. Se não errar, o modelo simples vence e a complexidade não valeu a pena.

Resultados dos baselines no período de teste (a partir de 01/01/2025, data de corte provisória):

| Baseline | MAE (US$) | RMSE (US$) | MAPE (%) |
|---|---|---|---|
| Naive (amanhã = hoje) | 80,43 | 99,68 | 0,50 |
| Média móvel de 7 dias | 138,27 | 169,01 | 0,85 |

O naive errou menos que a média de 7 dias em todas as métricas. A média usa preços de até uma semana atrás e, por isso, fica "atrasada" em relação ao preço de hoje, que é a informação mais recente. Qualquer modelo treinado precisa bater o MAE de 80,43 para se justificar.

## Métricas de erro

As métricas medem o tamanho do erro entre o preço real e o previsto. Quanto menor, melhor. Elas são calculadas sempre no período de teste, que o modelo não viu no treino.

- **MAE** (erro absoluto médio): em média, quantos dólares o modelo errou por dia.
- **RMSE** (raiz do erro quadrático médio): parecido com o MAE, mas erros grandes pesam mais. Se o RMSE for bem maior que o MAE, o modelo tem alguns dias de erro muito grande.
- **MAPE** (erro percentual absoluto médio): o erro médio em porcentagem do preço real. Ajuda a comparar erros quando o preço muda muito ao longo dos anos.

No código, as três são calculadas pela função `metricas(y_real, y_prev)`, em `src/metricas.py`.


## Variáveis e alvo

Um modelo recebe **variáveis** (também chamadas de *features*, as "pistas") e tenta acertar o **alvo** (a "resposta"). Por convenção, as variáveis ficam em `X` e o alvo em `y`.

Neste projeto, cada linha de `X` descreve o que se sabe em um dia, e o `y` dessa linha é o preço de fechamento do dia seguinte. As variáveis são *lags* (valores de dias anteriores):

| Variável | O que é |
|---|---|
| `close_lag_1` | fechamento de hoje |
| `close_lag_7` | fechamento de 7 dias atrás |
| `close_lag_30` | fechamento de 30 dias atrás |
| `volume_lag_1` | volume negociado hoje |
| `retorno_1d` | variação percentual do preço no dia |

Todas usam apenas informação até hoje, para evitar vazamento de dados. As funções que as criam ficam em `src/features.py`.

## Modelos

Um modelo é uma fórmula que aprende com exemplos. No treino (`fit`), ele recebe as variáveis e as respostas certas do passado e se ajusta para errar pouco. Na previsão (`predict`), recebe só as variáveis de dias novos e devolve a sua estimativa do alvo. Todos os modelos do scikit-learn seguem esse mesmo padrão.

Dois termos importantes: **pesos** são os valores que o modelo aprende sozinho durante o treino, e **hiperparâmetros** são configurações que nós escolhemos antes do treino.

### Regressão Linear

Faz uma soma ponderada das variáveis: previsão = peso1 × variável1 + peso2 × variável2 + ... No treino, escolhe os pesos que deixam o erro menor.

### Ridge

É uma Regressão Linear com uma penalidade para pesos grandes. A força da penalidade é o hiperparâmetro `alpha`: com `alpha = 0` é igual à Regressão Linear, e com um valor muito grande os pesos ficam quase zerados. Ajuda a evitar o overfitting. Primeiro foi usado `alpha = 1.0` como valor inicial; depois o `alpha` foi escolhido por validação (veja "Ajuste de hiperparâmetros").

### KNN

Para prever um dia, procura no treino os `k` dias mais parecidos (pela distância entre as variáveis) e faz a média do alvo desses dias. Usamos `k = 5`. O KNN não monta uma fórmula: ele guarda os dias do treino. Por isso só consegue devolver valores dentro da faixa que viu no treino, e é sensível à escala das variáveis (o preço vale dezenas de milhares, e o `retorno_1d` fica perto de 0,01).

### Regressão mediana

Parecida com a Regressão Linear, mas treinada para minimizar o erro absoluto (o mesmo que o MAE mede), em vez do erro quadrático. O valor que minimiza o erro absoluto é a mediana, por isso o nome. É menos sensível a dias extremos.

### Gradient Boosting

Constrói várias árvores de decisão, uma de cada vez, e cada árvore nova tenta corrigir os erros das anteriores. Os hiperparâmetros ajustados foram o número de árvores (`n_estimators`) e a profundidade de cada árvore (`max_depth`). Árvores rasas ajudam a evitar overfitting em dados com muito ruído. Foi treinado para minimizar o erro absoluto e, como o KNN, só devolve valores dentro da faixa vista no treino, por isso prevê o retorno (veja abaixo).

### Random Forest

*A completar.*

## Prever o preço ou a variação

O preço do Bitcoin subiu ao longo dos anos: no treino, o maior fechamento foi cerca de 15.138, e no teste chegou a cerca de 20.099. O KNN só devolve médias de valores que viu no treino, então, ao prever o preço, ficou preso perto do teto do treino nos dias mais caros e errou muito (MAE de 1789 dólares).

A solução foi prever a **variação** (preço de amanhã menos o de hoje) e depois somar o preço de hoje de volta. As variações têm tamanho mais estável ao longo do tempo, e o MAE caiu para 92 dólares. A lição é que, quando o alvo muda de nível com o tempo, modelos que não extrapolam precisam prever mudanças, e não níveis. Modelos de árvore têm a mesma limitação do KNN.

## Overfitting

Overfitting é quando o modelo "decora" o treino: acerta bem nos dias que já viu e erra em dias novos. Por isso o erro é sempre medido no teste. O Ridge e a escolha cuidadosa dos hiperparâmetros são formas de reduzir esse risco.

## Comparação dos modelos

Resultados no período de teste (680 dias; corte provisório em 31/12/2024):

| Modelo | MAE (US$) | RMSE (US$) | MAPE (%) |
|---|---|---|---|
| Naive (amanhã = hoje) | 80,43 | 99,68 | 0,498 |
| Naive + deriva | 80,22 | 99,29 | 0,497 |
| Regressão Linear | 82,08 | 101,92 | 0,507 |
| Ridge (`alpha = 1.0`) | 82,07 | 101,92 | 0,507 |
| KNN (prevendo o preço) | 1789,36 | 2498,00 | 9,871 |
| KNN (prevendo a variação) | 92,03 | 115,43 | 0,572 |
| Ridge sobre retornos | 80,35 | 99,50 | 0,498 |
| Regressão mediana | 80,30 | 99,34 | 0,497 |
| Gradient Boosting (retorno) | 80,21 | 99,23 | 0,497 |

A "deriva" é a variação mediana diária do treino (cerca de 4,54 dólares): a previsão é o preço de hoje mais essa constante, que vem só do treino.

## Retornos em vez de preços

O retorno é a variação percentual do preço: preço de amanhã dividido pelo de hoje, menos 1. Ele tem tamanho parecido em 2018 e em 2026, ao contrário do preço, que mudou de nível ao longo dos anos. Por isso o Ridge, a regressão mediana e o Gradient Boosting foram treinados para prever o retorno, usando como variáveis os retornos de 1, 7 e 30 dias.

Nesses modelos as variáveis também foram padronizadas (`StandardScaler`): cada uma fica com média 0 e desvio 1, para nenhuma dominar só por ter números maiores. A padronização é aprendida só com o treino.

## Ajuste de hiperparâmetros

Os hiperparâmetros foram escolhidos só com o treino, por validação cruzada temporal (`TimeSeriesSplit` com 5 divisões): em cada rodada, o modelo treina com um pedaço do passado e é validado no bloco seguinte, sem embaralhar. O teste só entra no final, uma vez, para medir o modelo já escolhido. Escolher o hiperparâmetro olhando o teste deixaria o resultado otimista.

Os valores escolhidos foram `alpha = 10000` no Ridge, `alpha = 0,001` na regressão mediana e 50 árvores com profundidade 1 no Gradient Boosting. Em todos os casos, foi o valor que deixa o modelo mais simples, o que indica que as variáveis não ajudam a prever o dia seguinte e o modelo prefere ficar quase constante.

## A diferença para o naive é significativa?

A diferença entre o naive e os melhores modelos (cerca de 20 centavos) é pequena perto do erro diário (cerca de 80 dólares). Para medir se ela é real, calculou-se, dia a dia, o erro do naive menos o erro do modelo, e o erro-padrão da média dessa diferença. A regra prática é exigir uma melhora de pelo menos 2 erros-padrão.

| Modelo | Melhora média por dia (US$) | Erro-padrão (US$) | Razão |
|---|---|---|---|
| Naive + deriva | 0,20 | 0,17 | 1,2 |
| Gradient Boosting | 0,22 | 0,26 | 0,9 |

Nenhum passa de 2. Há dois cuidados: dias seguidos tendem a ter erros parecidos, então o erro-padrão real é maior que o calculado, e escolher o melhor entre vários candidatos olhando o teste deixa o resultado otimista.

## Deriva móvel (experimento descartado)

Testou-se usar, em vez da mediana das variações do treino inteiro, a mediana das variações dos últimos 30, 90, 180 ou 365 dias. Só entram variações já conhecidas no dia da previsão, para não haver vazamento. O erro (MAE) no treino foi:

| Janela | MAE no treino (US$) |
|---|---|
| Naive (referência) | 80,32 |
| 30 dias | 82,07 |
| 90 dias | 81,05 |
| 180 dias | 80,79 |
| 365 dias | 80,48 |

Nenhuma janela superou o naive no treino, então o experimento foi encerrado e não foi medido no teste. Janelas curtas pioram porque a mediana de poucos dias é uma estimativa ruidosa de um valor pequeno. Essa regra de parada foi definida antes de rodar.

## Conclusão

Foram testados modelos lineares, KNN, árvores e baselines com deriva. Nenhum superou o naive de forma significativa. Com preços e volume passados como variáveis, o preço de hoje (mais uma deriva pequena) é praticamente o melhor preditor simples do preço de amanhã, o que é coerente com o preço do Bitcoin se comportar quase como um passeio aleatório de um dia para o outro.
O modelo com o menor MAE foi o Gradient Boosting (80,21 contra 80,43 do naive), por isso é o destaque da comparação. A margem, porém, é apertada: a melhora média de 0,22 dólar por dia é menor que o erro-padrão (0,26), então não dá para afirmar que ele é melhor que o naive. Ele foi escolhido por ter o menor número, e não por uma vantagem comprovada.
O projeto tem finalidade de aprendizado: o valor está no método (divisão temporal, baseline, ausência de vazamento e ajuste só com o treino). Não é recomendação financeira.

## Tabela de previsões do app

O arquivo `data/previsoes_modelos.csv` segue o formato combinado: uma linha por dia previsto, com a coluna `data` (o dia do preço previsto, que é o dia seguinte ao da previsão), `real` e uma coluna por modelo. Para o app ficou só com os principais (naive, Gradient Boosting, Ridge sobre retornos e KNN prevendo a variação), para não deixar o gráfico carregado. Todos os modelos continuam no notebook e neste documento. O arquivo fica em `data/`, que não vai para o GitHub.

## Versionamento de modelos com Joblib

O Joblib salva um modelo já treinado em um arquivo (`.joblib`), para ser carregado depois sem treinar de novo e dar as mesmas previsões. Foram salvos três modelos em `models/`: o naive, o Ridge sobre retornos e o Gradient Boosting (o de menor MAE), seguindo a escolha do grupo de guardar só os principais e manter a pasta limpa.

O nome de cada arquivo leva a versão: `<nome>_v<N>.joblib`, por exemplo `gradient_boosting_v1.joblib`. A versão no nome permite guardar uma versão nova do modelo sem perder a anterior.

O arquivo `models/registro.json` guarda a "ficha" de cada modelo salvo: nome, versão, arquivo, métricas no teste, período de treino, data de treino, o alvo e as variáveis que ele usa. Os campos `alvo` e `variaveis` foram acrescentados ao combinado porque o Ridge e o Gradient Boosting devolvem o **retorno** do dia seguinte, e não o preço. Para voltar ao preço: preço de hoje × (1 + retorno previsto).

O naive não aprende nada, mas foi salvo como uma classe (`ModeloNaive`, em `src/modelos.py`) com os mesmos métodos `fit` e `predict`, para ser tratado como os outros. Para carregar os modelos, o projeto precisa estar no caminho do Python (por exemplo, com `sys.path.append("..")` nos notebooks).

Depois de salvar, os arquivos foram carregados de volta e as previsões conferidas: a diferença para as originais é zero.

