"""Línea de comandos.
  oece-leak predecir --archivo CONVOCATORIAS_nuevas.xlsx [--modelo results/producto/modelo] [--salida ranking.csv]
  oece-leak entrenar-final [--raw data/raw] [--corte 2026-09-30] [--salida results/producto/modelo]
  oece-leak run ...   (corrida exploratoria antigua; las cifras de la tesis salen de scripts/reproducir.py)"""
import argparse, json, datetime as dt
from pathlib import Path
import pandas as pd

from . import io, labels, features, splits, models, evaluate, leakage_audit, calidad


def _rng(s):
    if not s:
        return ()
    a, _, b = s.partition("-")
    return tuple(range(int(a), int(b or a) + 1))


def run(raw, train, val, test, seed, out):
    out = Path(out); out.mkdir(exist_ok=True, parents=True)
    anios = range(2018, 2026)  # 2026: se agrega el próximo año (prueba fuera de tiempo)
    conv = io.leer_tabla(raw, "CONVOCATORIAS", anios)
    des = io.leer_tabla(raw, "DESIERTOS", anios)
    aud = leakage_audit.nombres_distintos(conv, des)
    d, n_parc = labels.etiquetar(conv, des)
    calidad.tabla_calidad(d).to_csv(out / "calidad_fechas.csv", index=False)
    calidad.verificar(d)  # falla si fin de semana o dias_prop negativo > 1 %
    d = features.historia_entidad(features.base(d))
    tr, va, te = splits.split_fijo(d, train, val, test)
    num = features.NUM_BASE + ["ent_tasa", "ent_n"]
    regla = models.ReglaTasa().fit(tr, tr.y)
    gbm = models.GBM(num, seed=seed).fit(tr, tr.y)
    logit = models.Logistica(features.NUM_BASE, seed=seed).fit(tr, tr.y)
    filas = []
    for nom, m in [("regla", regla), ("gbm", gbm), ("logistica", logit)]:
        s = m.predict_proba1(te)
        filas.append(dict(modelo=nom, **evaluate.metricas(te.y, s),
                          **{f"{k}_ic": v for k, v in evaluate.bootstrap_ic(te.y, s, te.codigoentidad).items()}))
    stamp = dt.date.today().isoformat()
    tag = f"tr{train[0]}-{train[-1]}_te{test[0]}-{test[-1]}"
    res = pd.DataFrame(filas).assign(semilla=seed, fecha=stamp, train=str(train), test=str(test),
                                     n_train=len(tr), n_test=len(te), parciales_excluidos=n_parc)
    res.to_csv(out / f"metricas_{tag}_seed{seed}_{stamp}.csv", index=False)
    (out / f"auditoria_nombres_{stamp}.json").write_text(json.dumps(aud, indent=1, ensure_ascii=False))
    print(res.to_string())


def cmd_predecir(a):
    from . import producto
    art, meta = producto.cargar(a.modelo)
    items = producto.leer_convocatorias(a.archivo)
    try:
        r, inf = producto.predecir(art, items)
    except (calidad.CalidadFechasError, producto.ColumnaFaltanteError) as e:
        print("ERROR:", e); raise SystemExit(2)
    salida = a.salida or (Path(a.archivo).with_suffix("").as_posix() + "_ranking.csv")
    r.to_csv(salida, index=False, encoding="utf-8")
    print(f"{inf['n_procesos']} procesos puntuados -> {salida}")
    print(f"Modelo con corte {meta['fecha_corte']}. Salida = RANKING de riesgo (puntaje y percentil), no probabilidad calibrada.")
    if inf["n_tipo_proceso_no_visto"]:
        print(f"AVISO: {inf['n_tipo_proceso_no_visto']} procesos ({inf['n_tipo_proceso_no_visto'] / max(inf['n_procesos'], 1):.1%}) "
              "tienen un tipo de proceso no visto en el entrenamiento; su puntaje es menos confiable.")
    return r


def cmd_entrenar_final(a):
    from . import producto
    anios = range(2018, int(a.corte[:4]) + 1)
    archivos = sorted(p for pre in ("CONVOCATORIAS", "DESIERTOS") for y in anios for p in Path(a.raw).glob(f"{pre}{y}*.*"))
    conv = io.leer_tabla(a.raw, "CONVOCATORIAS", anios); des = io.leer_tabla(a.raw, "DESIERTOS", anios)
    art, meta = producto.entrenar(conv, des, corte=a.corte)
    producto.guardar(art, meta, a.salida, archivos)
    print(f"Modelo final guardado en {a.salida} (n={meta['n_entrenamiento']}, corte {a.corte}). Sin métricas de prueba (ver T04/T19).")


def main():
    p = argparse.ArgumentParser(prog="oece-leak")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--raw", default="data/raw"); r.add_argument("--out", default="results")
    r.add_argument("--train", default="2019-2020", type=_rng)
    r.add_argument("--val", default="2021", type=_rng)
    r.add_argument("--test", default="2022-2023", type=_rng)
    r.add_argument("--seed", type=int, default=0)
    q = sub.add_parser("predecir", help="ranking de riesgo para un archivo de CONVOCATORIAS nuevas")
    q.add_argument("--archivo", required=True); q.add_argument("--modelo", default="results/producto/modelo")
    q.add_argument("--salida", default=None)
    e = sub.add_parser("entrenar-final", help="entrena el modelo final del producto")
    e.add_argument("--raw", default="data/raw"); e.add_argument("--corte", default="2026-09-30")
    e.add_argument("--salida", default="results/producto/modelo")
    a = p.parse_args()
    if a.cmd == "predecir":
        cmd_predecir(a)
    elif a.cmd == "entrenar-final":
        cmd_entrenar_final(a)
    else:
        run(a.raw, a.train, a.val, a.test, a.seed, a.out)


if __name__ == "__main__":
    main()
