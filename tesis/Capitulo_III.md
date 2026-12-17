# CAPÍTULO III. METODOLOGÍA Y PROPUESTA

Autor: Rommel Chambi · Borrador 1 · 16 de diciembre de 2026

> Los parámetros de este capítulo se tomaron del código del repositorio (`src/oece_leak/`, versión `v1.1-h4`) y de `pyproject.toml`. Los resultados están en el Capítulo IV.

## 3.1 Tipo y diseño de la investigación

Es una investigación aplicada, de nivel predictivo y diseño no experimental longitudinal. No se manipula ninguna variable: se usan los registros administrativos de la contratación pública tal como el OECE los publica, ordenados en el tiempo, y se mide qué tan bien un modelo entrenado con años anteriores anticipa lo que ocurre en años posteriores.

[Ajustar la denominación exacta al reglamento de la Escuela Profesional de Ingeniería de Sistemas de la UNSA.]

## 3.2 Fuente de datos, población y unidad de análisis

**Fuente.** Portal de Datos Abiertos del OECE, conjuntos *Convocatorias* y *Desiertos* de 2018 a 2026, un archivo por año, con datos actualizados al 30 de noviembre de 2026, y el *Diccionario de datos*. Los SHA-256 de los archivos usados se registran en `results/producto/modelo/metadatos.json`.

**Unidad de análisis.** El proceso de selección, identificado por `codigoconvocatoria`. Las tablas vienen a nivel de ítem y se agregan por proceso.

**Población.** Los 574,687 procesos de selección convocados entre 2018 y noviembre de 2026 que terminaron contratados o desiertos en su totalidad (Tabla 4.1). No se tomó muestra: se usó toda la población disponible.

## 3.3 Construcción de la etiqueta

La tabla CONVOCATORIAS del portal solo contiene los ítems que llegaron a contratarse, y la tabla DESIERTOS los ítems declarados desiertos. A partir de ello:

| Situación del proceso | Etiqueta |
|---|---|
| Aparece solo en DESIERTOS | Desierto total (y = 1) |
| Aparece solo en CONVOCATORIAS | Contratado (y = 0) |
| Aparece en ambas tablas | Parcial: se excluye |

La cohorte de cada proceso es el año de su fecha de convocatoria. Los procesos de octubre y noviembre de 2026 se excluyen de la prueba porque su etiqueta aún no ha madurado (sección 4.5), pero sí se usan para el entrenamiento del modelo final del producto hasta el 30 de septiembre de 2026.

## 3.4 Lectura de los datos y control de calidad

Cada tabla se lee con su formato de fecha explícito, nunca con detección automática:

- CONVOCATORIAS: `%Y-%m-%d` (por ejemplo, `2021-03-05`).
- DESIERTOS: `%d/%m/%Y` (por ejemplo, `05/03/2021`).

Los nombres de columna se normalizan a minúsculas, porque los archivos de 2026 los traen en mayúsculas.

Después de la lectura se aplica un **control automático de calidad de fechas** (`calidad.py`), que detiene el proceso si en algún año y clase:

- más de 1 % de las convocatorias cae en sábado o domingo, o
- más de 1 % de los procesos tiene un plazo negativo entre la convocatoria y la presentación de propuestas.

Este control existe porque una lectura con día y mes invertidos produce justamente esas dos anomalías: en este trabajo llevó la proporción de convocatorias en fin de semana a cerca de 11 %.

## 3.5 Variables y control de fugas

Las variables usadas son las conocidas el día de la convocatoria (`features.py`):

| Grupo | Variables | Tratamiento |
|---|---|---|
| Tipo de proceso, objeto y sistema | `tipoprocesoseleccion`, `objetocontractual`, `sistema_contratacion` | Categóricas |
| Catálogo | Código CUBSO del ítem | Las 200 categorías más frecuentes del entrenamiento y una categoría "otro" |
| Entidad y territorio | `tipoentidad`, `departamento_item` | Categóricas |
| Monto y tamaño | Monto referencial, número de ítems | log(1 + monto); conteo |
| Calendario | Mes de convocatoria | Numérica |
| Historia de la entidad | Tasa de desiertos de la entidad en el año calendario anterior y número de procesos de ese año | Solo años ya cerrados |
| Texto (H5) | Descripción del primer ítem | Puntaje de un clasificador TF-IDF (sección 3.7) |

**Variables prohibidas.** La función `asegurar_sin_fuga` rechaza el entrenamiento si aparece alguna de estas:

