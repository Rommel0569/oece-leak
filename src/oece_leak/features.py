"""SOLO variables conocidas al convocar.
NO usar: dias_bases, dias_prop, día de la semana, tipocompra/tipo_compra, fechas faltantes."""
import numpy as np
import pandas as pd

CAT = ["tipoentidad", "objetocontractual", "sistema_contratacion",
       "tipoprocesoseleccion", "departamento_item"]
NUM_BASE = ["lm", "n_items", "mes"]
PROHIBIDAS = ["dias_bases", "dias_prop", "dow", "tipocompra", "tipo_compra",
              "fechaintegracionbases", "fechapresentacionpropuesta"]


def base(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    d["lm"] = np.log1p(d["montoreferencial"].clip(lower=0))
    d["mes"] = d["fecha_convocatoria"].dt.month
    for k in CAT:
        d[k] = d[k].fillna("NA").astype(str)
    return d


def historia_entidad(d: pd.DataFrame) -> pd.DataFrame:
    """Tasa de desierto de la entidad en el AÑO CALENDARIO ANTERIOR (ya resuelto)."""
    h = d.groupby(["codigoentidad", "cohorte"]).y.agg(["mean", "size"]).reset_index()
    h["cohorte"] += 1
    h.columns = ["codigoentidad", "cohorte", "ent_tasa", "ent_n"]
    return d.reset_index().merge(h, on=["codigoentidad", "cohorte"], how="left").set_index("codigoconvocatoria")


def asegurar_sin_fuga(cols) -> None:
    mal = [c for c in cols if c in PROHIBIDAS]
    if mal:
        raise ValueError(f"Variables con fuga o no conocidas al convocar: {mal}")


# ---------------------------------------------------------------- reconvocatorias
import re
import unicodedata

_STOP = r"\b(primera|segunda|tercera|cuarta|quinta|sexta|primer|segundo|tercer|convocatoria|reconvocatoria|nro|n)\b"


def normalizar_desc(s: pd.Series) -> pd.Series:
    """minúsculas, sin tildes, sin dígitos ni puntuación, sin 'primera/segunda/convocatoria'."""
    def f(x):
        x = unicodedata.normalize("NFKD", str(x).lower()).encode("ascii", "ignore").decode()
        x = re.sub(r"[^a-z\s]", " ", x)
        x = re.sub(_STOP, " ", x)
        return re.sub(r"\s+", " ", x).strip()
    return s.fillna("").map(f)


def y_barajada_en_clave(d: pd.DataFrame, seed: int = 0, por_entidad: bool = True) -> np.ndarray:
    """PLACEBO: baraja y dentro de cada clave (misma entidad+descripción). La ganancia debe ser cero."""
    desc = normalizar_desc(d["descripcion_proceso"])
    clave = (d["codigoentidad"].astype(str) + "|" + desc) if por_entidad else desc
    codes = pd.factorize(clave)[0]
    r = np.random.default_rng(seed).random(len(d))
    por_codigo = np.argsort(codes, kind="stable")
    barajado = np.lexsort((r, codes))
    y = d["y"].to_numpy(); out = y.copy()
    out[por_codigo] = y[barajado]
    return out


def _dias(s: pd.Series) -> np.ndarray:
    return (s.astype("datetime64[ns]").astype("int64") // 86_400_000_000_000).to_numpy()


def reconvocatoria(d: pd.DataFrame, rezago: int, min_chars: int = 12, por_entidad: bool = True, y=None) -> pd.DataFrame:
    """Para cada proceso, mira procesos PREVIOS (fecha_convocatoria estrictamente menor) con la misma clave
    (entidad+descripción normalizada, o solo descripción).
      rc_n_prev   : nº de previos (solo existencia; no usa el resultado)
      rc_dias     : días desde el previo más reciente
      rc_n_des    : nº de previos DESIERTOS cuyo resultado ya era conocido al convocar el actual
      rc_prev_des : 1 si rc_n_des > 0
    Regla de 'conocido': DESIERTOS no trae fecha de declaración. Se usa la fecha de presentación de propuestas
    del previo (si es válida: año >= 2000 y >= su convocatoria) o, si falta, su fecha de convocatoria; a eso se suma
    `rezago` días. El previo cuenta si esa fecha <= fecha de convocatoria del actual.
    rezago=0 es solo diagnóstico (cota de fuga), nunca un resultado."""
    desc = normalizar_desc(d["descripcion_proceso"])
    clave = (d["codigoentidad"].astype(str) + "|" + desc) if por_entidad else desc
    ok = (desc.str.len() >= min_chars).to_numpy()
    t_all = _dias(d["fecha_convocatoria"])
    fp = d["fecha_presentacion"] if "fecha_presentacion" in d.columns else pd.Series(pd.NaT, index=d.index)
    valida = (fp.dt.year >= 2000) & (fp >= d["fecha_convocatoria"])
    base_known = np.where(valida.to_numpy(), _dias(fp.where(valida, d["fecha_convocatoria"])), t_all)
    y_all = d["y"].to_numpy() if y is None else np.asarray(y)
    n_prev = np.zeros(len(d), int); dias = np.full(len(d), np.nan); n_des = np.zeros(len(d), int)
    pos = pd.Series(np.arange(len(d))).groupby(clave.to_numpy()).indices
    for k, ix in pos.items():
        if len(ix) < 2 or not ok[ix[0]]:
            continue
        o = ix[np.argsort(t_all[ix], kind="stable")]
        t, y_, tk = t_all[o], y_all[o], base_known[o] + rezago
        npv = np.searchsorted(t, t, side="left")
        n_prev[o] = npv
        m = npv > 0
        dias[o[m]] = t[m] - t[npv[m] - 1]
        for a in range(0, len(o), 1500):          # bloques: evita matrices enormes en claves muy repetidas
            sl = slice(a, a + 1500)
            M = (t[None, :] < t[sl, None]) & (tk[None, :] <= t[sl, None])
            n_des[o[sl]] = (M * y_[None, :]).sum(1)
    out = d.copy()
    out["rc_n_prev"], out["rc_dias"], out["rc_n_des"] = n_prev, dias, n_des
    out["rc_prev_des"] = (n_des > 0).astype(int)
    return out


RC = ["rc_n_prev", "rc_dias", "rc_n_des", "rc_prev_des"]
