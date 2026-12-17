"""Línea base "historia de entidad sola": ordena por la tasa de desiertos de la entidad en t-1 (ent_tasa);
empates por número de procesos de la entidad en t-1 (ent_n, más procesos = más arriba). Entidades sin historia:
tasa global del entrenamiento. No se ajusta ningún modelo (determinista).

Se evalúa igual que las demás bases:
  - rolling-origin 2021-2025 (entrenar 2019..t-1, como T04; procesos_full.parquet);
  - prueba 2026 ventana B (entrenar 2019-2025, probar ene-sep 2026; procesos_full_2026.parquet, como T19);
  - bootstrap por entidad B=1000 (semilla 0); el GBM+historia de la comparación pareada promedia 3 semillas.
Las filas nuevas se AÑADEN al final de rolling_2026-12-15.csv, rolling_diferencias_pareadas_2026-12-15.csv y
punto6_prueba_2026_2026-12-16.csv (las filas existentes no se reescriben).
Uso: OECE_B=1000 python -m oece_leak.linea_historia"""
from .rutas import INTERIM, RES
import datetime as dt, io, os, sys
import numpy as np, pandas as pd
from . import features as F, models as M, evaluate as E
from .pasos3a5 import cargar, fila, NUM, CAT
from .punto6 import fila6, precision_top

sys.stdout.reconfigure(encoding="utf-8")
B = int(os.environ.get("OECE_B", 1000)); SEEDS = (0, 1, 2); HOY = dt.date.today().isoformat()
HIST = ["ent_tasa", "ent_n"]; NOMBRE = "historia_sola"
ROLLING, DIFS, P6 = f"{RES}/rolling_2026-12-15.csv", f"{RES}/rolling_diferencias_pareadas_2026-12-15.csv", f"{RES}/punto6_prueba_2026_2026-12-16.csv"


def puntaje_historia(te: pd.DataFrame, tasa_global: float) -> np.ndarray:
    """Rango lexicográfico (ent_tasa, ent_n): mayor tasa = mayor riesgo; empates, más procesos arriba."""
    k = pd.DataFrame({"t": te["ent_tasa"].fillna(tasa_global).to_numpy(), "n": te["ent_n"].fillna(0).to_numpy()})
    return k.groupby(["t", "n"], sort=True).ngroup().to_numpy().astype(float)


def gbm_historia(tr, te):
    return np.mean([M.GBM(NUM + HIST, cat=CAT, seed=s, topk=200).fit(tr, tr.y).predict_proba1(te) for s in SEEDS], 0)


def carga_ic(y, s, g):
    return E.bootstrap_ic(np.asarray(y), s, np.asarray(g), B=B, fns={"carga10": E.carga_revision})["carga10"]


def anexar(ruta, filas: pd.DataFrame):
    """Añade filas al final del CSV con sus mismas columnas, sin reescribir las existentes."""
    cols = pd.read_csv(ruta, nrows=0).columns
    crudo = open(ruta, "rb").read()
    fin = "\r\n" if b"\r\n" in crudo[:4096] else "\n"
    txt = filas.reindex(columns=cols).to_csv(index=False, header=False, lineterminator=fin)
    with open(ruta, "a", encoding="utf-8", newline="") as f:
        if not crudo.endswith(fin.encode()):
            f.write(fin)
        f.write(txt)


