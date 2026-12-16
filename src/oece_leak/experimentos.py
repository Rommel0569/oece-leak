"""Control oficial + reconvocatorias (clave con y sin entidad, rezagos, placebo).
Uso: python -m oece_leak.experimentos   (B=300 remuestreos exploratorios por entidad)."""
from .rutas import RAW, INTERIM, RES
import datetime as dt
import numpy as np, pandas as pd
from . import features as F, models as M, evaluate as E

SPLITS = {"ref_2022-23": ((2019, 2020), (2022, 2023)), "nuevo_2024-25": ((2019, 2020, 2021, 2022, 2023), (2024, 2025))}
CAT = F.CAT + ["itemcubso"]
NUM = ["lm", "n_items", "mes"]            # lista de variables del control
HIST = ["ent_tasa", "ent_n"]
REZAGOS = [0, 30, 60, 90, 180, 365]      # 0 = solo diagnóstico (cota de fuga); 365 = ancla estricta
B = 300


def preparar():
    d = F.base(pd.read_parquet(f"{INTERIM}/procesos.parquet")).reset_index()
    d["itemcubso"] = d["itemcubso"].fillna("NA").astype(str)
    return d


def ajustar(x, trc, tec, num, seed=0):
    tr, te = x[x.cohorte.isin(trc)], x[x.cohorte.isin(tec)]
    m = M.GBM(num, cat=CAT, seed=seed, topk=200).fit(tr, tr.y)
    return te, m.predict_proba1(te), m.m_.n_iter_


def fila(nombre, split, te, s, ref=None, **extra):
    r = dict(experimento=nombre, split=split, n_test=len(te), **E.metricas(te.y, s))
    g = te.codigoentidad
    for k, (lo, hi) in E.bootstrap_ic(te.y, s, g, B=B).items():
        r[f"{k}_lo"], r[f"{k}_hi"] = lo, hi
    if ref is not None:
        dif, (lo, hi) = E.diferencia_pareada_ic(te.y, s, ref, g, B=B)
        r.update(d_auc=dif, d_auc_lo=lo, d_auc_hi=hi)
    r.update(extra); return r


def razon_mensual(d):
    """% de procesos con algún previo de la misma clave, por mes y clase, y razón desiertos/contratados."""
    out = []
    for por_ent, tag in [(True, "entidad+desc"), (False, "solo_desc")]:
        x = F.reconvocatoria(d, 90, por_entidad=por_ent)
        x = x[x.cohorte >= 2022].assign(mes_conv=lambda z: z.fecha_convocatoria.dt.to_period("M").astype(str), prev=lambda z: z.rc_n_prev > 0)
        t = x.groupby(["mes_conv", "y"]).prev.agg(["mean", "size"]).unstack()
        t.columns = [f"{a}_y{b}" for a, b in t.columns]
        t["razon"] = t["mean_y1"] / t["mean_y0"]; t["clave"] = tag; out.append(t.reset_index())
    r = pd.concat(out); r.to_csv(f"{RES}/razon_previo_por_mes_{dt.date.today().isoformat()}.csv", index=False); return r


def main():
    d = preparar(); d = F.historia_entidad(d.set_index("codigoconvocatoria")).reset_index()
    razon_mensual(d.copy()); filas = []
    for split, (trc, tec) in SPLITS.items():
        te, s_base, it = ajustar(d, trc, tec, NUM)
        filas.append(fila("A_base", split, te, s_base, n_iter=it)); print(split, "A_base", round(filas[-1]["auc"], 4), flush=True)
        te, s, it = ajustar(d, trc, tec, NUM + HIST)
        filas.append(fila("B_base+historia", split, te, s, s_base, n_iter=it)); print(split, "B", round(filas[-1]["auc"], 4), flush=True)
        for por_ent, tag in [(True, "entidad+desc"), (False, "solo_desc")]:
            for r in REZAGOS:
                x = F.reconvocatoria(d, r, por_entidad=por_ent)
                te, s, it = ajustar(x, trc, tec, NUM + F.RC)
                filas.append(fila(f"D_recon[{tag}]_rezago{r}" + ("_DIAGNOSTICO" if r == 0 else ""), split, te, s, s_base, clave=tag, rezago=r, diagnostico=(r == 0), n_iter=it))
                print(split, filas[-1]["experimento"], round(filas[-1]["auc"], 4), "dAUC", round(filas[-1]["d_auc"], 4), flush=True)
            # placebo: y barajada dentro de la clave, rezago 90
            for sd in (0, 1):
                x = F.reconvocatoria(d, 90, por_entidad=por_ent, y=F.y_barajada_en_clave(d, sd, por_ent))
                te, s, it = ajustar(x, trc, tec, NUM + F.RC)
                filas.append(fila(f"PLACEBO[{tag}]_seed{sd}", split, te, s, s_base, clave=tag, rezago=90, n_iter=it))
                print(split, filas[-1]["experimento"], round(filas[-1]["auc"], 4), "dAUC", round(filas[-1]["d_auc"], 4), flush=True)
    res = pd.DataFrame(filas).assign(fecha=dt.date.today().isoformat(), B=B)
    f = f"{RES}/reconvocatoria_{dt.date.today().isoformat()}.csv"; res.to_csv(f, index=False); print("guardado", f)
    print(res[["experimento", "split", "auc", "ap", "captura10", "carga10", "d_auc", "d_auc_lo", "d_auc_hi"]].round(4).to_string())


def placebo_global():
    """Descompone la ganancia: (i) solo EXISTENCIA de previos (rc_n_prev, rc_dias), (ii) solo RESULTADO previo
    (rc_n_des, rc_prev_des), (iii) PLACEBO LIMPIO: y barajada globalmente dentro de cada cohorte (rompe el vínculo
    resultado-previo sin conservar los totales por clave, que contienen la propia y del proceso)."""
    d = preparar(); d = F.historia_entidad(d.set_index("codigoconvocatoria")).reset_index(); filas = []
    rng = np.random.default_rng(0)
    yb = d.y.to_numpy().copy()
    for c, ix in d.groupby("cohorte").indices.items():
        yb[ix] = rng.permutation(yb[ix])
    for split, (trc, tec) in SPLITS.items():
        te, s_base, it = ajustar(d, trc, tec, NUM)
        x = F.reconvocatoria(d, 90)
        for nombre, xx, cols in [("existencia_sola_rezago90", x, ["rc_n_prev", "rc_dias"]),
                                 ("resultado_previo_solo_rezago90", x, ["rc_n_des", "rc_prev_des"]),
                                 ("PLACEBO_global_rezago90", F.reconvocatoria(d, 90, y=yb), F.RC)]:
            te, s, it = ajustar(xx, trc, tec, NUM + cols)
            filas.append(fila(nombre, split, te, s, s_base, n_iter=it)); print(split, nombre, round(filas[-1]["auc"], 4), "dAUC", round(filas[-1]["d_auc"], 4), flush=True)
    res = pd.DataFrame(filas).assign(fecha=dt.date.today().isoformat(), B=B)
    res.to_csv(f"{RES}/placebo_global_{dt.date.today().isoformat()}.csv", index=False)
    print(res[["experimento", "split", "auc", "ap", "captura10", "carga10", "d_auc", "d_auc_lo", "d_auc_hi"]].round(4).to_string())


if __name__ == "__main__":
    import sys
    placebo_global() if "placebo" in sys.argv[1:] else main()
