"""Punto 6: prueba FUERA DE TIEMPO 2026 (modelo ya fijado; sin variables nuevas).
Hipótesis fijadas ANTES de ver resultados: AUC(B) >= 0.66 y AUC(B) - AUC(A) >= 0.03 en ene-sep 2026.
  Modelo A = GBM entrenado 2019-2024; Modelo B = GBM entrenado 2019-2025 (incluye meses posteriores al 22-abr-2025).
  Modelo principal para la hipótesis: GBM control oficial + historia de entidad (mejor modelo de la tanda anterior).
  GBM sin historia se reporta aparte como secundario. Regla y logística = líneas base (mismas dos ventanas).
Corte de prueba: hasta septiembre de 2026 (octubre-noviembre con etiquetas sin madurar; ver AUC/tasa mensual).
Uso: OECE_B=1000 python -m oece_leak.punto6"""
from .rutas import RAW, INTERIM, RES
import os, sys, datetime as dt
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
from . import features as F, models as M, evaluate as E, calidad
from .pasos3a5 import cargar, fila, NUM, CAT
sys.stdout.reconfigure(encoding="utf-8")

RUTA = f"{INTERIM}/procesos_full_2026.parquet"
B = int(os.environ.get("OECE_B", 300)); SEEDS = (0, 1, 2); HOY = dt.date.today().isoformat()
HIST = ["ent_tasa", "ent_n"]; T = "tipoprocesoseleccion"; CORTE = "2026-09"


def precision_top(y, s, k=0.10):
    y, s = np.asarray(y), np.asarray(s); o = np.argsort(-s)[: int(k * len(s))]; return y[o].mean()


def entrenar(d, mtr, num):
    tr = d[mtr]
    return [M.GBM(num, cat=CAT, seed=s, topk=200).fit(tr, tr.y) for s in SEEDS]


def pred(ms, te):
    return np.mean([m.predict_proba1(te) for m in ms], 0)


def jit(s):
    return np.asarray(s) + np.random.default_rng(0).random(len(s)) * 1e-9


def fila6(nombre, periodo, te, s, ref=None, **extra):
    r = fila(nombre, periodo, te, s, ref, **extra)
    ic = E.bootstrap_ic(te.y.values, s, te.codigoentidad.values, B=B, fns={"prec10": precision_top})["prec10"]
    r.update(prec10=precision_top(te.y.values, s), prec10_lo=ic[0], prec10_hi=ic[1], tasa_desierto=float(te.y.mean()))
    return r


