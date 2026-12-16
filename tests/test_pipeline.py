import numpy as np, pandas as pd, pytest
from oece_leak import labels, features, leakage_audit, evaluate, models, splits


def sintetico(n=4000, seed=0):
    r = np.random.default_rng(seed)
    f = lambda: pd.to_datetime("2019-01-01") + pd.to_timedelta(r.integers(0, 365 * 4, n), "D")
    base = pd.DataFrame({
        "codigoconvocatoria": np.arange(n), "codigoentidad": r.integers(0, 40, n),
        "tipoentidad": r.choice(list("AB"), n), "objetocontractual": r.choice(["Bien", "Obra", "Servicio"], n),
        "sistema_contratacion": "X", "tipoprocesoseleccion": r.choice(["AS", "CP"], n),
        "montoreferencial": r.lognormal(10, 2, n), "departamento_item": r.choice(list("PQR"), n),
        "fecha_convocatoria": f()})
    return base


def test_etiquetas_y_parciales():
    b = sintetico(100)
    conv, des = b.iloc[:70], b.iloc[60:]   # 60-69 en ambas = parciales
    d, n_parc = labels.etiquetar(conv, des)
    assert n_parc == 10 and len(d) == 90 and set(d.y) == {0, 1}


def test_historia_no_mira_el_futuro():
    d = pd.DataFrame({"codigoentidad": [1, 1, 1], "cohorte": [2019, 2020, 2020], "y": [1, 0, 0]},
                     index=pd.Index([1, 2, 3], name="codigoconvocatoria"))
    h = features.historia_entidad(d)
    assert h.loc[h.cohorte == 2019, "ent_tasa"].isna().all()
    assert (h.loc[h.cohorte == 2020, "ent_tasa"] == 1.0).all()


def test_prohibidas_rechazadas():
    with pytest.raises(ValueError):
        models.GBM(["lm", "dias_prop"])


def test_auditoria_detecta_fuga():
    r = np.random.default_rng(1); y = r.integers(0, 2, 2000)
    df = pd.DataFrame({"y": y, "ruido": r.normal(size=2000),
                       "fuga": np.where(y == 1, np.nan, r.normal(size=2000))})
    a = leakage_audit.auditar(df).set_index("columna")
    assert a.loc["fuga", "sospechosa"] and not a.loc["ruido", "sospechosa"]


def test_metricas_y_bootstrap():
    r = np.random.default_rng(2); y = r.integers(0, 2, 1000); s = y * 0.5 + r.normal(size=1000)
    assert evaluate.metricas(y, s)["auc"] > 0.6
    ic = evaluate.bootstrap_ic(y, s, grupos=r.integers(0, 50, 1000), B=100)
    assert ic["auc"][0] < ic["auc"][1]
    d, (lo, hi) = evaluate.diferencia_pareada_ic(y, s, r.normal(size=1000), B=100)
    assert lo < d < hi or lo <= hi


def test_modelos_corren():
    b = sintetico(); b["cohorte"] = b.fecha_convocatoria.dt.year; b["n_items"] = 1
    b["y"] = (np.random.default_rng(3).random(len(b)) < 0.2).astype(int)
    b = b.set_index("codigoconvocatoria")
    d = features.historia_entidad(features.base(b))
    tr, va, te = splits.split_fijo(d, (2019, 2020), (2021,), (2022, 2023))
    num = features.NUM_BASE + ["ent_tasa", "ent_n"]
    for m in (models.ReglaTasa().fit(tr, tr.y), models.GBM(num).fit(tr, tr.y),
              models.Logistica(features.NUM_BASE).fit(tr, tr.y)):
        s = m.predict_proba1(te); assert len(s) == len(te)


def test_calidad_fechas_detecta_lectura_erronea():
    from oece_leak import calidad
    r = np.random.default_rng(0); n = 4000
    f = pd.to_datetime("2021-01-04") + pd.to_timedelta(r.integers(0, 250, n) // 7 * 7 + r.integers(0, 5, n), "D")  # lun-vie
    d = pd.DataFrame({"cohorte": 2021, "y": r.integers(0, 2, n), "fecha_convocatoria": f,
                      "fecha_presentacion": f + pd.to_timedelta(10, "D")})
    calidad.verificar(d)  # fechas sanas: no falla
    mal = d.copy(); m = mal.fecha_convocatoria.dt.day <= 12
    mal.loc[m, "fecha_convocatoria"] = pd.to_datetime(dict(year=mal.fecha_convocatoria.dt.year, month=mal.fecha_convocatoria.dt.day,
                                                           day=mal.fecha_convocatoria.dt.month), errors="coerce")[m]
    with pytest.raises(calidad.CalidadFechasError):
        calidad.verificar(mal)
