"""Variables candidatas del bloque H4. Todas usan solo información ANTERIOR a fecha_convocatoria del proceso:
historia del año calendario anterior o conteos de convocatorias con fecha estrictamente anterior.
Plan fijado antes de ver resultados: results/h4/PLAN_h4.md."""
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from . import labels
from .rutas import INTERIM

VARS = {"A": ["cub_tasa", "cub_n", "dobj_tasa", "dobj_n"], "B": ["monto_rel"], "C": ["txt_score"], "D": ["comp28"]}
_COLS = ["codigoconvocatoria", "itemcubso", "departamento_item", "descripcion_item", "montoreferencial", "fecha_convocatoria"]


def _str(s: pd.Series) -> pd.Series:
    return s.fillna("NA").astype(str)


def _dias(s: pd.Series) -> np.ndarray:
    return (s.astype("datetime64[ns]").astype("int64") // 86_400_000_000_000).to_numpy()


def tabla_convocatorias(anios, carpeta=INTERIM) -> pd.DataFrame:
    """TODAS las convocatorias (contratados, desiertos y parciales) a nivel de proceso, primer ítem.
    Si un proceso está en ambas tablas se toma la fila de CONVOCATORIAS."""
    partes = []
    for a in anios:
        for pref, fmt, pri in (("CONVOCATORIAS", labels.FORMATO_CONV, 0), ("DESIERTOS", labels.FORMATO_DES, 1)):
            x = pd.read_parquet(f"{carpeta}/{pref}{a}.parquet", columns=_COLS)
            g = x.groupby("codigoconvocatoria").first()
            g["fecha_convocatoria"] = labels.parse_fecha(g["fecha_convocatoria"], fmt)
            partes.append(g.assign(_pri=pri))
    t = pd.concat(partes).reset_index().sort_values("_pri", kind="stable")
    t = t.drop_duplicates("codigoconvocatoria").drop(columns="_pri").set_index("codigoconvocatoria")
    t["itemcubso"], t["departamento_item"] = _str(t["itemcubso"]), _str(t["departamento_item"])
    return t[t["fecha_convocatoria"].notna()]


# ---------------------------------------------------------------- A: historia por CUBSO y por departamento×objeto
def historia_por(d: pd.DataFrame, claves, pref: str) -> pd.DataFrame:
    """Tasa de desierto y nº de procesos etiquetados del grupo en el AÑO CALENDARIO ANTERIOR (como historia_entidad)."""
    h = d.groupby(list(claves) + ["cohorte"]).y.agg(["mean", "size"]).reset_index()
    h["cohorte"] += 1
    h.columns = list(claves) + ["cohorte", f"{pref}_tasa", f"{pref}_n"]
    out = d.merge(h, on=list(claves) + ["cohorte"], how="left")
    out.index = d.index
    return out


# ---------------------------------------------------------------- B: monto relativo
def monto_relativo(d: pd.DataFrame, conv: pd.DataFrame) -> pd.Series:
    """log1p(monto) − mediana de log1p(monto) de su CUBSO entre TODAS las convocatorias del año calendario anterior."""
    c = pd.DataFrame({"itemcubso": conv["itemcubso"].to_numpy(),
                      "anio": conv["fecha_convocatoria"].dt.year.to_numpy() + 1,
                      "med": np.log1p(conv["montoreferencial"].clip(lower=0)).to_numpy()})
    med = c.groupby(["itemcubso", "anio"]).med.median()
    idx = pd.MultiIndex.from_arrays([_str(d["itemcubso"]).to_numpy(), d["cohorte"].to_numpy()])
    lm = np.log1p(d["montoreferencial"].clip(lower=0)).to_numpy()
    return pd.Series(lm - med.reindex(idx).to_numpy(), index=d.index, name="monto_rel")


# ---------------------------------------------------------------- D: competencia del mes
def competencia(d: pd.DataFrame, conv: pd.DataFrame, ventana: int = 28) -> pd.Series:
    """Nº de convocatorias con el mismo CUBSO y departamento y fecha en [f − ventana, f) (estrictamente anterior)."""
    kd = _str(d["itemcubso"]) + "|" + _str(d["departamento_item"])
    kc = conv["itemcubso"] + "|" + conv["departamento_item"]
    cod, uniq = pd.factorize(pd.concat([kc, kd], ignore_index=True))
    cc, cd = cod[: len(kc)].astype(np.int64), cod[len(kc):].astype(np.int64)
    v = np.sort(cc * 1_000_000 + _dias(conv["fecha_convocatoria"]))
    f = cd * 1_000_000 + _dias(d["fecha_convocatoria"])
    n = np.searchsorted(v, f, side="left") - np.searchsorted(v, f - ventana, side="left")
    return pd.Series(n, index=d.index, name="comp28")


# ---------------------------------------------------------------- C: texto de la descripción del ítem
def normalizar_texto(s: pd.Series) -> pd.Series:
    """Minúsculas; se ELIMINAN los caracteres no ASCII (acentos, ¿, �: la codificación cambia entre años) y todo
    lo que no sea letra."""
    s = _str(s).str.replace(r"[^\x00-\x7f]", "", regex=True).str.lower()
    return s.str.replace(r"[^a-z]+", " ", regex=True).str.strip()


def _vec():
    return TfidfVectorizer(ngram_range=(1, 2), min_df=5, max_features=200_000, sublinear_tf=True, dtype=np.float32)


def _clf():
    return LogisticRegression(C=1.0, solver="liblinear")


def ajustar_texto(txt_tr, y_tr, grupos_tr, n_pliegues: int = 5):
    """Vectorizador y logística SOLO con entrenamiento. Devuelve (puntaje fuera de muestra del train, vectorizador,
    logística con todo el train). Fuera de muestra con GroupKFold por entidad: ni la propia fila ni otra de su
    entidad intervienen en su puntaje."""
    y_tr = np.asarray(y_tr)
    vec = _vec(); Xtr = vec.fit_transform(normalizar_texto(pd.Series(txt_tr)))
    oof = np.full(len(y_tr), np.nan)
    for a, b in GroupKFold(n_splits=n_pliegues).split(Xtr, y_tr, np.asarray(grupos_tr)):
        oof[b] = _clf().fit(Xtr[a], y_tr[a]).predict_proba(Xtr[b])[:, 1]
    return oof, vec, _clf().fit(Xtr, y_tr)


def puntuar_texto(vec, clf, txt) -> np.ndarray:
    return clf.predict_proba(vec.transform(normalizar_texto(pd.Series(txt))))[:, 1]


def puntaje_texto(txt_tr, y_tr, grupos_tr, txt_te, n_pliegues: int = 5):
    """(puntaje fuera de muestra del train, puntaje de prueba con el modelo ajustado en todo el train)."""
    oof, vec, clf = ajustar_texto(txt_tr, y_tr, grupos_tr, n_pliegues)
    return oof, puntuar_texto(vec, clf, txt_te)


# ---------------------------------------------------------------- todo junto
def agregar(d: pd.DataFrame, conv: pd.DataFrame) -> pd.DataFrame:
    """Añade A, B, D y la columna de texto (C se calcula por ventana, porque depende del entrenamiento)."""
    d = d.copy()
    d["itemcubso"], d["departamento_item"] = _str(d["itemcubso"]), _str(d["departamento_item"])
    d = historia_por(d, ["itemcubso"], "cub")
    d = historia_por(d, ["departamento_item", "objetocontractual"], "dobj")
    d["monto_rel"] = monto_relativo(d, conv)
    d["comp28"] = competencia(d, conv)
    d["descripcion_item"] = conv["descripcion_item"].reindex(d["codigoconvocatoria"]).to_numpy()
    return d
