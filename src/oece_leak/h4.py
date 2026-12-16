"""Bloque H4: mejora del AUC con reglas fijadas ANTES de ver resultados (results/h4/PLAN_h4.md, versión 2).
Uso: OECE_B=1000 python -m oece_leak.h4 todo        (control de texto -> años 2022-24 -> decisión -> unión -> una sola prueba 2026)
     python -m oece_leak.h4 ventanas | prueba2026
La fase 2026 lee la decisión de results/h4/h4_decision.json y se niega a correr si su salida ya existe."""
from .rutas import INTERIM, RES
import datetime as dt, json, os, sys, time
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score
from . import features as F, models as M, evaluate as E, calidad, h4_features as HF
from .pasos3a5 import cargar, CAT, NUM

sys.stdout.reconfigure(encoding="utf-8")
OUT = f"{RES}/h4"; os.makedirs(OUT, exist_ok=True)
B = int(os.environ.get("OECE_B", 1000)); SEEDS = (0, 1, 2); HOY = dt.date.today().isoformat()
HIST = ["ent_tasa", "ent_n"]; BASE = NUM + HIST
CONTROL_HP = dict(learning_rate=0.06, max_depth=None, min_samples_leaf=20)
GRID = [dict(learning_rate=lr, max_depth=md, min_samples_leaf=ml) for lr in (0.06, 0.10) for md in (None, 6) for ml in (20, 100)]
ANIOS = {2022: tuple(range(2019, 2022)), 2023: tuple(range(2019, 2023)), 2024: tuple(range(2019, 2024)), 2025: tuple(range(2019, 2025))}
DECIDEN = (2022, 2023, 2024)            # 2025 solo descriptivo
LARGOS = (250, 300, 490); UMBRAL_PP = 0.10
DECISION = f"{OUT}/h4_decision.json"; PRUEBA = f"{OUT}/h4_prueba_2026.csv"
TIEMPOS = []


def prec(y, s, k=0.10):
    """Precisión en el 10 % superior del puntaje."""
    y, s = np.asarray(y), np.asarray(s); return y[np.argsort(-s)[: int(k * len(s))]].mean()


def _t(nombre, t0):
    TIEMPOS.append(dict(fase=nombre, segundos=round(time.time() - t0, 1))); print(f"  [{nombre}: {TIEMPOS[-1]['segundos']} s]", flush=True)


def preparar(ruta, anios_raw):
    d = cargar("correcta", ruta)
    calidad.verificar(d)
    d = F.historia_entidad(d.set_index("codigoconvocatoria")).reset_index()
    return HF.agregar(d, HF.tabla_convocatorias(anios_raw))


# ---------------------------------------------------------------- control previo de la candidata C (sin modelos)
def control_texto(d):
    filas = []
    for a, g in d[d.cohorte.between(2019, 2025)].groupby("cohorte"):
        for col in ("descripcion_proceso", "descripcion_item"):
            L = g[col].fillna("").astype(str).str.len()
            r = dict(cohorte=a, columna=col)
            for clase, m in (("desierto", g.y == 1), ("contratado", g.y == 0)):
                q = L[m].quantile([0.1, 0.5, 0.9])
                r.update({f"n_{clase}": int(m.sum()), f"p10_{clase}": q[0.1], f"p50_{clase}": q[0.5], f"p90_{clase}": q[0.9], f"max_{clase}": L[m].max()})
                for n in LARGOS:
                    r[f"frac{n}_{clase}"] = (L[m] == n).mean()
            for n in LARGOS:
                r[f"dif_pp_{n}"] = abs(r[f"frac{n}_desierto"] - r[f"frac{n}_contratado"])
            r["supera_10pp"] = any(r[f"dif_pp_{n}"] > UMBRAL_PP for n in LARGOS)
            filas.append(r)
    t = pd.DataFrame(filas).assign(fecha=HOY); t.to_csv(f"{OUT}/h4_control_texto_C_{HOY}.csv", index=False)
    return bool(t.supera_10pp.any())


# ---------------------------------------------------------------- modelos
def con_texto(tr, te):
    tr, te = tr.copy(), te.copy()
    tr["txt_score"], te["txt_score"] = HF.puntaje_texto(tr.descripcion_item, tr.y, tr.codigoentidad, te.descripcion_item)
    return tr, te


def gbm(tr, te, num, hp):
    F.asegurar_sin_fuga(num)
    return np.mean([M.GBM(num, cat=CAT, seed=s, topk=200, **hp).fit(tr, tr.y).predict_proba1(te) for s in SEEDS], 0)


