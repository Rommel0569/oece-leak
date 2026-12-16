"""Modelo final del producto y predicción para procesos nuevos.

El producto devuelve un RANKING de riesgo de que el proceso quede desierto (puntaje y percentil dentro del archivo),
NO una probabilidad calibrada: tras el cambio de régimen de abril de 2025 la pendiente de calibración cayó a ~0.4.
Las cifras de desempeño de la tesis son las de T04 (rolling 2021-2025) y T19 (prueba fuera de tiempo 2026); este
modelo final NO tiene métricas de prueba propias (usa todos los datos con etiqueta madura).

Modelo (configuración final de H4, v1.1-h4): GBM control oficial (models.GBM: 250 iteraciones, lr 0.06, parada
temprana 10 % aleatorio, CUBSO top-200) + historia de entidad del año calendario anterior + puntaje de TEXTO LIBRE
(`txt_score`: TF-IDF de `descripcion_item` del primer ítem + logística; en el entrenamiento el puntaje es fuera de
muestra, GroupKFold por entidad); promedio de 3 semillas. `descripcion_item` es columna OBLIGATORIA para predecir.
El vocabulario cambia con el tiempo: conviene reentrenar y revisar el modelo cada año.
"""
import datetime as dt
import hashlib
import json
import platform
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from . import calidad, features as F, h4_features as HF, io, labels, models as M

SEMILLAS = (0, 1, 2)
CORTE_FINAL = "2026-09-30"           # oct-nov 2026: etiquetas sin madurar
NUM = ["lm", "n_items", "mes"]
HIST = ["ent_tasa", "ent_n"]
TEXTO, TXT = "descripcion_item", "txt_score"


class ColumnaFaltanteError(ValueError):
    """El archivo no trae una columna obligatoria del modelo."""


def exigir_texto(items: pd.DataFrame) -> None:
    """El modelo usa texto libre: sin `descripcion_item` no se predice (no se rellena en silencio)."""
    if TEXTO not in items.columns:
        raise ColumnaFaltanteError(f"Falta la columna obligatoria '{TEXTO}' (descripción del ítem). El modelo usa "
                                   "texto libre y no puede puntuar sin ella. Use el archivo de CONVOCATORIAS completo del OECE.")
    if items[TEXTO].isna().all() or (items[TEXTO].astype(str).str.strip() == "").all():
        raise ColumnaFaltanteError(f"La columna obligatoria '{TEXTO}' está vacía en todo el archivo; no se puede puntuar.")
CAT = F.CAT + ["itemcubso"]
T = "tipoprocesoseleccion"
ARCHIVO_MODELO, ARCHIVO_META = "modelo_final.joblib", "metadatos.json"


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def tabla_historia(d: pd.DataFrame) -> pd.DataFrame:
    """Tasa y n de desiertos por entidad y año, desplazada un año: la fila (entidad, t) describe el año t-1."""
    h = d.groupby(["codigoentidad", "cohorte"]).y.agg(["mean", "size"]).reset_index()
    h["cohorte"] += 1
    h.columns = ["codigoentidad", "cohorte", "ent_tasa", "ent_n"]
    return h


def _features(p: pd.DataFrame, historia: pd.DataFrame) -> pd.DataFrame:
    x = F.base(p.reset_index())
    x["itemcubso"] = x["itemcubso"].fillna("NA").astype(str)
    return x.merge(historia, on=["codigoentidad", "cohorte"], how="left")


def entrenar(conv: pd.DataFrame, des: pd.DataFrame, corte: str = CORTE_FINAL, desde: int = 2019, semillas=SEMILLAS):
    """Entrena el modelo final con procesos de `desde` hasta `corte` (fecha de convocatoria, inclusive)."""
    d, n_parc = labels.etiquetar(conv, des)
    calidad.verificar(d)                                   # falla si fin de semana o dias_prop negativo > 1 %
    hist = tabla_historia(d[d.fecha_convocatoria <= pd.Timestamp(corte)])
    x = _features(d, hist)
    tr = x[(x.cohorte >= desde) & (x.fecha_convocatoria <= pd.Timestamp(corte))].copy()
    tr[TXT], vec, clf = HF.ajustar_texto(tr[TEXTO], tr.y, tr.codigoentidad)    # puntaje fuera de muestra en el train
    num = NUM + HIST + [TXT]
    modelos = [M.GBM(num, cat=CAT, seed=s, topk=200).fit(tr, tr.y) for s in semillas]
    art = dict(modelos=modelos, historia=hist, tipos_vistos=sorted(tr[T].dropna().astype(str).unique()), num=num, cat=CAT,
               texto=dict(vectorizador=vec, clasificador=clf))
    params = {k: (v if isinstance(v, (int, float, str, bool, type(None), list, tuple)) else str(v)) for k, v in vec.get_params().items()}
    tfidf = dict(fecha_corte=corte, desde_cohorte=desde, columna=TEXTO, nivel="primer ítem de cada proceso",
                 normalizacion="minúsculas; se eliminan caracteres no ASCII; solo letras (h4_features.normalizar_texto)",
                 parametros_vectorizador=params, clasificador=dict(tipo="LogisticRegression", C=clf.C, solver=clf.solver),
                 puntaje_entrenamiento="fuera de muestra, GroupKFold de 5 pliegues por entidad",
                 n_terminos=len(vec.vocabulary_), vocabulario=vec.get_feature_names_out().tolist())
    meta = dict(fecha_corte=corte, desde_cohorte=desde, fecha_entrenamiento=dt.datetime.now().isoformat(timespec="seconds"),
                configuracion="H4 final: GBM + historia de entidad + texto (results/h4/h4_decision.json)",
                n_entrenamiento=int(len(tr)), tasa_desierto_entrenamiento=float(tr.y.mean()), parciales_excluidos=int(n_parc),
                columnas_numericas=num, columnas_categoricas=CAT, columnas_obligatorias_entrada=[TEXTO], semillas=list(semillas),
                config_gbm=modelos[0].kw | {"topk": 200}, tipos_de_proceso_vistos=art["tipos_vistos"],
                historia_entidad="tasa y n de desiertos de la entidad en el año calendario anterior; procesos convocados "
                                 f"en {pd.Timestamp(corte).year + 1} usan la historia de {pd.Timestamp(corte).year} solo hasta {corte}",
                salida="ranking de riesgo (puntaje y percentil); NO es una probabilidad calibrada",
                versiones=dict(python=platform.python_version(), pandas=pd.__version__, numpy=np.__version__,
                               scikit_learn=__import__("sklearn").__version__, joblib=joblib.__version__,
                               pyarrow=__import__("pyarrow").__version__),
                tfidf=tfidf)
    return art, meta


