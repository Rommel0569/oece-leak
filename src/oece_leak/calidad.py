"""Verificación automática de calidad de fechas. Falla si algo supera el umbral (1 %).
Detecta el error de lectura de fechas (dayfirst=True sobre fechas ISO), que intercambia mes y día y produce
procesos en fin de semana y dias_prop negativos que no existen en los datos reales."""
import pandas as pd

UMBRAL = 0.01


class CalidadFechasError(RuntimeError):
    pass


def tabla_calidad(d: pd.DataFrame) -> pd.DataFrame:
    """% de convocatorias en fin de semana y % de dias_prop / dias_bases negativos, por año (cohorte) y clase."""
    x = pd.DataFrame({"cohorte": d["cohorte"], "y": d["y"],
                      "fin_de_semana": d["fecha_convocatoria"].dt.dayofweek >= 5})
    if "fecha_presentacion" in d.columns:
        x["dias_prop_neg"] = ((d["fecha_presentacion"] - d["fecha_convocatoria"]).dt.days < 0).where(d["fecha_presentacion"].notna())
    if "fecha_bases" in d.columns:
        x["dias_bases_neg"] = ((d["fecha_bases"] - d["fecha_convocatoria"]).dt.days < 0).where(d["fecha_bases"].notna())
    cols = [c for c in x.columns if c not in ("cohorte", "y")]
    t = x.groupby(["cohorte", "y"])[cols].mean().astype(float)
    t["n"] = x.groupby(["cohorte", "y"]).size()
    return t.reset_index()


def verificar(d: pd.DataFrame, umbral: float = UMBRAL, falla: bool = True) -> pd.DataFrame:
    t = tabla_calidad(d)
    cols = [c for c in t.columns if c not in ("cohorte", "y", "n")]
    malos = t[(t[cols] > umbral).any(axis=1)]
    if len(malos) and falla:
        raise CalidadFechasError(
            f"Calidad de fechas: valores > {umbral:.0%} (posible lectura errónea mes/día). "
            f"Revisa el parseo de fechas ISO de CONVOCATORIAS:\n{malos.round(4).to_string(index=False)}")
    return t


def simular_dayfirst(fechas: pd.Series, mascara) -> pd.Series:
    """Reproduce el error de leer una fecha ISO (aaaa-mm-dd) con dayfirst=True: si el día es <= 12, se intercambian
    mes y día. Solo para diagnóstico y pruebas (T03 'dayfirst_simulado', T17b)."""
    f = pd.to_datetime(fechas)
    m = pd.Series(mascara, index=f.index).astype(bool) & (f.dt.day <= 12)
    sw = pd.to_datetime(dict(year=f.dt.year, month=f.dt.day, day=f.dt.month), errors="coerce")
    return f.where(~m, sw)