def grilla_E(d):
    t0 = time.time(); tr, va = d[d.cohorte.isin((2019, 2020))], d[d.cohorte == 2021]; filas = []
    for hp in GRID:
        filas.append(dict(**{k: ("None" if v is None else v) for k, v in hp.items()}, auc_val_2021=roc_auc_score(va.y, gbm(tr, va, BASE, hp)),
                          es_control=hp == CONTROL_HP))
    g = pd.DataFrame(filas).assign(train="2019-2020", validacion="2021", semillas=len(SEEDS), fecha=HOY)
    g.to_csv(f"{OUT}/h4_grilla_E_{HOY}.csv", index=False); _t("grilla E (validación interna 2021)", t0)
    return GRID[int(g.auc_val_2021.values.argmax())]


def config(cands, hpE):
    """Variables e hiperparámetros de la línea base + un conjunto de candidatas."""
    num = BASE + [v for k in cands if k in HF.VARS for v in HF.VARS[k]]
    return num, (hpE if "E" in cands else CONTROL_HP)


def evaluar(d, confs):
    """confs: nombre -> (num, hp). Devuelve {año: (te, {nombre: puntaje})}."""
    R = {}
    for a, trc in ANIOS.items():
        t0 = time.time(); tr, te = d[d.cohorte.isin(trc)], d[d.cohorte == a]
        if any("txt_score" in num for num, _ in confs.values()):
            tr, te = con_texto(tr, te)
        R[a] = (te, {k: gbm(tr, te, num, hp) for k, (num, hp) in confs.items()})
        _t(f"{len(confs)} modelos, prueba {a} (train {trc[0]}-{trc[-1]})", t0)
    return R


def comparar(R, nombres, ref):
    filas = []
    for a, (te, P) in R.items():
        y, g = te.y.values, te.codigoentidad.values
        for k in nombres:
            dif, (lo, hi) = E.diferencia_pareada_ic(y, P[k], P[ref], g, B=B)
            filas.append(dict(candidata=k, referencia=ref, anio=a, decide=a in DECIDEN, n_test=len(te), tasa_desierto=y.mean(),
                              auc_ref=roc_auc_score(y, P[ref]), auc_cand=roc_auc_score(y, P[k]), d_auc=dif, d_auc_lo=lo, d_auc_hi=hi,
                              ic_sobre_0=lo > 0, prec10_ref=prec(y, P[ref]), prec10_cand=prec(y, P[k]), d_prec10=prec(y, P[k]) - prec(y, P[ref])))
            print(f"  {k} vs {ref} {a}: dAUC {dif:+.4f} [{lo:+.4f}, {hi:+.4f}]  dPrec10 {filas[-1]['d_prec10']:+.4f}", flush=True)
    return pd.DataFrame(filas)


def decidir(t):
    """IC95 > 0 en los 3 años que deciden y la precisión top-10 % no baja en 2 o más de ellos."""
    out = {}
    for k, g in t[t.decide].groupby("candidata"):
        ic3 = bool(g.ic_sobre_0.all()); baja = int((g.d_prec10 < 0).sum())
        out[k] = dict(ic_sobre_0_en_3=ic3, anios_prec10_baja=baja, adoptada=ic3 and baja < 2,
                      motivo=("adoptada" if ic3 and baja < 2 else "IC95 no > 0 en los 3 años" if not ic3 else "sube AUC pero baja prec. top-10 % en >= 2 años"),
                      d_auc_medio_2022_24=float(g.d_auc.mean()))
    return out


