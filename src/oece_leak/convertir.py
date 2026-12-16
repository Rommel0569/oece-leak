"""Convierte data/raw/*.xlsx a data/interim/<TABLA><AÑO>.parquet (una sola vez; xlsx es lento)."""
from .rutas import RAW, INTERIM, RES
import re, sys
from pathlib import Path
from . import io


def main(raw=RAW, out=INTERIM):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    for f in sorted(Path(raw).glob("*.*")):
        m = re.match(r"([A-Za-z]+?)(\d{4})", f.stem)
        if not m or f.suffix.lower() not in (".xlsx", ".csv") or f.stem.lower().startswith("diccionario"):
            continue
        dst = out / f"{m.group(1).upper()}{m.group(2)}.parquet"
        if dst.exists():
            continue
        df = io.leer(f)
        df = df.astype({c: "string" for c in df.columns if df[c].dtype == object})
        df.to_parquet(dst); print(dst.name, df.shape, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
