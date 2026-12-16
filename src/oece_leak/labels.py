"""Unidad de análisis: proceso (codigoconvocatoria). y=1 desierto total, y=0 contratado."""
import pandas as pd

COLS = ["codigoentidad", "descripcion_proceso", "descripcion_item", "itemcubso", "tipoentidad", "objetocontractual", "sistema_contratacion",
        "tipoprocesoseleccion", "montoreferencial", "departamento_item", "fecha_convocatoria", "fechapresentacionpropuesta",
        "fechaintegracionbases", "tipocompra", "tipo_compra"]


FORMATO_CONV = "%Y-%m-%d"   # CONVOCATORIAS (Diccionario: aaaa-mm-dd hh:mm:ss)
FORMATO_DES = "%d/%m/%Y"    # DESIERTOS (Diccionario: dd/mm/aaaa)


def parse_fecha(s: pd.Series, formato: str) -> pd.Series:
    """Lee fechas con formato EXPLÍCITO (nunca dayfirst ni inferencia): las primeras 10 posiciones de la cadena.
    Si la columna ya viene como fecha (xlsx de 2018-2019), se respeta."""
    if pd.api.types.is_datetime64_any_dtype(s):
        return s
    return pd.to_datetime(s.astype("string").str.strip().str[:10], format=formato, errors="coerce")


def procesos(df: pd.DataFrame, formato: str = FORMATO_CONV) -> pd.DataFrame:
    g = df.groupby("codigoconvocatoria")
    p = g.first()[[c for c in COLS if c in df.columns]].copy()
    p["n_items"] = g.size()
    p["fecha_convocatoria"] = parse_fecha(p["fecha_convocatoria"], formato)
    if "fechapresentacionpropuesta" in p.columns:
        p["fecha_presentacion"] = parse_fecha(p.pop("fechapresentacionpropuesta"), formato)
    if "fechaintegracionbases" in p.columns:
        p["fecha_bases"] = parse_fecha(p.pop("fechaintegracionbases"), formato)
    return p


def etiquetar(conv: pd.DataFrame, des: pd.DataFrame):
    """Devuelve (datos etiquetados, n_parciales_excluidos)."""
    cp, dp = procesos(conv, FORMATO_CONV), procesos(des, FORMATO_DES)
    ambos = cp.index.intersection(dp.index)  # parciales: se excluyen
    d = pd.concat([cp.drop(ambos).assign(y=0), dp.drop(ambos).assign(y=1)])
    d["cohorte"] = d["fecha_convocatoria"].dt.year
    return d, len(ambos)