def ventanas():
    t_ini = time.time(); t0 = time.time()
    d = preparar(f"{INTERIM}/procesos_full.parquet", range(2018, 2026)); _t("preparar datos 2018-2025", t0)
    c_descartada = control_texto(d)
    print("control de texto C:", "DESCARTADA (diferencia > 10 pp)" if c_descartada else "pasa", flush=True)
    hpE = grilla_E(d)
    cands = [k for k in ("A", "B", "C", "D") if not (k == "C" and c_descartada)] + ["E"]
    confs = {"linea_base": config([], hpE), **{k: config([k], hpE) for k in cands}}
    R = evaluar(d, confs)
    t0 = time.time(); t = comparar(R, cands, "linea_base"); _t("bootstrap candidatas", t0)
    dec = decidir(t)
    if hpE == CONTROL_HP:
        dec["E"].update(adoptada=False, motivo="la grilla eligió la configuración del control (E = línea base)")
    t["adoptada"] = t.candidata.map(lambda k: dec[k]["adoptada"]); t["motivo"] = t.candidata.map(lambda k: dec[k]["motivo"])
    t.assign(hiperparametros_E=json.dumps(hpE), fecha=HOY, B=B, semillas=len(SEEDS)).to_csv(f"{OUT}/h4_delta_auc_por_anio_{HOY}.csv", index=False)
    adoptadas = [k for k in cands if dec[k]["adoptada"]]
    n_conf = len(cands)
    final, union_info = adoptadas, None
    if len(adoptadas) >= 2:   # paso obligatorio antes de 2026: la unión frente a la línea base y frente a la mejor individual
        mejor = max(adoptadas, key=lambda k: dec[k]["d_auc_medio_2022_24"])
        Ru = evaluar(d, {"union": config(adoptadas, hpE)})
        for a in R:
            R[a][1]["union"] = Ru[a][1]["union"]
        tu = pd.concat([comparar(R, ["union"], "linea_base"), comparar(R, ["union"], mejor)])
        gana = bool(tu[(tu.referencia == mejor) & tu.decide].ic_sobre_0.all())
        final = adoptadas if gana else [mejor]
        union_info = dict(mejor_individual=mejor, union_supera_a_mejor=gana)
        tu.assign(mejor_individual=mejor, se_queda=("union" if gana else mejor), fecha=HOY, B=B, semillas=len(SEEDS)).to_csv(f"{OUT}/h4_union_{HOY}.csv", index=False)
        n_conf += 1
    num, hp = config(final, hpE)
    json.dump(dict(adoptadas=adoptadas, configuracion_final=final or ["linea_base"], variables_finales=num, hiperparametros_finales=hp,
                   hiperparametros_E_elegidos=hpE, candidata_C_descartada_por_control=c_descartada, union=union_info,
                   decision_por_candidata=dec, configuraciones_probadas=n_conf,
                   regla="IC95 inferior > 0 en 2022, 2023 y 2024 y prec. top-10 % no baja en >= 2 de esos años; 2025 descriptivo",
                   nota="las tres pruebas comparten años de entrenamiento: no son independientes", B=B, semillas=list(SEEDS), fecha=HOY),
              open(DECISION, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    _t("fase de decisión (total)", t_ini)
    print("ADOPTADAS:", adoptadas or "ninguna", "| FINAL:", final or "linea_base", flush=True)


def prueba2026():
    if os.path.exists(PRUEBA):
        raise SystemExit(f"La prueba 2026 ya se hizo ({PRUEBA}); no se repite.")
    dec = json.load(open(DECISION, encoding="utf-8"))
    t_ini = time.time()
    d = preparar(f"{INTERIM}/procesos_full_2026.parquet", range(2018, 2027))
    d["mes_conv"] = d.fecha_convocatoria.dt.to_period("M").astype(str)
    tr = d[d.cohorte.between(2019, 2025)]; te = d[(d.cohorte == 2026) & (d.mes_conv <= "2026-09")]
    num, hp = dec["variables_finales"], dec["hiperparametros_finales"]
    if "txt_score" in num:
        tr, te = con_texto(tr, te)
    te = te.reset_index(drop=True)
    BASEK = "linea_base (T19 B recalculado)"
    P = {BASEK: gbm(tr, te, BASE, CONTROL_HP)}
    if num != BASE or hp != CONTROL_HP:
        P["final H4"] = gbm(tr, te, num, hp)
    filas = []
    for k, s in P.items():
        ic = E.bootstrap_ic(te.y.values, s, te.codigoentidad.values, B=B,
                            fns={"auc": roc_auc_score, "ap": average_precision_score, "prec10": prec, "carga10": E.carga_revision})
        m = E.metricas(te.y, s)
        r = dict(modelo=k, periodo="2026-01..2026-09", n_test=len(te), tasa_desierto=te.y.mean(), auc=m["auc"], auc_lo=ic["auc"][0], auc_hi=ic["auc"][1],
                 ap=m["ap"], ap_lo=ic["ap"][0], ap_hi=ic["ap"][1], prec10=prec(te.y, s), prec10_lo=ic["prec10"][0], prec10_hi=ic["prec10"][1],
                 carga10=m["carga10"], carga10_lo=ic["carga10"][0], carga10_hi=ic["carga10"][1], carga_azar=1 / te.y.mean(),
                 variables=" + ".join(num if k == "final H4" else BASE), hiperparametros=json.dumps(hp if k == "final H4" else CONTROL_HP))
        if k == "final H4":
            dif, (lo, hi) = E.diferencia_pareada_ic(te.y.values, s, P[BASEK], te.codigoentidad.values, B=B)
            r.update(d_auc_vs_base=dif, d_auc_lo=lo, d_auc_hi=hi)
        filas.append(r); print(" ", k, round(r["auc"], 4), flush=True)
    out = pd.DataFrame(filas).assign(referencia_T19B=0.6748, configuracion_final=", ".join(dec["configuracion_final"]), fecha=HOY, B=B, semillas=len(SEEDS))
    out.to_csv(PRUEBA, index=False); _t("prueba 2026 (total)", t_ini)


def guardar_tiempos():
    p = f"{OUT}/h4_tiempos_{HOY}.csv"
    pd.DataFrame(TIEMPOS).to_csv(p, mode="a", header=not os.path.exists(p), index=False)


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "todo"
    try:
        if modo in ("ventanas", "todo"):
            ventanas()
        if modo in ("prueba2026", "todo"):
            prueba2026()
    finally:
        guardar_tiempos()
