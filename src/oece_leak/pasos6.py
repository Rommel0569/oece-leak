"""Punto 1-2: H3 (2025 con tipos de proceso vistos vs nuevos) y variante con reentrenamiento.
Uso: OECE_B=1000 python -m oece_leak.pasos6 h3"""
from .rutas import RAW, INTERIM, RES
import os, sys, datetime as dt
import numpy as np, pandas as pd
from . import features as F, models as M, evaluate as E
from .pasos3a5 import cargar, fila, NUM, CAT, HOY

SEEDS = (0, 1, 2)
T = "tipoprocesoseleccion"


def preds(d, mtr, mte, seeds=SEEDS):
    tr, te = d[mtr], d[mte]
    out = {"regla": M.ReglaTasa().fit(tr, tr.y).predict_proba1(te),
           "logistica": M.Logistica(NUM, cat=F.CAT).fit(tr, tr.y).predict_proba1(te),
           "GBM_A": np.mean([M.GBM(NUM, cat=CAT, seed=s, topk=200).fit(tr, tr.y).predict_proba1(te) for s in seeds], 0)}
    return te, out


def h3():
    d = cargar("correcta"); filas = []
    vistos = set(d[d.cohorte.between(2019, 2024)][T])
    d["tipo_nuevo"] = ~d[T].isin(vistos)
    # share mensual de tipos nuevos (2024-2025)
    m = d[d.cohorte >= 2024].assign(mes_conv=lambda z: z.fecha_convocatoria.dt.to_period("M").astype(str))
    sh = m.groupby("mes_conv").agg(n=("y", "size"), share_tipo_nuevo=("tipo_nuevo", "mean"), tasa_desierto=("y", "mean"))
    sh.to_csv(f"{RES}/h3_share_tipos_nuevos_mensual_{HOY}.csv"); print(sh.round(3).to_string(), flush=True)
    top = d[d.cohorte == 2025].groupby([T, "tipo_nuevo"]).agg(n=("y", "size"), tasa=("y", "mean")).sort_values("n", ascending=False)
    top.to_csv(f"{RES}/h3_tipos_2025_{HOY}.csv"); print(top.round(3).head(12).to_string(), flush=True)
    # AUC 2025: todo, tipos vistos, tipos nuevos
    te, P = preds(d, d.cohorte.between(2019, 2024), d.cohorte == 2025)
    for modelo, s in P.items():
        for grupo, mask in [("todos 2025", np.ones(len(te), bool)), ("tipo visto 2019-24", ~te.tipo_nuevo.values), ("tipo nuevo", te.tipo_nuevo.values)]:
            sub = te[mask]; fr = fila(modelo, grupo, sub, s[mask], None, tasa_desierto=float(sub.y.mean()))
            filas.append(fr); print(modelo, grupo, len(sub), round(fr["auc"], 4), flush=True)
    pd.DataFrame(filas).assign(fecha=HOY, B=E_B()).to_csv(f"{RES}/h3_2025_vistos_vs_nuevos_{HOY}.csv", index=False)
    # AUC mensual 2025 del GBM
    mm = []
    for mes, g in te.assign(mes_conv=te.fecha_convocatoria.dt.to_period("M").astype(str), s=P["GBM_A"], sr=P["regla"]).groupby("mes_conv"):
        mm.append(dict(mes=mes, n=len(g), share_nuevo=g.tipo_nuevo.mean(), auc_gbm=E.metricas(g.y, g.s)["auc"], auc_regla=E.metricas(g.y, g.sr)["auc"]))
    pd.DataFrame(mm).to_csv(f"{RES}/h3_auc_mensual_2025_{HOY}.csv", index=False); print(pd.DataFrame(mm).round(3).to_string(), flush=True)
    # variante exploratoria: reentrenar con 2025 previo al cambio, probar en meses posteriores
    corte = sh[(sh.index >= "2025-01") & (sh.share_tipo_nuevo >= 0.10)].index[0]
    cp = pd.Period(corte)
    mes = d.fecha_convocatoria.dt.to_period("M")
    mte = (d.cohorte == 2025) & (mes >= cp)
    print("mes de corte (primer mes 2025 con >=10 % de tipos nuevos):", corte, flush=True)
    filas2 = []
    te, Pa = preds(d, d.cohorte.between(2019, 2024), mte)
    _, Pb = preds(d, d.cohorte.between(2019, 2024) | ((d.cohorte == 2025) & (mes < cp)), mte)
    for modelo in Pa:
        filas2.append(fila(modelo + " | base (train 2019-24)", f"prueba {corte}..2025-12", te, Pa[modelo], None, n_train=int(d.cohorte.between(2019, 2024).sum())))
        filas2.append(fila(modelo + " | reentrenado (+2025 previo al cambio)", f"prueba {corte}..2025-12", te, Pb[modelo], Pa[modelo],
                           n_train=int((d.cohorte.between(2019, 2024) | ((d.cohorte == 2025) & (mes < cp))).sum())))
        print(modelo, "base", round(filas2[-2]["auc"], 4), "reentrenado", round(filas2[-1]["auc"], 4), flush=True)
    pd.DataFrame(filas2).assign(fecha=HOY, B=E_B(), mes_corte=corte).to_csv(f"{RES}/h3_variante_reentrenamiento_{HOY}.csv", index=False)


def E_B():
    return int(os.environ.get("OECE_B", 300))


if __name__ == "__main__":
    {"h3": h3}[sys.argv[1]]()
