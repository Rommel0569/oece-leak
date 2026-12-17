"""Servicio web del producto (FastAPI).

Rutas:
  GET  /           interfaz web (app/static/index.html; /static sirve estilos.css y app.js)
  GET  /salud     estado del servicio y del modelo cargado
  POST /calidad    sube un archivo de CONVOCATORIAS (xlsx o csv) y devuelve el informe del control de fechas
  POST /predecir   sube un archivo de CONVOCATORIAS y devuelve el ranking de riesgo (puntaje y percentil);
                   exige la columna descripcion_item (el modelo usa texto libre): si falta responde 422

El modelo NO va dentro de la imagen: se monta en tiempo de ejecución y se indica con OECE_MODELO
(por defecto results/producto/modelo). La salida es un ranking, no una probabilidad calibrada.
"""
import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from oece_leak import calidad, producto

ESTATICOS = Path(__file__).resolve().parent / "static"

app = FastAPI(title="oece-leak: ranking de riesgo de procesos desiertos",
              description="Ranking de riesgo (no probabilidad calibrada). Desempeño modesto (AUC ~0.66-0.68 fuera de "
                          "tiempo en 2026). Cambio de régimen en abril de 2025 (nuevos tipos de proceso).")
_estado = {"art": None, "meta": None, "error": None}
app.mount("/static", StaticFiles(directory=ESTATICOS), name="static")


@app.get("/", include_in_schema=False)
def inicio():
    """Interfaz web (app/static): HTML, CSS y JS puros, sin CDN; funciona sin conexión a internet."""
    return FileResponse(ESTATICOS / "index.html")


def _modelo():
    if _estado["art"] is None:
        try:
            _estado["art"], _estado["meta"] = producto.cargar(os.environ.get("OECE_MODELO", "results/producto/modelo"))
            _estado["error"] = None
        except Exception as e:  # el servicio responde /salud aunque falte el modelo
            _estado["error"] = f"{type(e).__name__}: {e}"
    return _estado["art"], _estado["meta"]


async def _leer(archivo: UploadFile):
    suf = Path(archivo.filename or "").suffix.lower()
    if suf not in (".xlsx", ".xls", ".csv"):
        raise HTTPException(415, "Formato no soportado: use .xlsx o .csv de CONVOCATORIAS")
    with tempfile.TemporaryDirectory() as tmp:
        ruta = Path(tmp) / f"entrada{suf}"
        ruta.write_bytes(await archivo.read())
        try:
            return producto.leer_convocatorias(ruta)
        except Exception as e:
            raise HTTPException(422, f"No se pudo leer el archivo: {e}")


@app.get("/salud")
def salud():
    art, meta = _modelo()
    return {"estado": "ok", "modelo_cargado": art is not None, "error_modelo": _estado["error"],
            "fecha_corte": meta and meta.get("fecha_corte"), "n_entrenamiento": meta and meta.get("n_entrenamiento"),
            "salida": "ranking de riesgo (no probabilidad calibrada)"}


@app.post("/calidad")
async def informe_calidad(archivo: UploadFile = File(...)):
    items = await _leer(archivo)
    try:
        return producto.informe_calidad(producto.procesos_nuevos(items))
    except KeyError as e:
        raise HTTPException(422, f"Falta la columna {e} (¿es un archivo de CONVOCATORIAS?)")


@app.post("/predecir")
async def predecir(archivo: UploadFile = File(...), top: int = Query(100, ge=1, le=100000)):
    art, meta = _modelo()
    if art is None:
        raise HTTPException(503, f"Modelo no disponible: {_estado['error']}")
    items = await _leer(archivo)
    try:
        r, inf = producto.predecir(art, items)
    except (calidad.CalidadFechasError, producto.ColumnaFaltanteError) as e:
        raise HTTPException(422, str(e))
    except KeyError as e:
        raise HTTPException(422, f"Falta la columna {e} (¿es un archivo de CONVOCATORIAS?)")
    r = r.head(top).astype({"fecha_convocatoria": str})
    return {"n_procesos": inf["n_procesos"], "n_tipo_proceso_no_visto": inf["n_tipo_proceso_no_visto"],
            "fecha_corte_modelo": meta["fecha_corte"], "aviso": "ranking de riesgo, no probabilidad calibrada",
            "ranking": r.to_dict(orient="records")}