def main():
    d = cargar("correcta", RUTA); d = F.historia_entidad(d.set_index("codigoconvocatoria")).reset_index()
    d["mes_conv"] = d.fecha_convocatoria.dt.to_period("M").astype(str)
    # datos y calidad
    d.groupby("cohorte").y.agg(n="size", tasa_desierto="mean").reset_index().to_csv(f"{RES}/punto6_tasas_por_cohorte_{HOY}.csv", index=False)
    q = calidad.verificar(d); q.to_csv(f"{RES}/calidad_fechas_2018_2026_{HOY}.csv", index=False)
    print("calidad de fechas OK; máximos:", q.drop(columns=["cohorte", "y", "n"]).max().round(4).to_dict(), flush=True)
    # tipos de proceso no vistos
    t26 = d[d.cohorte == 2026]
    v1924, v1925 = set(d[d.cohorte.between(2019, 2024)][T]), set(d[d.cohorte.between(2019, 2025)][T])
    tipos = pd.DataFrame([dict(referencia="no visto en 2019-2025", pct=(~t26[T].isin(v1925)).mean(), n=int((~t26[T].isin(v1925)).sum())),
                          dict(referencia="no visto en 2019-2024", pct=(~t26[T].isin(v1924)).mean(), n=int((~t26[T].isin(v1924)).sum())),
                          dict(referencia="total 2026", pct=1.0, n=len(t26))])
    tipos.to_csv(f"{RES}/punto6_tipos_no_vistos_{HOY}.csv", index=False); print(tipos.round(4).to_string(index=False), flush=True)
    t26.groupby(T).agg(n=("y", "size"), tasa=("y", "mean"), visto_2019_2024=(T, lambda s: s.iloc[0] in v1924)).sort_values("n", ascending=False).to_csv(f"{RES}/punto6_tipos_2026_{HOY}.csv")
    # modelos
    mA, mB = d.cohorte.between(2019, 2024), d.cohorte.between(2019, 2025)
    te_all = d[d.cohorte == 2026].reset_index(drop=True)
    P = {}
    for ventana, m in (("A", mA), ("B", mB)):
        tr = d[m]
        P[f"GBM+historia {ventana}"] = pred(entrenar(d, m, NUM + HIST), te_all)
        P[f"GBM sin historia {ventana}"] = pred(entrenar(d, m, NUM), te_all)
        P[f"regla {ventana}"] = jit(M.ReglaTasa().fit(tr, tr.y).predict_proba1(te_all))
        P[f"logistica {ventana}"] = M.Logistica(NUM, cat=F.CAT).fit(tr, tr.y).predict_proba1(te_all)
        print("entrenado", ventana, flush=True)
    # AUC mensual ene-nov 2026 (justifica el corte)
    men = []
    for mes, g in te_all.groupby("mes_conv"):
        ix = g.index.values; r = dict(mes=mes, n=len(g), tasa_desierto=g.y.mean(), pct_tipo_no_visto_2019_2025=(~g[T].isin(v1925)).mean())
        for k in ("GBM+historia A", "GBM+historia B", "regla B"):
            r[f"auc {k}"] = roc_auc_score(g.y, P[k][ix]) if g.y.nunique() == 2 else np.nan
        men.append(r)
    men = pd.DataFrame(men); men.to_csv(f"{RES}/punto6_auc_mensual_2026_{HOY}.csv", index=False); print(men.round(3).to_string(index=False), flush=True)
    # prueba principal ene-sep 2026
    mk = (te_all.mes_conv <= CORTE).values; te = te_all[mk].reset_index(drop=True); filas = []
    for k, s in P.items():
        ref = P[k.replace(" B", " A")][mk] if k.endswith(" B") else None
        filas.append(fila6(k, f"2026-01..{CORTE}", te, s[mk], ref, ventana_train="2019-2024" if k.endswith(" A") else "2019-2025"))
        print(k, round(filas[-1]["auc"], 4), flush=True)
    res = pd.DataFrame(filas).assign(fecha=HOY, B=B, semillas=len(SEEDS)); res.to_csv(f"{RES}/punto6_prueba_2026_{HOY}.csv", index=False)
    # hipótesis
    b = res.set_index("experimento").loc["GBM+historia B"]
    hip = pd.DataFrame([dict(hipotesis="AUC(B) >= 0.66", estimacion=b.auc, ic_lo=b.auc_lo, ic_hi=b.auc_hi, cumple_puntual=b.auc >= 0.66, cumple_ic=b.auc_lo >= 0.66),
                        dict(hipotesis="AUC(B) - AUC(A) >= 0.03", estimacion=b.d_auc, ic_lo=b.d_auc_lo, ic_hi=b.d_auc_hi, cumple_puntual=b.d_auc >= 0.03, cumple_ic=b.d_auc_lo >= 0.03)])
    hip.assign(modelo="GBM+historia", periodo=f"2026-01..{CORTE}", B=B).to_csv(f"{RES}/punto6_hipotesis_{HOY}.csv", index=False); print(hip.round(4).to_string(index=False), flush=True)
    # sensibilidad: AUC 2025 del modelo A con y sin abril de 2025
    t25 = d[d.cohorte == 2025].reset_index(drop=True); sen = []
    msA = {"GBM+historia A": entrenar(d, mA, NUM + HIST), "GBM sin historia A": entrenar(d, mA, NUM)}
    trA = d[mA]
    s25 = {k: pred(v, t25) for k, v in msA.items()}
    s25["regla A"] = jit(M.ReglaTasa().fit(trA, trA.y).predict_proba1(t25)); s25["logistica A"] = M.Logistica(NUM, cat=F.CAT).fit(trA, trA.y).predict_proba1(t25)
    for k, s in s25.items():
        for nombre, mm in (("2025 completo", np.ones(len(t25), bool)), ("2025 sin abril", (t25.mes_conv != "2025-04").values)):
            sen.append(fila6(k, nombre, t25[mm].reset_index(drop=True), s[mm]))
    pd.DataFrame(sen).assign(fecha=HOY, B=B, semillas=len(SEEDS)).to_csv(f"{RES}/punto6_sensibilidad_abril2025_{HOY}.csv", index=False)
    print(pd.DataFrame(sen)[["experimento", "split", "n_test", "auc", "auc_lo", "auc_hi"]].round(4).to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
