"""Paso 3 (ablación de fugas, H1) y pasos 4-5 (rolling-origin 2021-2025, H2/H3).
Uso: python -m oece_leak.pasos3a5 ablacion | rolling   (B por variable de entorno OECE_B, por defecto 300)."""
from .rutas import RAW, INTERIM, RES
import datetime as dt, os, sys
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np, pandas as pd
from . import features as F, models as M, evaluate as E

B = int(os.environ.get("OECE_B", 300))  # se lee al importar
HOY = dt.date.today().isoformat()
CAT = F.CAT + ["itemcubso"]
NUM = ["lm", "n_items", "mes"]


def cargar(lectura="correcta", ruta=None):
    d = pd.read_parquet(ruta or f"{INTERIM}/procesos_full.parquet").reset_index()
    d["itemcubso"] = d["itemcubso"].fillna("NA").astype(str)
    if lectura == "dayfirst_simulado":
        # simula to_datetime(dayfirst=True) sobre fechas ISO de CONVOCATORIAS 2020-23 (contratados): día<=12 -> mes/día intercambiados
        for c in ("fecha_convocatoria", "fecha_bases", "fecha_presentacion"):
            f = d[c]; m = (d.y == 0) & d.cohorte.isin([2020, 2021, 2022, 2023]) & (f.dt.day <= 12)
            sw = pd.to_datetime(dict(year=f.dt.year, month=f.dt.day, day=f.dt.month), errors="coerce")
            d.loc[m, c] = sw[m]
    d = F.base(d)
    d["dias_bases"] = (d.fecha_bases - d.fecha_convocatoria).dt.days
    d["dias_prop"] = (d.fecha_presentacion - d.fecha_convocatoria).dt.days
    d["dow"] = d.fecha_convocatoria.dt.dayofweek
    d["bases_vacia"] = d.fecha_bases.isna().astype(int)
    d["prop_vacia"] = d.fecha_presentacion.isna().astype(int)
    d["tipocompra_presente"] = d.tipocompra.notna().astype(int)
    return d


def fit_pred(d, trc, tec, num, cat, seed=0, permitir_fuga=False, semillas=None):
    """semillas=(0,1,2): promedia las probabilidades de un GBM por semilla (reduce el ruido de la parada temprana)."""
    tr, te = d[d.cohorte.isin(trc)], d[d.cohorte.isin(tec)]
    ss = semillas or (seed,)
    return te, np.mean([M.GBM(num, cat=cat, seed=s_, topk=200, permitir_fuga=permitir_fuga).fit(tr, tr.y).predict_proba1(te) for s_ in ss], 0)


def fila(nombre, split, te, s, ref=None, **extra):
    r = dict(experimento=nombre, split=split, n_test=len(te), **E.metricas(te.y, s)); g = te.codigoentidad
    for k, (lo, hi) in E.bootstrap_ic(te.y, s, g, B=B).items():
        r[f"{k}_lo"], r[f"{k}_hi"] = lo, hi
    if ref is not None:
        dif, (lo, hi) = E.diferencia_pareada_ic(te.y, s, ref, g, B=B); r.update(d_auc=dif, d_auc_lo=lo, d_auc_hi=hi)
    r.update(extra); return r


