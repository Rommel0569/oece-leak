"""H4: toda variable nueva usa solo información anterior a fecha_convocatoria y pasa por asegurar_sin_fuga."""
import numpy as np
import pandas as pd
import pytest

from oece_leak import features as F, h4_features as HF, models as M


def datos(n=600, seed=0):
    r = np.random.default_rng(seed)
    f = pd.Timestamp("2019-01-01") + pd.to_timedelta(r.integers(0, 4 * 365, n), unit="D")
    d = pd.DataFrame({"codigoconvocatoria": [f"P{i}" for i in range(n)],
                      "codigoentidad": r.choice([f"E{i}" for i in range(15)], n),
                      "itemcubso": r.choice(["C1", "C2", "C3"], n), "departamento_item": r.choice(["LIMA", "PUNO"], n),
                      "objetocontractual": r.choice(["Bien", "Servicio"], n),
                      "montoreferencial": r.lognormal(10, 1, n), "fecha_convocatoria": f, "y": r.integers(0, 2, n),
                      "descripcion_item": r.choice(["compra de cemento", "servicio de limpieza", "obra vial", "ADQUISICIÓN DE ÚTILES"], n)})
    d["cohorte"] = d.fecha_convocatoria.dt.year
    return d


def conv_de(d):
    return d.set_index("codigoconvocatoria")[["itemcubso", "departamento_item", "descripcion_item", "montoreferencial", "fecha_convocatoria"]]


def test_variables_nuevas_pasan_la_guardia_y_no_estan_prohibidas():
    nuevas = [v for vs in HF.VARS.values() for v in vs]
    assert not set(nuevas) & set(F.PROHIBIDAS)
    F.asegurar_sin_fuga(["lm", "ent_tasa"] + nuevas)
    M.GBM(["lm"] + nuevas, cat=["itemcubso"])           # no lanza
    with pytest.raises(ValueError):
        M.GBM(nuevas + ["dias_prop"], cat=["itemcubso"])


def test_historia_por_usa_solo_el_anio_anterior():
    d = datos(); h = HF.historia_por(d, ["itemcubso"], "cub")
    esperado = d[d.cohorte == 2020].groupby("itemcubso").y.mean()
    fila = h[(h.cohorte == 2021)].iloc[0]
    assert fila.cub_tasa == pytest.approx(esperado[fila.itemcubso])
    assert h[h.cohorte == 2019].cub_tasa.isna().all()     # 2018 no existe -> sin historia
    d2 = d.copy(); d2.loc[d2.cohorte >= 2021, "y"] = 1 - d2.loc[d2.cohorte >= 2021, "y"]   # cambia el presente y el futuro
    h2 = HF.historia_por(d2, ["itemcubso"], "cub")
    m = (d.cohorte == 2021).values
    pd.testing.assert_series_equal(h.cub_tasa[m], h2.cub_tasa[m])


def test_monto_relativo_no_usa_el_anio_en_curso_ni_posteriores():
    d = datos(); base = HF.monto_relativo(d, conv_de(d))
    d2 = d.copy(); otros = (d2.cohorte >= 2021) & (d2.codigoconvocatoria != d.codigoconvocatoria.iloc[0])
    d2.loc[otros, "montoreferencial"] *= 50
    nuevo = HF.monto_relativo(d2, conv_de(d2))
    m = (d.cohorte <= 2021).values & ~otros.values     # su monto y la mediana del año anterior no cambiaron
    assert np.allclose(base[m], nuevo[m], equal_nan=True)
    assert base[d.cohorte == 2019].isna().all()


