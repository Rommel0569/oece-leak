"""Lectura robusta de tablas del OECE (xlsx o csv latin-1); columnas en minúscula."""
from .rutas import RAW, INTERIM, RES
from pathlib import Path
import pandas as pd


def norm(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()
    return df


def leer(path) -> pd.DataFrame:
    path = Path(path)
    if path.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    else:
        with open(path, "rb") as fh:
            cab = fh.readline().decode("latin-1")
        sep = ";" if cab.count(";") > cab.count(",") else ","
        try:
            df = pd.read_csv(path, sep=sep, encoding="utf-8", low_memory=False)
        except UnicodeDecodeError:
            df = pd.read_csv(path, sep=sep, encoding="latin-1", low_memory=False)
    df = norm(df)
    for c in ("codigoentidad", "codigoconvocatoria"):  # mismo tipo en xlsx y csv
        if c in df.columns:
            df[c] = df[c].astype("string").str.strip().str.replace(r"\.0$", "", regex=True).str.lstrip("0")
    return df


def leer_tabla(raw_dir, prefijo: str, anios) -> pd.DataFrame:
    """Une CONVOCATORIAS2018.xlsx, DESIERTOS2019.csv, etc. Agrega la columna `anio_archivo`."""
    raw_dir = Path(raw_dir)
    partes = []
    for a in anios:
        pq = Path(INTERIM) / f"{prefijo}{a}.parquet"
        if pq.exists():
            partes.append(pd.read_parquet(pq).assign(anio_archivo=a)); continue
        hallados = sorted(raw_dir.glob(f"{prefijo}{a}*.*"))
        if not hallados:
            print(f"[aviso] no se encontró {prefijo}{a}")
            continue
        partes.append(leer(hallados[0]).assign(anio_archivo=a))
    if not partes:
        raise FileNotFoundError(f"Sin archivos {prefijo}* en {raw_dir}")
    return pd.concat(partes, ignore_index=True)
