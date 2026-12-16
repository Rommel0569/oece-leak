import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer

from .features import CAT, asegurar_sin_fuga


class ReglaTasa:
    """Línea base: tasa de desierto por grupo (p. ej. tipo de proceso × objeto) del train."""
    def __init__(self, claves=("tipoprocesoseleccion", "objetocontractual")):
        self.claves = list(claves)

    def fit(self, X, y):
        d = X[self.claves].copy(); d["y"] = np.asarray(y)
        self.global_ = d["y"].mean()
        self.tabla_ = d.groupby(self.claves)["y"].mean()
        return self

    def predict_proba1(self, X):
        idx = pd.MultiIndex.from_frame(X[self.claves])
        return self.tabla_.reindex(idx).fillna(self.global_).to_numpy()


def limitar_categorias(train, others, col, k=200):
    top = set(train[col].value_counts().head(k).index)
    f = lambda s: s.where(s.isin(top), "OTRO")
    return f(train[col]), [f(o[col]) for o in others]


class GBM:
    """HistGradientBoosting con categóricas ordinales (cardinalidad <= 255).
    CONTROL OFICIAL: max_iter=250, learning_rate=0.06, CUBSO top-200 (+OTRO) y PARADA TEMPRANA con
    early_stopping=True, validation_fraction=0.1 (10 % ALEATORIO del entrenamiento; nunca datos de
    validación 2021 ni de prueba). Con estas opciones el control 2019-20 -> 2022-23 da AUC prueba
    0.6929-0.6942 (3 semillas) frente a la referencia 0.698 (dentro de +-0.005)."""
    def __init__(self, num, cat=CAT, seed=0, topk=254, permitir_fuga=False, **kw):
        if not permitir_fuga:  # solo la ablación de fugas (H1) puede saltarse esta guardia
            asegurar_sin_fuga(list(num) + list(cat))
        self.num, self.cat, self.seed, self.topk = list(num), list(cat), seed, topk
        self.kw = dict(max_iter=250, learning_rate=0.06, random_state=seed,
                       early_stopping=True, validation_fraction=0.1)
        self.kw.update(kw)

    def _X(self, X):
        Z = X[self.num].astype(float).copy()
        for c in self.cat:
            Z[c] = X[c].astype(str).map(self.maps_[c]).fillna(-1).astype(int)
        return Z

    def fit(self, X, y):
        self.maps_ = {c: {v: i for i, v in enumerate(X[c].astype(str).value_counts().head(self.topk).index)}
                      for c in self.cat}
        mask = [False] * len(self.num) + [True] * len(self.cat)
        self.m_ = HistGradientBoostingClassifier(categorical_features=mask, **self.kw)
        self.m_.fit(self._X(X)[self.num + self.cat], y)
        return self

    def predict_proba1(self, X):
        return self.m_.predict_proba(self._X(X)[self.num + self.cat])[:, 1]


class Logistica:
    def __init__(self, num, cat=CAT, seed=0):
        asegurar_sin_fuga(list(num) + list(cat))
        self.num, self.cat = list(num), list(cat)
        pre = ColumnTransformer([
            ("n", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), self.num),
            ("c", OneHotEncoder(handle_unknown="ignore", min_frequency=20), self.cat)])
        self.m_ = make_pipeline(pre, LogisticRegression(max_iter=1000, random_state=seed))

    def fit(self, X, y):
        self.m_.fit(X[self.num + self.cat], y); return self

    def predict_proba1(self, X):
        return self.m_.predict_proba(X[self.num + self.cat])[:, 1]