def test_competencia_cuenta_solo_fechas_estrictamente_anteriores_en_28_dias():
    f = pd.to_datetime(["2022-03-01", "2022-03-01", "2022-02-01", "2022-02-02", "2022-02-15", "2022-03-02", "2022-02-20"])
    d = pd.DataFrame({"codigoconvocatoria": list("abcdefg"), "itemcubso": ["C1"] * 6 + ["C2"], "departamento_item": "LIMA",
                      "descripcion_item": "x", "montoreferencial": 1.0, "fecha_convocatoria": f, "y": 0, "cohorte": 2022})
    n = HF.competencia(d, conv_de(d)).to_numpy()
    # a (01-mar): d (02-feb, 27 días antes) y e (15-feb) cuentan; c (01-feb, 28 días antes) cuenta; b mismo día no; f posterior no; g otro CUBSO no
    assert n[0] == 3 and n[1] == 3
    assert n[2] == 0
    d2 = d.copy(); d2.loc[d2.codigoconvocatoria == "f", "fecha_convocatoria"] = pd.Timestamp("2022-02-28")
    assert HF.competencia(d2, conv_de(d2)).iloc[2] == 0   # mover un proceso posterior no cambia a 'c'


def test_puntaje_texto_no_usa_la_etiqueta_de_su_fila_ni_de_su_entidad():
    d = datos(800)
    oof, te = HF.puntaje_texto(d.descripcion_item, d.y, d.codigoentidad, d.descripcion_item.iloc[:5])
    ent = d.codigoentidad.iloc[0]; m = (d.codigoentidad == ent).values
    y2 = d.y.to_numpy().copy(); y2[m] = 1 - y2[m]
    oof2, _ = HF.puntaje_texto(d.descripcion_item, y2, d.codigoentidad, d.descripcion_item.iloc[:5])
    assert np.allclose(oof[m], oof2[m])
    assert not np.isnan(oof).any() and te.shape == (5,)


def test_regla_de_decision_ic_y_precision():
    from oece_leak import h4
    filas = []
    for a in (2022, 2023, 2024, 2025):
        filas += [dict(candidata="A", anio=a, decide=a != 2025, ic_sobre_0=True, d_prec10=0.01, d_auc=0.01),
                  dict(candidata="B", anio=a, decide=a != 2025, ic_sobre_0=a != 2023, d_prec10=0.01, d_auc=0.01),
                  dict(candidata="D", anio=a, decide=a != 2025, ic_sobre_0=True, d_prec10=-0.01 if a in (2022, 2024) else 0.01, d_auc=0.01),
                  dict(candidata="E", anio=a, decide=a != 2025, ic_sobre_0=a != 2025, d_prec10=0.0, d_auc=0.01)]
    dec = h4.decidir(pd.DataFrame(filas))
    assert dec["A"]["adoptada"] and dec["E"]["adoptada"]          # 2025 no decide
    assert not dec["B"]["adoptada"] and not dec["D"]["adoptada"]  # IC falla en un año / precisión baja en 2 años
    assert "prec. top-10" in dec["D"]["motivo"]
    num, hp = h4.config(["A", "E"], dict(learning_rate=0.1, max_depth=6, min_samples_leaf=100))
    assert num == h4.BASE + HF.VARS["A"] and hp["max_depth"] == 6
    assert h4.config([], {}) == (h4.BASE, h4.CONTROL_HP)


def test_comparar_y_control_texto(tmp_path, monkeypatch):
    from oece_leak import h4
    monkeypatch.setattr(h4, "OUT", str(tmp_path)); monkeypatch.setattr(h4, "B", 20)
    d = datos(800); r = np.random.default_rng(1)
    R = {a: (d, {"linea_base": r.random(len(d)), "A": r.random(len(d))}) for a in (2022, 2023, 2024, 2025)}
    t = h4.comparar(R, ["A"], "linea_base")
    assert len(t) == 4 and {"d_auc_lo", "d_prec10", "decide"} <= set(t.columns)
    d["descripcion_proceso"] = d.descripcion_item
    assert h4.control_texto(d) is False
    d.loc[d.y == 1, "descripcion_item"] = "x" * 250                # recorte solo en una clase -> descartar C
    assert h4.control_texto(d) is True


def test_normalizar_texto_ignora_la_codificacion():
    s = pd.Series(["ADQUISICIÓN", "ADQUISICI¿N", "Adquisici�n"])
    assert HF.normalizar_texto(s).nunique() == 1