- `tipocompra` y `tipo_compra`, porque su presencia o ausencia depende de la tabla de origen y no del proceso.
- Plazos a bases y a propuestas, y día de la semana, porque no aportan con fechas bien leídas (+0.0014) y son el canal por el que entra el error de lectura.
- Cualquier campo de las tablas posteriores a la convocatoria: ofertantes, adjudicaciones, contratos, órdenes y penalidades.

**Historia sin fuga.** La historia de la entidad usa solo el año calendario anterior completo. Una prueba automática verifica que, si se cambian las etiquetas de años posteriores, las variables de un proceso no cambian.

## 3.6 Modelos

Se comparan cuatro modelos de complejidad creciente (`models.py`):

1. **Regla de tasas.** Asigna a cada proceso la tasa histórica de desiertos de su combinación de tipo de proceso y objeto contractual. Es la referencia que un analista podría calcular con una tabla dinámica.
2. **Regresión logística** sobre las mismas variables: numéricas imputadas con la mediana y estandarizadas, categóricas en one-hot (categorías con menos de 20 casos agrupadas), hasta 1000 iteraciones.
3. **GBM.** `HistGradientBoostingClassifier` de scikit-learn 1.8.0, con 250 iteraciones como máximo, tasa de aprendizaje 0.06, categóricas nativas (cardinalidad ≤ 255) y parada temprana sobre el 10 % del entrenamiento.
4. **GBM con historia**, que añade la historia de la entidad.

La configuración final del producto añade al GBM con historia el puntaje de texto adoptado en H5.

## 3.7 Puntaje de texto (H5)

El texto se incorpora como una variable numérica, no directamente en el GBM (`h4_features.py`):

1. La descripción del primer ítem se vectoriza con TF-IDF, con unigramas y bigramas, frecuencia mínima de 5 documentos, hasta 200,000 términos y frecuencia sublineal.
2. Sobre ese vector se entrena una regresión logística (C = 1.0).
3. El puntaje de los procesos de entrenamiento se calcula **fuera de muestra**, con validación cruzada de 5 pliegues agrupada por entidad (`GroupKFold`). Así, ni la propia fila ni otra de la misma entidad participa en el modelo que le asigna su puntaje.
4. Para los procesos de prueba, el vectorizador y la logística se ajustan con todo el entrenamiento y se aplican después.

Antes de usar el texto se verificó que la longitud de las descripciones y la fracción de textos recortados a 250 y 300 caracteres no difieren por clase en más de 10 puntos porcentuales en ningún año. Si hubieran diferido, el texto revelaría la tabla de origen en lugar del contenido.

## 3.8 Validación temporal y métricas

**Validación de origen móvil (*rolling-origin*).** Para cada año de prueba *t* entre 2021 y 2025 se entrena con 2019 a *t* − 1 y se evalúa en *t*. La prueba fuera de tiempo de 2026 (enero a septiembre) compara un entrenamiento con 2019–2024 (A) y otro con 2019–2025 (B).

**Métricas.**

- AUC-ROC: capacidad de ordenar desiertos por encima de contratados.
- Precisión media (AP).
- Precisión en el 10 % de procesos de mayor puntaje.
- **Carga de revisión:** procesos revisados por cada desierto hallado al revisar el 5, 10 o 20 % superior, comparada con la carga al azar (1 / tasa de desiertos).
- Calibración: Brier, pendiente y ECE, con calibración isotónica ajustada solo en un año de validación.

**Incertidumbre.** Intervalos de confianza al 95 % por bootstrap agrupado por entidad, con 1000 remuestreos y 3 semillas. Se remuestrean entidades y no procesos, porque los procesos de una misma entidad no son independientes. Las comparaciones entre modelos usan diferencias pareadas sobre los mismos remuestreos.

**Interpretabilidad.** Valores de Shapley exactos por grupos de variables (6 grupos), sobre 800 procesos por año y 40 filas de fondo.

## 3.9 Protocolos fijados antes de ver los resultados

Dos bloques se preinscribieron antes de calcular sus resultados:

**H4, prueba 2026.** Umbrales fijados antes de abrir los datos de 2026: AUC(B) ≥ 0.66 y B − A ≥ 0.03.

**H5, mejora del modelo.**

