# oece-leak

Evaluación libre de fugas de modelos predictivos sobre los datos abiertos de contratación pública peruana
(OECE/SEACE), con los procesos de selección declarados **desiertos** como caso de estudio, y un producto que
ordena procesos nuevos por riesgo de quedar desiertos.

> **Advertencias antes de usarlo**
> - La salida es un **ranking de riesgo** (puntaje y percentil dentro del archivo), **no una probabilidad
>   calibrada**. Tras el cambio de régimen de 2025 la pendiente de calibración cayó a ~0.4.
> - El desempeño es **modesto**. El AUC es 0.70–0.73 en las pruebas anuales 2021–2024 (T04), 0.65–0.66 en
>   2025 y 0.675 [0.656, 0.695] en la prueba fuera de tiempo de enero a septiembre de 2026 (T19). En el 10 %
>   más riesgoso hay que revisar unos 3 procesos por cada desierto detectado, frente a ~5.7 al azar.
>   La configuración actual del producto (v1.1-h4, con texto) dio 0.688 [0.671, 0.707] en esa misma prueba
>   2026, evaluada una sola vez tras fijar la configuración en 2022–2024 (`results/h4/`).
> - **El modelo usa texto libre.** Desde v1.1-h4 puntúa la descripción del ítem (`descripcion_item`, primer
>   ítem del proceso) con TF-IDF + logística. El vocabulario de las contrataciones cambia con el tiempo (nuevos
>   bienes, nuevas formas de redactar, cambios de codificación): **conviene reentrenar y revisar el modelo cada
>   año**. El vocabulario, los parámetros del vectorizador y su fecha de corte están en
>   `results/producto/modelo/metadatos.json` (clave `tfidf`).
> - **`descripcion_item` es una columna obligatoria.** Si falta, o viene vacía en todo el archivo, `predecir`
>   termina con código 2 y `/predecir` responde 422, sin ranking. No se rellena en silencio.
> - **Cambio de régimen en abril de 2025.** Desde el 22-abr-2025 aparecen tipos de proceso nuevos
>   (p. ej. Licitación Pública Abreviada, Concurso Público Abreviado) y el desempeño cae. Coincide con la
>   entrada en vigor de la Ley N.° 32069. El modelo del producto ya incluye esos tipos (entrenado hasta
>   sep-2026). Si aparece un tipo no visto, la orden `predecir` lo avisa.
> - Las fechas de CONVOCATORIAS (aaaa-mm-dd) y DESIERTOS (dd/mm/aaaa) **tienen formatos distintos**. Leerlas
>   con `dayfirst=True` intercambia mes y día y fabrica un AUC aparente de 0.89 (T03). El paquete usa formato
>   explícito por tabla y un control de calidad que falla si más de 1 % de convocatorias cae en fin de semana
>   o tiene días negativos.

## Instalación

Requiere Python ≥ 3.11. Las cifras de `results/` se obtuvieron con Python 3.13.9 y las versiones fijadas en
`pyproject.toml`.

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate   ·   Windows: .venv\Scripts\activate
pip install -e ".[web,dev]"
pytest -q            # 29 pruebas
```

## Datos

Los datos no están en el repositorio (`data/` está en `.gitignore`). Se descargan del **Portal de Datos Abiertos
del OECE** (conjuntos *Convocatorias* y *Desiertos*, un archivo por año, y el *Diccionario de datos*).
Acceso al portal: https://www.gob.pe/14272-acceder-al-portal-de-datos-abiertos-del-oece
Se colocan en `data/raw/` con estos nombres (el sufijo después del año puede variar):

```
data/raw/CONVOCATORIAS2018_0.xlsx ... CONVOCATORIAS2026_0.xlsx
data/raw/DESIERTOS2018_0(CONOSCE).csv   DESIERTOS2019_0.xlsx ... DESIERTOS2026_0.xlsx
```

Los SHA-256 de los archivos usados para el modelo final están en `results/producto/modelo/metadatos.json`.
La versión de los datos usada en la tesis está actualizada al 30-nov-2026.

## Línea de comandos

```bash
# ranking de riesgo para procesos nuevos (archivo de CONVOCATORIAS, .xlsx o .csv)
oece-leak predecir --archivo CONVOCATORIAS_nuevas.xlsx --salida ranking.csv

