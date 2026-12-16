"""Punto 4: calibración (Brier, isotónica ajustada SOLO en validación), carga de revisión, SHAP por grupos y subgrupos.
Diseño principal: entrenar 2019-2023, probar 2024 y 2025. Diseño de calibración: entrenar 2019-2022, validar 2023, probar 2024-25.
Uso: OECE_B=1000 python -m oece_leak.pasos4 [calibracion|carga|shap|subgrupos|todo]"""
from .rutas import RAW, INTERIM, RES
import itertools, math, os, sys
sys.stdout.reconfigure(encoding="utf-8")  # consola Windows (cp1252) no imprime 'Δ'
import numpy as np, pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from . import features as F, models as M, evaluate as E
from .pasos3a5 import cargar, fila, NUM, CAT, HOY

SEEDS = (0, 1, 2)
HISTV = ["ent_tasa", "ent_n"]
B = int(os.environ.get("OECE_B", 300))


def preparar():
    d = cargar("correcta")
    return F.historia_entidad(d.set_index("codigoconvocatoria")).reset_index()


def gbm(d, trc, te, num, seeds=SEEDS):
    tr = d[d.cohorte.isin(trc)]
    ms = [M.GBM(num, cat=CAT, seed=s, topk=200).fit(tr, tr.y) for s in seeds]
    return ms, np.mean([m.predict_proba1(te) for m in ms], 0)


def jitter(s, seed=0):
    """Desempata scores idénticos al azar (la regla tiene pocos valores distintos) para que captura@k no dependa del orden."""
    return np.asarray(s) + np.random.default_rng(seed).random(len(s)) * 1e-9


def calibracion(d):
    num = NUM + HISTV
    val, tests = d[d.cohorte == 2023], {a: d[d.cohorte == a] for a in (2024, 2025)}
    ms, sv = gbm(d, (2019, 2020, 2021, 2022), val, num)
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(sv, val.y)   # ajustada solo en validación 2023
    base_rate = d[d.cohorte.between(2019, 2022)].y.mean(); filas, rel = [], []
    for a, te in list(tests.items()) + [("2024-25", pd.concat(tests.values()))]:
        s_raw = np.mean([m.predict_proba1(te) for m in ms], 0); s_iso = iso.predict(s_raw); y = te.y.values; g = te.codigoentidad.values
        for nombre, s in [("GBM_B crudo", s_raw), ("GBM_B isotónica (ajustada en val 2023)", s_iso), ("constante (tasa train 2019-22)", np.full(len(y), base_rate))]:
            lg = np.log(np.clip(s, 1e-6, 1 - 1e-6) / (1 - np.clip(s, 1e-6, 1 - 1e-6))).reshape(-1, 1)
            lr = LogisticRegression(C=1e6, max_iter=500).fit(lg, y) if np.ptp(s) > 0 else None
            q = pd.qcut(pd.Series(s).rank(method="first"), 10, labels=False); ece = float(np.mean([abs(y[q == k].mean() - s[q == k].mean()) * (q == k).mean() for k in range(10)]) * 10) if np.ptp(s) > 0 else np.nan
            ic = E.bootstrap_ic(y, s, g, B=B, fns={"brier": lambda yy, ss: brier_score_loss(yy, np.clip(ss, 0, 1))})["brier"]
            filas.append(dict(prueba=a, modelo=nombre, n=len(y), tasa_desierto=y.mean(), brier=brier_score_loss(y, np.clip(s, 0, 1)), brier_lo=ic[0], brier_hi=ic[1],
                              pendiente_calibracion=(lr.coef_[0, 0] if lr is not None else np.nan), intercepto=(lr.intercept_[0] if lr is not None else np.nan),
                              ece10=ece, prob_media=s.mean(), auc=roc_auc_score(y, jitter(s)) if np.ptp(s) > 0 else 0.5))
            if np.ptp(s) > 0:
                rel.append(pd.DataFrame({"prueba": a, "modelo": nombre, "decil": q, "p": s, "y": y}).groupby(["prueba", "modelo", "decil"]).agg(n=("y", "size"), prob_media=("p", "mean"), tasa_obs=("y", "mean")).reset_index())
        dif, (lo, hi) = E.diferencia_pareada_ic(y, s_iso, s_raw, g, B=B, fn=lambda yy, ss: brier_score_loss(yy, np.clip(ss, 0, 1)))
        filas.append(dict(prueba=a, modelo="Δ Brier isotónica − crudo (pareado)", brier=dif, brier_lo=lo, brier_hi=hi, n=len(y)))
        print("calibración", a, flush=True)
    pd.DataFrame(filas).assign(fecha=HOY, B=B).to_csv(f"{RES}/calibracion_{HOY}.csv", index=False)
    pd.concat(rel).to_csv(f"{RES}/calibracion_deciles_{HOY}.csv", index=False)
    print(pd.DataFrame(filas).round(4).to_string(), flush=True)


def principal(d):
    te = d[d.cohorte.isin((2024, 2025))].reset_index(drop=True); tr = d[d.cohorte.between(2019, 2023)]
    regla = M.ReglaTasa().fit(tr, tr.y).predict_proba1(te)
    msA, sA = gbm(d, tuple(range(2019, 2024)), te, NUM); msB, sB = gbm(d, tuple(range(2019, 2024)), te, NUM + HISTV)
    return te, tr, {"regla": jitter(regla), "GBM_A": sA, "GBM_B+historia": sB}, msB