def ablacion():
    filas = []
    sp = {"2022-23": ((2019, 2020), (2022, 2023)), "2024-25": ((2019, 2020, 2021, 2022, 2023), (2024, 2025))}
    variantes = [("A_limpia (control)", NUM, CAT), ("todas: +dias_bases +dias_prop +dow", NUM + ["dias_bases", "dias_prop", "dow"], CAT),
                 ("sin dias_bases/dias_prop (+dow)", NUM + ["dow"], CAT), ("+ fechas vacías (bases, prop)", NUM + ["bases_vacia", "prop_vacia"], CAT),
                 ("+ tipocompra presente", NUM + ["tipocompra_presente"], CAT),
                 ("solo monto y n_items", ["lm", "n_items"], []), ("solo categóricas", [], F.CAT)]
    for lectura in ("correcta", "dayfirst_simulado"):
        d = cargar(lectura)
        for split, (trc, tec) in sp.items():
            base_s = None
            for nombre, num, cat in variantes:
                if not num: # GBM exige alguna numérica: usar mes constante cuando solo categóricas
                    d["_c"] = 0.0; num = ["_c"]
                te, s = fit_pred(d, trc, tec, num, cat, permitir_fuga=True, semillas=(0, 1, 2))
                if base_s is None: base_s = s
                filas.append(fila(nombre, split, te, s, None if base_s is s else base_s, lectura=lectura))
                print(lectura, split, nombre, round(filas[-1]["auc"], 4), flush=True)
    res = pd.DataFrame(filas).assign(fecha=HOY, B=B, semillas=3); res.to_csv(f"{RES}/ablacion_fugas_{HOY}.csv", index=False)
    print(res[["lectura", "split", "experimento", "auc", "ap", "captura10", "carga10", "d_auc", "d_auc_lo", "d_auc_hi"]].round(4).to_string())


def rolling(semillas=(0, 1, 2)):
    d = cargar("correcta"); hist = F.historia_entidad(d.set_index("codigoconvocatoria")).reset_index()
    filas, preds = [], []
    for t in range(2021, 2026):
        trc = tuple(range(2019, t)); tec = (t,)
        tr, te = d[d.cohorte.isin(trc)], d[d.cohorte.isin(tec)]
        regla = M.ReglaTasa().fit(tr, tr.y).predict_proba1(te)
        logit = M.Logistica(NUM[:2] + ["mes"], cat=F.CAT).fit(tr, tr.y).predict_proba1(te)
        gA = np.mean([fit_pred(d, trc, tec, NUM, CAT, s)[1] for s in semillas], 0)
        trh, teh = hist[hist.cohorte.isin(trc)], hist[hist.cohorte.isin(tec)]
        gB = np.mean([M.GBM(NUM + ["ent_tasa", "ent_n"], cat=CAT, seed=s, topk=200).fit(trh, trh.y).predict_proba1(teh) for s in semillas], 0)
        for nombre, s in [("regla", regla), ("logistica", logit), ("GBM_A", gA), ("GBM_B+historia", gB)]:
            filas.append(fila(nombre, t, te, s, regla if nombre != "regla" else None, n_train=len(tr), tasa_desierto=float(te.y.mean())))
            preds.append(pd.DataFrame({"anio": t, "modelo": nombre, "y": te.y.values, "s": s, "ent": te.codigoentidad.values}))
            print(t, nombre, round(filas[-1]["auc"], 4), flush=True)
    res = pd.DataFrame(filas).assign(fecha=HOY, B=B, semillas=len(semillas)); res.to_csv(f"{RES}/rolling_{HOY}.csv", index=False)
    P = pd.concat(preds); w = P.pivot_table(index=["anio"], columns="modelo", values="s", aggfunc="size")
    # diferencias pareadas agrupadas (todos los años de prueba juntos) -> H2
    out = []
    for a, b in [("GBM_A", "regla"), ("GBM_B+historia", "regla"), ("GBM_A", "logistica"), ("GBM_B+historia", "GBM_A")]:
        pa, pb = P[P.modelo == a].reset_index(drop=True), P[P.modelo == b].reset_index(drop=True)
        dif, (lo, hi) = E.diferencia_pareada_ic(pa.y, pa.s, pb.s, pa.ent, B=B)
        out.append(dict(comparacion=f"{a} - {b}", d_auc=dif, lo=lo, hi=hi))
    pd.DataFrame(out).assign(fecha=HOY, B=B).to_csv(f"{RES}/rolling_diferencias_pareadas_{HOY}.csv", index=False)
    print(pd.DataFrame(out).round(4).to_string())
    for m in ("regla", "GBM_A"):
        a = res[res.experimento == m].set_index("split").auc; print(m, "AUC por año:", a.round(4).to_dict(), "| max abs(dAUC) entre anios consecutivos:", round(a.diff().abs().max(), 4))


if __name__ == "__main__":
    {"ablacion": ablacion, "rolling": rolling}[sys.argv[1]]()
