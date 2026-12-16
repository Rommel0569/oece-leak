"""Comparar la variable 'previos con la misma descripcion' entre dos pipelines.

Uso (desde la raiz del proyecto):
    python scripts/comparar_reconvocatoria.py data/interim/procesos.parquet

Entrada: tabla a nivel de proceso (una fila por codigoconvocatoria) con columnas:
    codigoconvocatoria (columna o indice), codigoentidad, descripcion_proceso, itemcubso,
    fecha_convocatoria, y, tipoentidad, objetocontractual, sistema_contratacion,
    tipoprocesoseleccion, departamento_item, montoreferencial, n_items
    (cohorte es opcional: si falta, se usa el año de fecha_convocatoria).
Acepta .parquet o .pkl. No modifica ningun archivo del proyecto; solo escribe
results/comparacion_reconvocatoria.csv y el reporte por pantalla.

Que hace:
  1. Construye 3 claves de "misma descripcion" (solo letras; con digitos; entidad+letras).
  2. nprev = nº de procesos con la misma clave y fecha_convocatoria ESTRICTAMENTE anterior.
     No usa ningun resultado (y). Se conoce al convocar.
  3. Reporta % con previo por clase y año, AUC univariado de nprev (2022-23 y 2024-25),
     y 10 ejemplos de descripciones normalizadas por clase.
  4. Compara un GBM base (+historial de entidad) contra base + nprev, con iteraciones
     FIJAS (150) y sin parada temprana, para que la comparacion no tenga ruido de entrenamiento.
"""
import os
import re
import sys
import unicodedata

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier as HGB
from sklearn.metrics import roc_auc_score

RUTA = sys.argv[1] if len(sys.argv) > 1 else "data/interim/procesos.parquet"
SALIDA = "results/comparacion_reconvocatoria.csv"
LAG = 90      # dias; solo para la tasa historica de la entidad (usa resultados previos)
ITER = 150    # fijo, sin parada temprana


# ---------- carga ----------
d = pd.read_pickle(RUTA) if RUTA.endswith(".pkl") else pd.read_parquet(RUTA)
if "codigoconvocatoria" not in d.columns:
    d = d.reset_index()
d["fecha_convocatoria"] = pd.to_datetime(d["fecha_convocatoria"])
if "cohorte" not in d.columns:
    d["cohorte"] = d["fecha_convocatoria"].dt.year
d = d.sort_values("fecha_convocatoria", kind="stable").reset_index(drop=True)
print(f"procesos: {len(d):,} | desiertos: {d.y.mean():.3%}")
day = ((d["fecha_convocatoria"] - pd.Timestamp("2000-01-01")).dt.days).to_numpy(float)
y = d["y"].to_numpy(float)


# ---------- claves ----------
PALABRAS = r"\b(primera|segunda|tercera|cuarta|quinta|convocatoria|reconvocatoria|nro|n)\b"


def _base(s):
    s = unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()
    return re.sub(PALABRAS, " ", s)


def clave_letras(s):
    if not isinstance(s, str):
        return ""
    s = re.sub(r"[^a-z]+", " ", _base(s)).strip()
    return s if len(s) >= 12 else ""


def clave_digitos(s):
    if not isinstance(s, str):
        return ""
    s = re.sub(r"[^a-z0-9]+", " ", _base(s)).strip()
    return s if len(s) >= 12 else ""


d["k_letras"] = d["descripcion_proceso"].map(clave_letras)
d["k_digitos"] = d["descripcion_proceso"].map(clave_digitos)
d["k_ent_letras"] = np.where(d["k_letras"] != "",
                             d["codigoentidad"].astype(str) + "|" + d["k_letras"], "")
CLAVES = ["k_letras", "k_digitos", "k_ent_letras"]


# ---------- historial (estricto: solo dias anteriores) ----------
def historial(claves, lag=LAG):
    """nprev: previos con fecha estrictamente menor (no usa y).
    nk, sk: previos con fecha <= hoy-lag y cuantos de ellos fueron desiertos (usa y de previos)."""
    n = len(d)
    nprev, nk, sk = np.zeros(n), np.zeros(n), np.zeros(n)
    for k, idx in pd.Series(np.arange(n)).groupby(claves.to_numpy()):
        if len(idx) < 2 or (isinstance(k, str) and k == ""):
            continue
        idx = idx.to_numpy()
        o = np.argsort(day[idx], kind="stable")
        idx = idx[o]
        dd, yy = day[idx], y[idx]
        cs = np.concatenate([[0], np.cumsum(yy)])
        izq = np.searchsorted(dd, dd, side="left")
        j = np.minimum(np.searchsorted(dd, dd - lag, side="right"), izq)
        nprev[idx], nk[idx], sk[idx] = izq, j, cs[j]
    return nprev, nk, sk