# reentrenar el modelo del producto (por defecto: 2019 hasta 2026-09-30)
oece-leak entrenar-final --raw data/raw --corte 2026-09-30 --salida results/producto/modelo
```

`predecir` lee las fechas con `%Y-%m-%d`, normaliza las columnas a minúsculas y corre el control de calidad de
fechas: si algo pasa de 1 %, se detiene con código 2. **Columna obligatoria:** `descripcion_item`, además de las
del archivo de CONVOCATORIAS del OECE. Si falta o está vacía, también se detiene con código 2. El CSV de salida trae una fila por proceso con estas columnas:
`posicion, codigoconvocatoria, codigoentidad, tipoprocesoseleccion, objetocontractual, fecha_convocatoria,
descripcion_proceso, puntaje_riesgo, tipo_proceso_no_visto, percentil`.

## Servicio web

```bash
# local
OECE_MODELO=results/producto/modelo uvicorn app.main:app --port 8000

# Docker: la imagen NO incluye datos, resultados ni claves; el modelo se monta al ejecutar
docker build -t oece-leak .
docker run -p 8000:8000 -v "$(pwd)/results/producto/modelo:/modelo:ro" oece-leak
```

| Ruta | Método | Qué hace |
|---|---|---|
| `/` | GET | **Interfaz web** (subir archivo → verificar calidad → ver ranking); accesible WCAG 2.1 AA, sin dependencias externas. Ver [docs/interfaz.md](docs/interfaz.md) |
| `/salud` | GET | Estado del servicio y del modelo (fecha de corte, n de entrenamiento) |
| `/calidad` | POST (archivo) | Informe del control de fechas del archivo de CONVOCATORIAS |
| `/predecir` | POST (archivo, `?top=100`) | Ranking de riesgo; 422 si el control de fechas falla o si falta `descripcion_item` |

Documentación interactiva: `http://localhost:8000/docs`.

## Reproducir los resultados

Una sola orden va de `data/raw/` a `results/TABLAS_FINALES.md` y `.xlsx`, con semillas fijas:

```bash
python scripts/reproducir.py
# verificación sin tocar results/ ni data/interim/:
python scripts/reproducir.py --base results/producto/reproduccion --interim data/interim_repro
```

**Tiempo medido** (corrida completa del 2026-12-16, Windows 11, Python 3.13.9, un solo equipo de escritorio): **115.2 min** (6,910 s). Los pasos más largos son la ablación (41.7 min), la reconvocatoria (27.2 min) y rolling-origin (19.5 min); el detalle por paso queda en `results/tiempos_reproduccion.csv`. La corrida de verificación (en una carpeta aparte) reprodujo exactamente todas las cifras de los 26 CSV de resultados en `results/` (diferencia numérica máxima 0); solo cambian la columna `fecha` (día de ejecución) y la hora de generación de `TABLAS_FINALES.md`.

Para regenerar solo el archivo de tablas a partir de lo que ya está en `results/`:

```bash
python scripts/consolidar_tablas.py
```

Cada tabla de `TABLAS_FINALES.md` indica el archivo de origen, su SHA-256, B (remuestreos del bootstrap por
entidad), las semillas y su estado (final, exploratoria, descartada, diagnóstico o descriptiva). Las cifras de la tesis
salen de las tablas **final**.

## Estructura

```
src/oece_leak/   io, labels (formatos de fecha explícitos), features (guardia de fugas), calidad,
                 models, evaluate, producto, cli, experimentos y pasos de la tesis
app/             servicio FastAPI
scripts/         reproducir.py, consolidar_tablas.py, comparar_reconvocatoria.py
tests/           pruebas (pytest)
results/         resultados con fecha; results/producto/ (modelo final y reproducción)
```

## Licencia

- **Código:** MIT (ver [LICENSE](LICENSE)).
- **Documentación:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Datos:** no están en el repositorio ni los cubren estas licencias. Son del OECE: se descargan de su portal
  (https://www.gob.pe/14272-acceder-al-portal-de-datos-abiertos-del-oece) y se rigen por sus propios términos.
