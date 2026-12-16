"""Orden única: de las tablas originales del OECE (data/raw) a results/TABLAS_FINALES.md, con semillas fijas.

Uso (desde la raíz del proyecto):
    python scripts/reproducir.py                      # escribe en results/ y data/interim/
    python scripts/reproducir.py --base results/producto/reproduccion --interim data/interim_repro
        (corrida de verificación: no toca results/ ni data/interim/)

Pasos (cada uno se cronometra y se anota en <base>/results/tiempos_reproduccion.csv):
  1 convertir xlsx/csv -> parquet        6 ablación de fugas (B=1000, 3 semillas)       T03
  2 tablas por proceso + simulación      7 rolling-origin 2021-2025 (B=1000, 3 semillas) T04-T05
  3 reconvocatoria (B=300)  T15, T18     8 H3 y variante (B=1000, 3 semillas)            T06-T09
  4 placebo global (B=300)  T16          9 calibración, carga, SHAP, subgrupos (B=1000)  T10-T14
  5 script del autor (fechas correctas   10 prueba fuera de tiempo 2026 (B=1000)         T01-T02, T19-T23
    y dayfirst simulado)    T17a-b       11 consolidar tablas -> TABLAS_FINALES.md/.xlsx
Las semillas están fijadas en el código (GBM 0,1,2; bootstrap 0; desempates 0). Requiere los 18 archivos de data/raw.
"""
import argparse
import csv
import os
import re
import subprocess
import unicodedata
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=".", help="carpeta base: los resultados van a <base>/results")
    ap.add_argument("--interim", default="data/interim")
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--desde-paso", type=int, default=1)
    a = ap.parse_args()
    base = (RAIZ / a.base).resolve(); res = base / "results"; interim = (RAIZ / a.interim).resolve()
    res.mkdir(parents=True, exist_ok=True); interim.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, OECE_RAW=str((RAIZ / a.raw).resolve()), OECE_INTERIM=str(interim), OECE_RESULTS=str(res),
               PYTHONPATH=str(RAIZ / "src"), PYTHONHASHSEED="0", PYTHONIOENCODING="utf-8")
    py = sys.executable
    pasos = [
        (1, "convertir", [py, "-m", "oece_leak.convertir"], None, RAIZ),
        (2, "tablas por proceso", [py, "-m", "oece_leak.construir"], None, RAIZ),
        (3, "reconvocatoria", [py, "-m", "oece_leak.experimentos"], "300", RAIZ),
        (4, "placebo global", [py, "-m", "oece_leak.experimentos", "placebo"], "300", RAIZ),
        (5, "script del autor (fechas correctas)", [py, str(RAIZ / "scripts/comparar_reconvocatoria.py"), str(interim / "procesos.parquet")], None, base),
        (5, "script del autor (dayfirst simulado)", [py, str(RAIZ / "scripts/comparar_reconvocatoria.py"), str(interim / "procesos_SIMULADO_dayfirst.parquet")], None, base),
        (6, "ablación", [py, "-m", "oece_leak.pasos3a5", "ablacion"], "1000", RAIZ),
        (7, "rolling-origin", [py, "-m", "oece_leak.pasos3a5", "rolling"], "1000", RAIZ),
        (8, "H3 y variante", [py, "-m", "oece_leak.pasos6", "h3"], "1000", RAIZ),
        (9, "calibración, carga, SHAP, subgrupos", [py, "-m", "oece_leak.pasos4", "todo"], "1000", RAIZ),
        (10, "prueba fuera de tiempo 2026", [py, "-m", "oece_leak.punto6"], "1000", RAIZ),
        (11, "consolidar tablas", [py, str(RAIZ / "scripts/consolidar_tablas.py")], None, RAIZ),
    ]
    tiempos, t_total = [], time.time()
    for n, nombre, cmd, B, cwd in pasos:
        if n < a.desde_paso:
            continue
        e = dict(env, **({"OECE_B": B} if B else {}))
        slug = re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().lower()).strip("_")
        log = res / f"_log_paso{n:02d}_{slug[:40]}.txt"  # nombre completo: las dos corridas del paso 5 no se pisan
        print(f"[{time.strftime('%H:%M:%S')}] paso {n}: {nombre} ...", flush=True)
        t0 = time.time()
        with open(log, "a", encoding="utf-8") as fh:
            r = subprocess.run(cmd, cwd=cwd, env=e, stdout=fh, stderr=subprocess.STDOUT)
        dur = time.time() - t0
        if n == 5:  # el script del autor escribe <cwd>/results/comparacion_reconvocatoria.csv: se renombra según la entrada
            sufijo = "SIMULADO_dayfirst" if "dayfirst" in nombre else "fechas_correctas"
            (res / "comparacion_reconvocatoria.csv").replace(res / f"comparacion_reconvocatoria_{sufijo}.csv")
        tiempos.append(dict(paso=n, nombre=nombre, segundos=round(dur, 1), codigo_salida=r.returncode))
        print(f"    -> {dur / 60:.1f} min (código {r.returncode}); log: {log.name}", flush=True)
        if r.returncode != 0:
            print("Falló el paso; ver el log. Se detiene.", flush=True)
            break
    tiempos.append(dict(paso="total", nombre="corrida completa", segundos=round(time.time() - t_total, 1), codigo_salida=""))
    with open(res / "tiempos_reproduccion.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["paso", "nombre", "segundos", "codigo_salida"]); w.writeheader(); w.writerows(tiempos)
    print(f"Total: {tiempos[-1]['segundos'] / 60:.1f} min. Tablas: {res / 'TABLAS_FINALES.md'}", flush=True)


if __name__ == "__main__":
    main()