- Se probaron como máximo 6 configuraciones: cinco candidatas y su unión.
- Una candidata se adoptaba solo si su ΔAUC pareado tenía IC 95 % > 0 en 2022, 2023 y 2024, sin reducir la precisión en el 10 % superior en dos de esos tres años.
- 2025 se reportó de forma descriptiva, porque el cambio de régimen confundiría la selección.
- La unión de las adoptadas debía superar a la mejor candidata individual.
- 2026 se evaluó una sola vez al final, y el script se niega a repetir esa prueba.

## 3.10 Arquitectura de la solución

La solución es un paquete de Python (`oece-leak`) con tres capas:

| Capa | Componentes | Función |
|---|---|---|
| Núcleo | `io.py`, `labels.py`, `calidad.py`, `features.py`, `models.py`, `splits.py`, `evaluate.py` | Lectura con formatos explícitos, etiqueta, control de fechas, variables sin fuga, modelos, validación y métricas |
| Experimentos | `experimentos.py`, `leakage_audit.py`, `pasos*.py`, `punto6.py`, `h4.py` | Ablación, rolling-origin, H3, calibración, carga, SHAP, prueba 2026 y H5 |
| Producto | `producto.py`, `cli.py`, `app/main.py`, `Dockerfile` | Entrenamiento del modelo final, línea de comandos y servicio web |

**Línea de comandos.** La orden `oece-leak predecir` recibe un archivo de CONVOCATORIAS en `.xlsx` o `.csv` y hace lo siguiente:

1. Aplica el control de calidad de fechas.
2. Exige la columna `descripcion_item`.
3. Escribe un CSV con la posición, el puntaje de riesgo, el percentil y una marca para los tipos de proceso no vistos en el entrenamiento.

Si el control falla o falta la columna, termina con código 2 y no escribe resultados. La orden `oece-leak entrenar-final` reentrena el modelo del producto.

**Servicio web.** Una aplicación FastAPI con tres rutas:

| Ruta | Función | Errores |
|---|---|---|
| `/salud` | Estado del servicio y del modelo | 503 si no hay modelo montado |
| `/calidad` | Informe del control de fechas | — |
| `/predecir` | Ranking de riesgo | 422 si falla el control o falta `descripcion_item`; 415 si el archivo no es compatible |

La imagen Docker no contiene datos, resultados ni claves, corre con un usuario sin privilegios y recibe el modelo como volumen de solo lectura.

**Modelo final.** Se entrena con 511,252 procesos de 2019 al 30 de septiembre de 2026 y 3 semillas. Se guarda con sus metadatos: fecha de corte, columnas, 48 tipos de proceso vistos, versiones de las librerías, SHA-256 de los 18 archivos de entrada, semillas, y vocabulario y parámetros del TF-IDF. No se calculan métricas de prueba sobre este modelo, porque no queda ningún periodo fuera de su entrenamiento.

## 3.11 Pruebas y reproducibilidad

**Pruebas automáticas.** 29 pruebas con `pytest` cubren:

- la lectura de fechas ISO y `dd/mm/aaaa`;
- la exclusión de procesos parciales;
- el rechazo de variables prohibidas;
- que la historia de la entidad use solo el año anterior;
- que el control de fechas **falle** si se simula la lectura con día y mes invertidos;
- que las variables de H5 no usen información posterior;
- el rechazo de archivos sin `descripcion_item`;
- un flujo completo con datos sintéticos por la línea de comandos y por la API.

**Versiones fijadas.** Python 3.13.9, pandas 3.0.5, numpy 2.4.4, scikit-learn 1.8.0, FastAPI 0.136.1 y las demás en `pyproject.toml`.

**Reproducción.** La orden `python scripts/reproducir.py` va de los archivos originales a `results/TABLAS_FINALES.md` en 11 pasos y 115.2 minutos en un equipo de escritorio con Windows 11. Una segunda corrida en una carpeta aparte reprodujo los 26 archivos de resultados con diferencia numérica máxima de cero.

**Versionado.** Repositorio git con etiquetas `v1.1-h4` (producto final). [Pendiente: subir a un repositorio público con licencia MIT para el código y CC BY 4.0 para la documentación, y añadir la URL de descarga de los datos del OECE.]

## 3.12 Consideraciones éticas

Los datos son públicos y no contienen información personal sensible sobre personas naturales en los campos usados como variables. El modelo ordena procesos, no personas ni proveedores, y no debe usarse para sancionar ni para decidir la adjudicación. Su uso previsto es priorizar la revisión preventiva de convocatorias por parte de un órgano de control o de la propia entidad.
