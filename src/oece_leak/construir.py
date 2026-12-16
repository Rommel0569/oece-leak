"""Construye las tablas a nivel de proceso usadas por los experimentos (en OECE_INTERIM):
  procesos.parquet y procesos_full.parquet (2018-2025), procesos_full_2026.parquet (2018-2026) y
  procesos_SIMULADO_dayfirst.parquet (diagnóstico: fecha de contratados 2020-2023 leída con dayfirst)."""
from .rutas import RAW, INTERIM
import sys
from . import calidad, io, labels

sys.stdout.reconfigure(encoding="utf-8")


def main():
    for hasta, nombres in ((2025, ("procesos.parquet", "procesos_full.parquet")), (2026, ("procesos_full_2026.parquet",))):
        A = range(2018, hasta + 1)
        d, n = labels.etiquetar(io.leer_tabla(RAW, "CONVOCATORIAS", A), io.leer_tabla(RAW, "DESIERTOS", A))
        calidad.verificar(d)
        for nom in nombres:
            d.to_parquet(f"{INTERIM}/{nom}")
        print(f"2018-{hasta}: {len(d)} procesos, {n} parciales excluidos, tasa {d.y.mean():.4f}", flush=True)
        if hasta == 2025:
            s = d.reset_index()
            s["fecha_convocatoria"] = calidad.simular_dayfirst(s.fecha_convocatoria, (s.y == 0) & s.cohorte.between(2020, 2023))
            s.to_parquet(f"{INTERIM}/procesos_SIMULADO_dayfirst.parquet")


if __name__ == "__main__":
    main()