def carga(d, te=None, P=None):
    if te is None: te, _, P, _ = principal(d)
    filas = []
    for k in (0.05, 0.10, 0.20):
        fns = {"captura": lambda y, s, k=k: E.captura_topk(y, s, k), "carga": lambda y, s, k=k: E.carga_revision(y, s, k)}
        for periodo, mask in [("2024-25", np.ones(len(te), bool)), ("2024", (te.cohorte == 2024).values), ("2025", (te.cohorte == 2025).values)]:
            sub = te[mask]; azar = 1 / sub.y.mean()
            for nombre, s in P.items():
                ic = E.bootstrap_ic(sub.y.values, s[mask], sub.codigoentidad.values, B=B, fns=fns)
                filas.append(dict(periodo=periodo, top=k, modelo=nombre, n=len(sub), tasa_desierto=sub.y.mean(), captura=fns["captura"](sub.y.values, s[mask]), captura_lo=ic["captura"][0], captura_hi=ic["captura"][1],
                                  carga=fns["carga"](sub.y.values, s[mask]), carga_lo=ic["carga"][0], carga_hi=ic["carga"][1], carga_azar=azar))
        print("carga top", k, flush=True)
    r = pd.DataFrame(filas).assign(fecha=HOY, B=B); r.to_csv(f"{RES}/carga_revision_{HOY}.csv", index=False); print(r.round(3).to_string(), flush=True)


GRUPOS = {"tipo de proceso/objeto/sistema": ["tipoprocesoseleccion", "objetocontractual", "sistema_contratacion"],
          "entidad y territorio": ["tipoentidad", "departamento_item"], "monto y n_items": ["lm", "n_items"],
          "mes": ["mes"], "CUBSO": ["itemcubso"], "historia de entidad": HISTV}


def shap_grupos(d, msB=None, N=800, NBG=40, seed=0):
    """Shapley exacto por GRUPOS (interventional): v(S) = prob. media con los grupos fuera de S sustituidos por filas de fondo."""
    if msB is None: _, _, _, msB = principal(d)
    rng = np.random.default_rng(seed); nombres = list(GRUPOS); n = len(nombres)
    tr = d[d.cohorte.between(2019, 2023)]; filas = []
    coaliciones = [frozenset(c) for r in range(n + 1) for c in itertools.combinations(range(n), r)]
    for a in (2024, 2025):
        te = d[d.cohorte == a]; xs = te.sample(N, random_state=seed).reset_index(drop=True); bg = tr.sample(NBG, random_state=seed).reset_index(drop=True)
        X = xs.loc[xs.index.repeat(NBG)].reset_index(drop=True); BG = pd.concat([bg] * N, ignore_index=True)
        for si, m in enumerate(msB):
            v = {}
            for S in coaliciones:
                Z = X.copy()
                for gi, g in enumerate(nombres):
                    if gi not in S:
                        for c in GRUPOS[g]: Z[c] = BG[c].values
                v[S] = m.predict_proba1(Z).reshape(N, NBG).mean(1)
            phi = np.zeros((N, n))
            for g in range(n):
                for S in coaliciones:
                    if g in S: continue
                    w = math.factorial(len(S)) * math.factorial(n - len(S) - 1) / math.factorial(n)
                    phi[:, g] += w * (v[S | {g}] - v[S])
            tot = np.abs(phi).mean(0)
            for gi, g in enumerate(nombres):
                filas.append(dict(anio=a, semilla=si, grupo=g, shap_medio_abs=tot[gi], share=tot[gi] / tot.sum()))
            print("shap", a, "semilla", si, flush=True)
    r = pd.DataFrame(filas); r.to_csv(f"{RES}/shap_grupos_{HOY}.csv", index=False)
    res = r.groupby(["anio", "grupo"]).agg(shap=("shap_medio_abs", "mean"), share=("share", "mean"), share_sd_semillas=("share", "std")).reset_index()
    print(res.round(4).to_string(), flush=True)
    piv = res.pivot(index="grupo", columns="anio", values="share"); print("estabilidad entre años (share 2024 vs 2025), corr Spearman:", round(piv.corr(method="spearman").iloc[0, 1], 3))


def subgrupos(d, te=None, P=None, minimo=2000):
    if te is None: te, _, P, _ = principal(d)
    filas = []
    for var in ("tipoentidad", "objetocontractual", "departamento_item"):
        for val, g in te.groupby(var):
            if len(g) < minimo or g.y.nunique() < 2: continue
            ix = g.index.values; fr = dict(variable=var, grupo=val, n=len(g), tasa_desierto=g.y.mean())
            for nombre in ("regla", "GBM_B+historia"):
                s = P[nombre][ix]; ic = E.bootstrap_ic(g.y.values, s, g.codigoentidad.values, B=B, fns={"auc": roc_auc_score, "cap10": E.captura_topk})
                fr.update({f"auc_{nombre}": roc_auc_score(g.y.values, s), f"auc_{nombre}_lo": ic["auc"][0], f"auc_{nombre}_hi": ic["auc"][1], f"cap10_{nombre}": E.captura_topk(g.y.values, s)})
            filas.append(fr)
    r = pd.DataFrame(filas).assign(fecha=HOY, B=B, periodo="2024-25"); r.to_csv(f"{RES}/subgrupos_{HOY}.csv", index=False); print(r.round(3).to_string(), flush=True)


def main(que):
    d = preparar()
    if que in ("calibracion", "todo"): calibracion(d)
    if que in ("carga", "shap", "subgrupos", "todo", "resto"):
        te, tr, P, msB = principal(d)
        if que in ("carga", "todo", "resto"): carga(d, te, P)
        if que in ("subgrupos", "todo", "resto"): subgrupos(d, te, P)
        if que in ("shap", "todo", "resto"): shap_grupos(d, msB)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "todo")
