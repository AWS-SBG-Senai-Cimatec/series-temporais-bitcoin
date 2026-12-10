"""Modelos reutilizáveis do projeto."""


class ModeloNaive:
    """Baseline: a previsão de amanhã é o preço de hoje (close_lag_1).

    Não aprende nada. Existe como classe para poder ser salvo com Joblib,
    igual aos outros modelos (métodos fit e predict).
    """

    def fit(self, X, y=None):
        # Nada para aprender: devolve o próprio modelo
        return self

    def predict(self, X):
        # A previsão de amanhã é o fechamento de hoje
        return X["close_lag_1"].to_numpy()