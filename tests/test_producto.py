"""Pruebas del bloque de cierre: lectura de fechas, parciales, guardia de fugas, historia de entidad, control de
calidad de fechas y prueba de humo del flujo completo (CLI y servicio web) con datos sintéticos pequeños."""
import numpy as np
import pandas as pd
import pytest

from oece_leak import calidad, features as F, labels, models as M, producto


# ------------------------------------------------------------------ datos sintéticos
def items_sinteticos(n=2400, anios=(2019, 2020, 2021), seed=0, tipos=("AS", "LP", "CP")):
    """Ítems a nivel de proceso con fechas en TEXTO: CONVOCATORIAS en ISO, DESIERTOS en dd/mm/aaaa."""
    r = np.random.default_rng(seed)
    fechas = pd.to_datetime([f"{r.choice(anios)}-{r.integers(1, 13):02d}-{r.integers(1, 29):02d}" for _ in range(n)])
    fechas = fechas - pd.to_timedelta(np.clip(np.asarray(fechas.dayofweek) - 4, 0, None), "D")  # solo lunes-viernes
    tipo = r.choice(list(tipos), n)
    obj = r.choice(["Bien", "Servicio", "Obra"], n)
    monto = r.lognormal(11, 1.5, n)
    logit = -1.6 + 0.8 * (tipo == tipos[-1]) + 0.5 * (obj == "Obra") + 0.15 * (np.log(monto) - 11)
    y = (r.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
    base = pd.DataFrame({
        "codigoentidad": r.integers(1, 30, n).astype(str), "codigoconvocatoria": np.arange(100000, 100000 + n).astype(str),
        "descripcion_proceso": [f"adquisicion de bienes lote {i % 50}" for i in range(n)], "itemcubso": r.choice(list("abcdef"), n),
        "tipoentidad": r.choice(["GOBIERNO LOCAL", "GOBIERNO NACIONAL"], n), "objetocontractual": obj,
        "sistema_contratacion": "Suma alzada", "tipoprocesoseleccion": tipo, "montoreferencial": monto,
        "departamento_item": r.choice(["LIMA", "AREQUIPA", "CUSCO"], n), "_f": fechas, "_y": y,
        "descripcion_item": np.where(y == 1, r.choice(["obra de saneamiento rural", "supervision de obra vial", "adquisicion de cemento"], n),
                                     r.choice(["adquisicion de cemento", "servicio de limpieza de local", "compra de utiles de oficina"], n))})
    pres = base["_f"] + pd.to_timedelta(10, "D")
    conv = base[base._y == 0].assign(fecha_convocatoria=lambda z: z._f.dt.strftime("%Y-%m-%d"),
                                    fechapresentacionpropuesta=lambda z: (z._f + pd.Timedelta(days=10)).dt.strftime("%Y-%m-%d"))
    des = base[base._y == 1].assign(fecha_convocatoria=lambda z: z._f.dt.strftime("%d/%m/%Y"),
                                   fechapresentacionpropuesta=lambda z: (z._f + pd.Timedelta(days=10)).dt.strftime("%d/%m/%Y"))
    return conv.drop(columns=["_f", "_y"]), des.drop(columns=["_f", "_y"])


# ------------------------------------------------------------------ 1. fechas
def test_lectura_fechas_iso_y_ddmmyyyy():
    iso = labels.parse_fecha(pd.Series(["2021-03-05", "2021-12-31 00:00:00"]), labels.FORMATO_CONV)
    dmy = labels.parse_fecha(pd.Series(["05/03/2021", "31/12/2021"]), labels.FORMATO_DES)
    assert list(iso) == [pd.Timestamp("2021-03-05"), pd.Timestamp("2021-12-31")]
    assert list(dmy) == [pd.Timestamp("2021-03-05"), pd.Timestamp("2021-12-31")]
    # el formato es explícito: una fecha ISO leída como dd/mm/aaaa NO se reinterpreta en silencio, queda vacía
    assert labels.parse_fecha(pd.Series(["2021-03-05"]), labels.FORMATO_DES).isna().all()
    # columnas que ya son fecha (xlsx 2018-2019) se respetan
    ya = pd.Series(pd.to_datetime(["2019-01-02"]))
    assert labels.parse_fecha(ya, labels.FORMATO_CONV).equals(ya)


def test_etiquetar_usa_formato_de_cada_tabla():
    conv, des = items_sinteticos(300)
    d, _ = labels.etiquetar(conv, des)
    assert d.fecha_convocatoria.notna().all()
    assert (d.fecha_convocatoria.dt.dayofweek < 5).all()       # ninguna fecha intercambiada a fin de semana


# ------------------------------------------------------------------ 2. parciales
def test_procesos_parciales_se_excluyen():
    conv, des = items_sinteticos(200)
    conv = conv.copy(); des = des.copy()
    parcial = conv.iloc[[0]].assign(fecha_convocatoria=lambda z: pd.to_datetime(z.fecha_convocatoria).dt.strftime("%d/%m/%Y"))
    des2 = pd.concat([des, parcial])                            # el mismo proceso aparece en ambas tablas
    d, n = labels.etiquetar(conv, des2)
    assert n == 1 and conv.codigoconvocatoria.iloc[0] not in d.index
    assert len(d) == conv.codigoconvocatoria.nunique() + des.codigoconvocatoria.nunique() - 1


# ------------------------------------------------------------------ 3. guardia de fugas
@pytest.mark.parametrize("var", F.PROHIBIDAS)
def test_asegurar_sin_fuga_rechaza_cada_prohibida(var):
    with pytest.raises(ValueError):
        F.asegurar_sin_fuga(["lm", var])
    with pytest.raises(ValueError):
        M.GBM(["lm", var])


def test_asegurar_sin_fuga_acepta_variables_permitidas():
    F.asegurar_sin_fuga(["lm", "n_items", "mes", "ent_tasa", "ent_n"] + F.CAT + ["itemcubso"])


# ------------------------------------------------------------------ 4. historia de entidad
def test_historia_entidad_no_cambia_si_cambian_etiquetas_futuras():
    r = np.random.default_rng(1); n = 3000
    d = pd.DataFrame({"codigoentidad": r.integers(0, 20, n), "cohorte": r.choice([2019, 2020, 2021, 2022], n),
                      "y": r.integers(0, 2, n)}, index=pd.Index(np.arange(n), name="codigoconvocatoria"))
    h1 = F.historia_entidad(d)
    d2 = d.copy(); d2.loc[d2.cohorte == 2022, "y"] = 1 - d2.loc[d2.cohorte == 2022, "y"]   # cambia el "futuro" (2022)
    h2 = F.historia_entidad(d2)
    cols = ["ent_tasa", "ent_n"]
    pd.testing.assert_frame_equal(h1[cols], h2[cols])           # ninguna fila (ni de 2022) usa etiquetas de su propio año
    d3 = d.copy(); d3.loc[d3.cohorte == 2021, "y"] = 1 - d3.loc[d3.cohorte == 2021, "y"]
    h3 = F.historia_entidad(d3)
    assert not h1.loc[h1.cohorte == 2022, "ent_tasa"].equals(h3.loc[h3.cohorte == 2022, "ent_tasa"])  # sí usa el año anterior
    assert h1.loc[h1.cohorte == 2021, cols].equals(h3.loc[h3.cohorte == 2021, cols])


# ------------------------------------------------------------------ 5. control de calidad de fechas
def test_control_de_fechas_falla_con_lectura_dayfirst_simulada():
    conv, des = items_sinteticos(1500)
    d, _ = labels.etiquetar(conv, des)
    calidad.verificar(d)                                        # lectura correcta: pasa
    mal = d.copy()
    mal["fecha_convocatoria"] = calidad.simular_dayfirst(mal.fecha_convocatoria, mal.y == 0)
    with pytest.raises(calidad.CalidadFechasError):
        calidad.verificar(mal)


# ------------------------------------------------------------------ 6. humo: flujo completo
def test_flujo_completo_humo(tmp_path, monkeypatch):
    conv, des = items_sinteticos(2400)
    art, meta = producto.entrenar(conv, des, corte="2021-09-30", desde=2019, semillas=(0,))
    assert meta["n_entrenamiento"] > 0 and meta["fecha_corte"] == "2021-09-30"
    carpeta = producto.guardar(art, meta, tmp_path / "modelo")
    art2, meta2 = producto.cargar(carpeta)
    assert meta2["sha256_modelo"] and meta2["tipos_de_proceso_vistos"] == ["AS", "CP", "LP"]
    assert "txt_score" in meta2["columnas_numericas"] and meta2["columnas_obligatorias_entrada"] == ["descripcion_item"]
    assert meta2["tfidf"]["fecha_corte"] == "2021-09-30" and "cemento" in meta2["tfidf"]["vocabulario"]
    assert meta2["tfidf"]["n_terminos"] == len(meta2["tfidf"]["vocabulario"]) and meta2["tfidf"]["parametros_vectorizador"]["min_df"] == 5

    nuevos, _ = items_sinteticos(300, anios=(2022,), seed=7, tipos=("AS", "LP", "NUEVO"))
    archivo = tmp_path / "conv_nuevas.csv"; nuevos.to_csv(archivo, index=False)

    # línea de comandos
    from oece_leak import cli
    salida = tmp_path / "ranking.csv"
    monkeypatch.setattr("sys.argv", ["oece-leak", "predecir", "--archivo", str(archivo), "--modelo", str(carpeta), "--salida", str(salida)])
    cli.main()
    r = pd.read_csv(salida)
    assert len(r) == nuevos.codigoconvocatoria.nunique()
    assert r.percentil.between(0, 100).all() and r.posicion.tolist() == list(range(1, len(r) + 1))
    assert r.puntaje_riesgo.is_monotonic_decreasing
    assert r.tipo_proceso_no_visto.sum() == (nuevos.groupby("codigoconvocatoria").tipoprocesoseleccion.first() == "NUEVO").sum() > 0

    # servicio web
    from fastapi.testclient import TestClient
    monkeypatch.setenv("OECE_MODELO", str(carpeta))
    import app.main as web
    web._estado.update(art=None, meta=None, error=None)
    c = TestClient(web.app)
    assert c.get("/salud").json()["modelo_cargado"] is True
    q = c.post("/calidad", files={"archivo": ("conv.csv", archivo.read_bytes(), "text/csv")})
    assert q.status_code == 200 and q.json()["aprobado"] is True
    p = c.post("/predecir?top=5", files={"archivo": ("conv.csv", archivo.read_bytes(), "text/csv")})
    assert p.status_code == 200 and len(p.json()["ranking"]) == 5 and p.json()["n_tipo_proceso_no_visto"] > 0

    # el control de fechas rechaza un archivo con fechas intercambiadas
    malo = nuevos.copy()
    f = pd.to_datetime(malo.fecha_convocatoria)
    malo["fecha_convocatoria"] = calidad.simular_dayfirst(f, np.ones(len(f), bool)).dt.strftime("%Y-%m-%d")
    archivo_malo = tmp_path / "conv_mal.csv"; malo.to_csv(archivo_malo, index=False)
    assert c.post("/predecir", files={"archivo": ("m.csv", archivo_malo.read_bytes(), "text/csv")}).status_code == 422
    monkeypatch.setattr("sys.argv", ["oece-leak", "predecir", "--archivo", str(archivo_malo), "--modelo", str(carpeta)])
    with pytest.raises(SystemExit):
        cli.main()

    # sin descripcion_item: error claro, nunca una predicción
    sin_texto = tmp_path / "conv_sin_texto.csv"; nuevos.drop(columns="descripcion_item").to_csv(sin_texto, index=False)
    with pytest.raises(producto.ColumnaFaltanteError, match="descripcion_item"):
        producto.predecir(art2, producto.leer_convocatorias(sin_texto))
    vacia = tmp_path / "conv_texto_vacio.csv"; nuevos.assign(descripcion_item=np.nan).to_csv(vacia, index=False)
    with pytest.raises(producto.ColumnaFaltanteError):
        producto.predecir(art2, producto.leer_convocatorias(vacia))
    resp = c.post("/predecir", files={"archivo": ("s.csv", sin_texto.read_bytes(), "text/csv")})
    assert resp.status_code == 422 and "descripcion_item" in resp.json()["detail"] and "ranking" not in resp.json()
    salida2 = tmp_path / "no_debe_existir.csv"
    monkeypatch.setattr("sys.argv", ["oece-leak", "predecir", "--archivo", str(sin_texto), "--modelo", str(carpeta), "--salida", str(salida2)])
    with pytest.raises(SystemExit) as e:
        cli.main()
    assert e.value.code == 2 and not salida2.exists()