for c in CLAVES:
    d["np_" + c] = historial(d[c])[0]
np_e, nk_e, sk_e = historial(d["codigoentidad"].astype(str))
d["ent_nprev"] = np_e
d["ent_rate"] = np.where(nk_e >= 3, sk_e / np.maximum(nk_e, 1), np.nan)


# ---------- 1) diagnostico univariado ----------
print("\n=== % de procesos con algun previo de la misma clave, por clase y año ===")
filas = []
for c in CLAVES:
    h = d["np_" + c] > 0
    tab = h.groupby([d.cohorte, d.y]).mean().unstack().round(3)
    tab["razon_y1/y0"] = (tab[1] / tab[0]).round(2)
    print(f"\n[{c}]  global: y=0 {h[d.y == 0].mean():.3f} | y=1 {h[d.y == 1].mean():.3f}")
    print(tab.to_string())
    for ventana, años in [("2022-23", [2022, 2023]), ("2024-25", [2024, 2025])]:
        m = d.cohorte.isin(años)
        if m.sum() and d.y[m].nunique() == 2:
            a = roc_auc_score(d.y[m], d.loc[m, "np_" + c])
            print(f"  AUC univariado de nprev ({c}, {ventana}): {a:.4f}")
            filas.append({"tipo": "auc_univariado", "clave": c, "ventana": ventana, "valor": a})

print("\n=== 10 ejemplos de claves normalizadas con previo (clave solo letras) ===")
for cl, nombre in [(1, "DESIERTOS"), (0, "CONTRATADOS")]:
    ej = d[(d.y == cl) & (d.np_k_letras > 0)].sample(10, random_state=0)
    print(f"\n-- {nombre}")
    for _, r in ej.iterrows():
        print(f"  [{int(r.np_k_letras)} previos] {r.k_letras[:90]}")


# ---------- 2) modelo: base + historial de entidad  vs  + nprev ----------
d["month"] = d["fecha_convocatoria"].dt.month
d["lmonto"] = np.log1p(d["montoreferencial"].fillna(0))
top = d["itemcubso"].value_counts().index[:200]
d["cubso"] = np.where(d["itemcubso"].isin(top), d["itemcubso"], "OTRO")
CATS = ["tipoentidad", "objetocontractual", "sistema_contratacion",
        "tipoprocesoseleccion", "departamento_item", "cubso"]
for c in CATS:
    d[c] = d[c].astype("category")
BASE = CATS + ["lmonto", "n_items", "month", "ent_nprev", "ent_rate"]


def auc_modelo(cols, tr, te):
    m = HGB(max_iter=ITER, learning_rate=0.06, early_stopping=False,
            categorical_features="from_dtype", random_state=0)
    m.fit(d.loc[tr, cols], d.y[tr])
    return roc_auc_score(d.y[te], m.predict_proba(d.loc[te, cols])[:, 1])


print("\n=== GBM (150 iteraciones fijas, sin parada temprana) ===")
for nombre, tr_años, te_años in [("2019-20 -> 2022-23", [2019, 2020], [2022, 2023]),
                                 ("2019-23 -> 2024-25", list(range(2019, 2024)), [2024, 2025])]:
    tr, te = d.cohorte.isin(tr_años), d.cohorte.isin(te_años)
    if not te.any():
        continue
    base = auc_modelo(BASE, tr, te)
    print(f"\n{nombre}: base (+hist. entidad) AUC = {base:.4f}")
    filas.append({"tipo": "base", "clave": "", "ventana": nombre, "valor": base})
    for c in CLAVES:
        a = auc_modelo(BASE + ["np_" + c], tr, te)
        print(f"   + nprev[{c}]: AUC = {a:.4f}  (delta {a - base:+.4f})")
        filas.append({"tipo": "base+nprev", "clave": c, "ventana": nombre, "valor": a - base})

os.makedirs("results", exist_ok=True)
pd.DataFrame(filas).to_csv(SALIDA, index=False)
print(f"\nGuardado: {SALIDA}")