def guardar(art, meta, carpeta, archivos_entrada=()):
    carpeta = Path(carpeta); carpeta.mkdir(parents=True, exist_ok=True)
    meta = dict(meta, sha256_datos_entrada={Path(a).name: sha256(a) for a in archivos_entrada})
    joblib.dump(art, carpeta / ARCHIVO_MODELO)
    meta["sha256_modelo"] = sha256(carpeta / ARCHIVO_MODELO)
    (carpeta / ARCHIVO_META).write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return carpeta


def cargar(carpeta):
    carpeta = Path(carpeta)
    return joblib.load(carpeta / ARCHIVO_MODELO), json.loads((carpeta / ARCHIVO_META).read_text(encoding="utf-8"))


def procesos_nuevos(items: pd.DataFrame) -> pd.DataFrame:
    """Ítems de CONVOCATORIAS (columnas ya en minúscula) -> una fila por proceso, fechas con formato %Y-%m-%d."""
    p = labels.procesos(items, labels.FORMATO_CONV)
    p["cohorte"] = p["fecha_convocatoria"].dt.year
    return p


def informe_calidad(p: pd.DataFrame, umbral=calidad.UMBRAL) -> dict:
    """Control de fechas para procesos SIN etiqueta (clase = -1). 'aprobado' es False si algo supera el umbral."""
    sin_fecha = float(p["fecha_convocatoria"].isna().mean()) if len(p) else 0.0
    t = calidad.tabla_calidad(p.assign(y=-1).dropna(subset=["fecha_convocatoria"]))
    cols = [c for c in t.columns if c not in ("cohorte", "y", "n")]
    malos = bool((t[cols] > umbral).any(axis=None)) or sin_fecha > umbral
    return dict(aprobado=not malos, umbral=umbral, pct_sin_fecha_legible=sin_fecha,
                tabla=t.drop(columns="y").to_dict(orient="records"))


def predecir(art, items: pd.DataFrame, exigir_calidad=True):
    """Devuelve (ranking, informe). El ranking ordena de mayor a menor riesgo; percentil 100 = más riesgoso del archivo."""
    if art.get("texto") is not None:
        exigir_texto(items)
    p = procesos_nuevos(items)
    inf = informe_calidad(p)
    if exigir_calidad and not inf["aprobado"]:
        raise calidad.CalidadFechasError(f"Control de calidad de fechas no aprobado: {inf}")
    x = _features(p.dropna(subset=["fecha_convocatoria"]), art["historia"])
    if art.get("texto") is not None:
        x[TXT] = HF.puntuar_texto(art["texto"]["vectorizador"], art["texto"]["clasificador"], x[TEXTO])
    s = np.mean([m.predict_proba1(x) for m in art["modelos"]], 0)
    nuevo = ~x[T].astype(str).isin(set(art["tipos_vistos"]))
    r = pd.DataFrame({"codigoconvocatoria": x["codigoconvocatoria"], "codigoentidad": x["codigoentidad"],
                      "tipoprocesoseleccion": x[T], "objetocontractual": x["objetocontractual"],
                      "fecha_convocatoria": x["fecha_convocatoria"].dt.date, "descripcion_proceso": x.get("descripcion_proceso"),
                      "puntaje_riesgo": s, "tipo_proceso_no_visto": nuevo.values})
    r["percentil"] = (r["puntaje_riesgo"].rank(pct=True) * 100).round(1)
    r = r.sort_values("puntaje_riesgo", ascending=False).reset_index(drop=True)
    r.insert(0, "posicion", np.arange(1, len(r) + 1))
    inf["n_procesos"] = int(len(r)); inf["n_tipo_proceso_no_visto"] = int(nuevo.sum())
    return r, inf


def leer_convocatorias(path) -> pd.DataFrame:
    """xlsx o csv; columnas en minúscula (io.leer). Las fechas se convierten luego con formato %Y-%m-%d."""
    return io.leer(path)