def main():
    detalle, nuevas_roll, P = [], [], []
    # ---------------- rolling-origin 2021-2025
    d = cargar("correcta"); h = F.historia_entidad(d.set_index("codigoconvocatoria")).reset_index()
    ref = pd.read_csv(ROLLING).set_index(["experimento", "split"]).auc
    for t in range(2021, 2026):
        tr, te = h[h.cohorte.between(2019, t - 1)], h[h.cohorte == t]
        regla = M.ReglaTasa().fit(tr, tr.y).predict_proba1(te)
        s = puntaje_historia(te, tr.y.mean()); g = gbm_historia(tr, te)
        assert abs(E.metricas(te.y, g)["auc"] - ref[("GBM_B+historia", t)]) < 1e-9, "el GBM+historia no reproduce T04"
        r = fila(NOMBRE, t, te, s, regla, n_train=len(tr), tasa_desierto=float(te.y.mean())); nuevas_roll.append(r)
        dif, (lo, hi) = E.diferencia_pareada_ic(te.y, g, s, te.codigoentidad, B=B)
        c_lo, c_hi = carga_ic(te.y, s, te.codigoentidad)
        detalle.append(dict(periodo=str(t), ventana_train=f"2019-{t - 1}", n_test=len(te), tasa_desierto=te.y.mean(),
                            auc_historia_sola=r["auc"], auc_lo=r["auc_lo"], auc_hi=r["auc_hi"],
                            carga10_historia_sola=r["carga10"], carga10_lo=c_lo, carga10_hi=c_hi, carga_azar=1 / te.y.mean(),
                            auc_gbm_historia=ref[("GBM_B+historia", t)], d_auc_gbm_menos_historia=dif, d_lo=lo, d_hi=hi,
                            pct_sin_historia=float(te.ent_tasa.isna().mean())))
        P.append(pd.DataFrame({"y": te.y.values, "g": g, "s": s, "ent": te.codigoentidad.values}))
        print(t, round(r["auc"], 4), "dif", round(dif, 4), flush=True)
    P = pd.concat(P, ignore_index=True)
    dif, (lo, hi) = E.diferencia_pareada_ic(P.y, P.g, P.s, P.ent, B=B)
    dif_r = pd.DataFrame([dict(comparacion=f"GBM_B+historia - {NOMBRE}", d_auc=dif, lo=lo, hi=hi, fecha=HOY, B=B)])
    detalle.append(dict(periodo="2021-2025 agrupado", d_auc_gbm_menos_historia=dif, d_lo=lo, d_hi=hi))
    # ---------------- prueba 2026, ventana B
    d6 = cargar("correcta", f"{INTERIM}/procesos_full_2026.parquet"); d6 = F.historia_entidad(d6.set_index("codigoconvocatoria")).reset_index()
    d6["mes_conv"] = d6.fecha_convocatoria.dt.to_period("M").astype(str)
    tr = d6[d6.cohorte.between(2019, 2025)]; te = d6[(d6.cohorte == 2026) & (d6.mes_conv <= "2026-09")].reset_index(drop=True)
    s = puntaje_historia(te, tr.y.mean()); g = gbm_historia(tr, te)
    auc_t19 = pd.read_csv(P6).set_index("experimento").auc["GBM+historia B"]
    assert abs(E.metricas(te.y, g)["auc"] - auc_t19) < 1e-9, "el GBM+historia no reproduce T19 B"
    r6 = fila6(f"{NOMBRE} B", "2026-01..2026-09", te, s, ventana_train="2019-2025")
    dif6, (lo6, hi6) = E.diferencia_pareada_ic(te.y, g, s, te.codigoentidad, B=B)
    c_lo, c_hi = carga_ic(te.y, s, te.codigoentidad)
    detalle.append(dict(periodo="2026-01..2026-09 (ventana B)", ventana_train="2019-2025", n_test=len(te), tasa_desierto=te.y.mean(),
                        auc_historia_sola=r6["auc"], auc_lo=r6["auc_lo"], auc_hi=r6["auc_hi"], carga10_historia_sola=r6["carga10"],
                        carga10_lo=c_lo, carga10_hi=c_hi, carga_azar=1 / te.y.mean(), auc_gbm_historia=auc_t19,
                        d_auc_gbm_menos_historia=dif6, d_lo=lo6, d_hi=hi6, pct_sin_historia=float(te.ent_tasa.isna().mean()),
                        prec10_historia_sola=r6["prec10"]))
    print("2026 B", round(r6["auc"], 4), "dif", round(dif6, 4), flush=True)
    # ---------------- escribir (solo añadir)
    anexar(ROLLING, pd.DataFrame(nuevas_roll).assign(fecha=HOY, B=B, semillas="determinista"))
    anexar(DIFS, dif_r)
    anexar(P6, pd.DataFrame([r6]).assign(fecha=HOY, B=B, semillas="determinista"))
    pd.DataFrame(detalle).assign(fecha=HOY, B=B, semillas_gbm=len(SEEDS),
                                 regla="orden por ent_tasa (t-1), empates por ent_n; sin historia = tasa global del train"
                                 ).to_csv(f"{RES}/linea_base_historia_{HOY}.csv", index=False)


if __name__ == "__main__":
    main()
