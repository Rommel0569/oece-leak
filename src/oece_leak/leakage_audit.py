"""Auditoría de fugas: compara entre clases (a) % vacíos, (b) rango/distribución, (c) AUC univariado.
Una columna cuyo AUC solo ya es alto, o cuyo % de vacíos difiere mucho entre clases, es sospechosa."""
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score


def _num(s: pd.Series) -> pd.Series:
    if pd.api.types.is_datetime64_any_dtype(s):
        return s.astype("int64").where(s.notna())
    return pd.to_numeric(s, errors="coerce")


def auditar(df: pd.DataFrame, y_col="y", umbral_vacios=0.05, umbral_auc=0.60) -> pd.DataFrame:
    y = df[y_col].to_numpy()
    filas = []
    for c in df.columns:
        if c == y_col:
            continue
        s = df[c]
        v0, v1 = s[y == 0].isna().mean(), s[y == 1].isna().mean()
        nunq0, nunq1 = s[y == 0].nunique(), s[y == 1].nunique()
        auc = np.nan
        x = _num(s)
        if x.notna().mean() > 0.5:
            xf = x.fillna(x.median())
            if xf.nunique() > 1:
                a = roc_auc_score(y, xf)
                auc = max(a, 1 - a)
        elif s.notna().any():
            # categórica: AUC de la tasa por categoría (optimista; solo para marcar)
            m = pd.Series(y, index=s.index).groupby(s.fillna("NA")).transform("mean")
            auc = roc_auc_score(y, m)
        filas.append(dict(columna=c, vacios_y0=v0, vacios_y1=v1, dif_vacios=abs(v0 - v1),
                          min_y0=x[y == 0].min() if x.notna().any() else np.nan,
                          min_y1=x[y == 1].min() if x.notna().any() else np.nan,
                          nunique_y0=nunq0, nunique_y1=nunq1, auc_univariado=auc))
    r = pd.DataFrame(filas)
    r["sospechosa"] = (r["dif_vacios"] > umbral_vacios) | (r["auc_univariado"] > umbral_auc)
    return r.sort_values("auc_univariado", ascending=False)


def nombres_distintos(conv: pd.DataFrame, des: pd.DataFrame) -> dict:
    """Columnas que existen solo en una tabla (p. ej. tipocompra vs tipo_compra)."""
    a, b = set(conv.columns), set(des.columns)
    return {"solo_convocatorias": sorted(a - b), "solo_desiertos": sorted(b - a)}
