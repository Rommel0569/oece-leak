# CAPÍTULO IV. RESULTADOS Y CONTRASTACIÓN DE HIPÓTESIS

Autor: Rommel Chambi · Borrador 1 · 16 de diciembre de 2026

> Fuente de todas las cifras: `results/TABLAS_FINALES.md` (T01–T23, generado el 16-12-2026 06:26, B = 1000 remuestreos por entidad, 3 semillas) y `results/h4/` (bloque H5, 16-12-2026; la carpeta conserva el nombre `h4`). Los intervalos son IC 95 % percentil por bootstrap agrupado por entidad. Ninguna cifra de este capítulo se calculó fuera de esos archivos.

## 4.1 Descripción de los datos

Se construyó un panel a nivel de proceso de selección (`codigoconvocatoria`) con las tablas abiertas de CONVOCATORIAS y DESIERTOS del OECE para las cohortes 2018 a 2026. Un proceso se etiquetó como **desierto total** (y = 1) si figura en DESIERTOS y no en CONVOCATORIAS, y como **contratado** (y = 0) en el caso inverso. Los procesos **parciales**, presentes en ambas tablas, se excluyeron. La cohorte es el año de la fecha de convocatoria.

**Tabla 4.1.** Procesos y tasa de desiertos por cohorte (T01).

| Cohorte | Procesos | Tasa de desiertos |
|---|---|---|
| 2018 | 56,262 | 16.4 % |
| 2019 | 58,809 | 17.8 % |
| 2020 | 58,554 | 16.5 % |
| 2021 | 60,082 | 18.6 % |
| 2022 | 72,903 | 19.7 % |
| 2023 | 69,909 | 17.0 % |
| 2024 | 71,737 | 16.6 % |
| 2025 | 69,702 | 17.2 % |
| 2026 (ene–nov) | 56,729 | 17.1 % |
| **Total** | **574,687** | |

La tasa de desiertos es estable, entre 16.4 % y 19.7 %, de modo que las diferencias de desempeño entre años no se explican por cambios en la prevalencia. Esta tasa no es comparable con las tasas por ítem que publica el OSCE en CONOSCE (por ejemplo, 24.0 % en 2021), porque aquí se cuenta el proceso, solo como desierto si lo son todos sus ítems, y se excluyen los parciales (sección 2.1.2).

**Control de calidad de fechas (T02).** Cada archivo se leyó con su formato explícito: CONVOCATORIAS en `aaaa-mm-dd` y DESIERTOS en `dd/mm/aaaa`. Con esa lectura, la mayor proporción de convocatorias en fin de semana fue 0.44 % (contratados de 2020) y la mayor proporción de plazos negativos fue 0.01 % (desiertos de 2026), ambas bajo el umbral de 1 % fijado como criterio de falla.

## 4.2 Auditoría de fugas de datos (H1)

La ablación se hizo con el GBM en dos ventanas: entrenamiento 2019–2021 con prueba 2022–2023, y entrenamiento 2019–2023 con prueba 2024–2025 (T03).

**Tabla 4.2.** AUC según el grupo de variables y la lectura de fechas (T03).

| Variante | 2022–23, fechas correctas | 2022–23, día y mes invertidos | 2024–25, fechas correctas | 2024–25, día y mes invertidos |
|---|---|---|---|---|
| Base | 0.6946 [0.6817, 0.7098] | 0.6999 [0.6872, 0.7146] | 0.6723 [0.6585, 0.6906] | 0.6719 [0.6583, 0.6906] |
| + días a bases y propuestas, día de la semana | 0.6960 (Δ +0.0014 [+0.0002, +0.0028]) | 0.8910 (Δ +0.1911) | 0.6731 (Δ +0.0009) | 0.6472 (Δ −0.0247) |
| + `tipocompra` | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| Solo categóricas | 0.6782 | 0.6782 | 0.6568 | 0.6568 |
| Solo monto y n.º de ítems | 0.5431 | 0.5431 | 0.5505 | 0.5505 |

![Ablación de fechas](figuras/fig_ablacion_fechas.png)

**Figura 4.1.** AUC del GBM con y sin las variables derivadas de fechas, leyendo las fechas correctamente (círculos) o con día y mes invertidos (cuadrados). Con la lectura errónea, el AUC sube de 0.700 a 0.891 en 2022–2023 y cae de 0.672 a 0.647 en 2024–2025. Barras: IC 95 % por bootstrap por entidad.

Se identificaron dos fuentes de fuga:

1. **`tipocompra`.** El campo está vacío en el 100 % de los procesos desiertos, porque esa tabla lo publica con otro nombre (`tipo_compra`). Incluirlo da un AUC de 1.000 en ambas ventanas: el modelo no predice el desierto, sino de qué archivo vino la fila.
2. **Lectura de fechas con día y mes invertidos.** Si las fechas ISO de CONVOCATORIAS 2020–2023 se leen como `dd/mm`, los plazos calculados dejan de tener relación con la realidad y se vuelven distintos entre clases. El AUC sube en +0.19 dentro de la ventana 2022–2023, pero la ganancia no se sostiene fuera de ella: en 2024–2025 las mismas variables bajan el AUC en −0.025. Es una señal artificial que solo existe en los años donde el error de formato coincide con la etiqueta.

Con las fechas bien leídas, las variables de plazos y día de la semana aportan solo +0.0014. Por esa razón se excluyeron del modelo final junto con `tipocompra` y cualquier dato posterior a la convocatoria.

## 4.3 Comparación de modelos (H2)

Se usó validación *rolling-origin*: para cada año de prueba se entrena con 2019 hasta el año anterior (T04). Los cuatro modelos son la regla de tasas históricas por tipo de proceso y objeto, una regresión logística, un GBM (HistGradientBoosting) y el GBM con historia de la entidad (tasa de desiertos y número de procesos de la entidad en el año calendario anterior).

**Tabla 4.3.** AUC por año de prueba (T04; 2026 de T19, entrenamiento 2019–2025, enero a septiembre).

| Año | Regla | Logística | GBM | GBM + historia |
|---|---|---|---|---|
| 2021 | 0.673 | 0.689 | 0.718 | **0.726** [0.714, 0.738] |
| 2022 | 0.669 | 0.677 | 0.703 | **0.709** [0.695, 0.727] |
| 2023 | 0.652 | 0.668 | 0.711 | **0.713** [0.701, 0.728] |
| 2024 | 0.642 | 0.668 | 0.702 | **0.709** [0.694, 0.725] |
| 2025 | 0.569 | 0.580 | 0.648 | **0.658** [0.643, 0.676] |
| 2026 | 0.607 | 0.624 | 0.669 | **0.675** [0.656, 0.695] |

![AUC por año](figuras/fig_auc_por_anio.png)

**Figura 4.2.** AUC por año de prueba de los cuatro modelos. La estrella es la configuración final de H5 (sección 4.8), evaluada una sola vez en 2026. La franja gris marca el periodo con la Ley 32069 vigente. Barras: IC 95 % por bootstrap por entidad.

**Tabla 4.4.** Diferencias pareadas agrupadas 2021–2025 (T05).

| Comparación | ΔAUC [IC 95 %] |
|---|---|
| GBM − regla | +0.0514 [+0.0454, +0.0579] |
| GBM + historia − regla | +0.0580 [+0.0515, +0.0649] |
| GBM − logística | +0.0403 [+0.0359, +0.0449] |
| GBM + historia − GBM | +0.0066 [+0.0044, +0.0086] |

El GBM con historia supera a la regla y a la logística en todos los años, con intervalos que no incluyen el cero. La historia de la entidad aporta una mejora pequeña pero consistente (+0.0066). En los años sin cambio normativo (2021–2024), el AUC del mejor modelo va de 0.709 a 0.726.

## 4.4 Estabilidad temporal y cambio de régimen (H3)

En 2025 todos los modelos pierden desempeño: el GBM con historia cae de 0.709 a 0.658 y la regla de 0.642 a 0.569 (T04). La caída coincide con la entrada en vigor de la Ley 32069 y su reglamento (D. S. 009-2025-EF) el 22 de abril de 2025, que creó tipos de proceso nuevos, como la licitación pública abreviada y el concurso público abreviado.

![AUC mensual 2025](figuras/fig_auc_mensual_2025.png)

**Figura 4.3.** (a) AUC mensual en 2025 del GBM y de la regla, entrenados con 2019–2024. (b) Porcentaje de procesos con un tipo de proceso que no existe en 2019–2024. La línea punteada marca el 22 de abril de 2025.

Tres resultados apoyan la explicación por cambio de régimen:

- **Mes a mes (T08):** el AUC del GBM fue 0.728, 0.732 y 0.703 entre enero y marzo, y bajó a valores entre 0.605 y 0.638 de junio a diciembre, mientras la proporción de procesos de tipo nuevo subía de 0 % a 64 %.
- **Por tipo (T06):** en 2025 el GBM obtiene 0.674 [0.653, 0.699] en procesos de tipos ya vistos y 0.584 [0.572, 0.597] en tipos nuevos. La regla no puede ordenar los tipos nuevos (AUC 0.500 por construcción).
- **Sensibilidad (T23):** excluir abril de 2025, mes del récord de 2,135 convocatorias en un solo día (21 de abril), cambia el AUC de 2025 solo de 0.6585 a 0.6550.

Hay un matiz: el AUC mensual ya había bajado a 0.703 en marzo y 0.679 en abril, cuando los tipos nuevos eran apenas el 1.4 % de los procesos. El cambio de régimen explica la mayor parte de la caída, pero no toda. Es una asociación temporal, no una causa demostrada.

Una variante exploratoria que reentrenaba con los meses de 2025 anteriores al cambio (T09) empeoró el GBM en −0.0226, porque esos meses no contienen los tipos nuevos. Se reporta como diseño descartado.

## 4.5 Prueba fuera de tiempo en 2026

Para comprobar si el desempeño se recupera, se evaluaron los procesos de enero a septiembre de 2026 (n = 49,556; tasa de desiertos 17.5 %). Octubre y noviembre se excluyeron porque su tasa de desiertos cae a 15.1 % y 12.2 %: sus etiquetas aún no están maduras, ya que muchos procesos todavía no se resuelven (T21). Se compararon dos entrenamientos: **A** con 2019–2024 y **B** con 2019–2025.

**Tabla 4.5.** Prueba 2026 (T19).

| Modelo | AUC A (2019–2024) | AUC B (2019–2025) | B − A |
|---|---|---|---|
| Regla | 0.5832 | 0.6075 | +0.0242 |
| Logística | 0.6069 | 0.6237 | +0.0169 |
| GBM | 0.6509 | 0.6686 | +0.0177 |
| GBM + historia | 0.6593 [0.6427, 0.6765] | 0.6748 [0.6561, 0.6954] | +0.0155 [+0.0102, +0.0217] |

Con el entrenamiento B, el GBM con historia logra una precisión de 35.5 % en el 10 % de procesos de mayor riesgo y una carga de revisión de 2.81 procesos por desierto hallado, frente a 5.71 al azar.

**Hipótesis fijadas antes de ver los resultados (T20).**

- AUC(B) ≥ 0.66: se cumple en el valor puntual (0.6748), pero no con el intervalo, cuyo límite inferior es 0.6561.
- B − A ≥ 0.03: no se cumple (+0.0155).

Incluir 2025 en el entrenamiento mejora a todas las familias de modelos, de +0.016 a +0.024, pero la recuperación es parcial: 2026 (0.675) sigue por debajo de 2021–2024 (0.709–0.726). El 58.4 % de los procesos de 2026 tiene un tipo que no aparecía en 2019–2024, y solo 1 de 56,729 tiene un tipo que no aparecía en 2019–2025 (T22). La brecha restante no se explica por tipos desconocidos y queda como pregunta abierta.

## 4.6 Utilidad operativa: carga de revisión y calibración

Para un órgano de control, la pregunta práctica es cuántos procesos hay que revisar para encontrar uno que quedará desierto. La Tabla 4.6 lo resume para 2024–2025, con modelos entrenados con 2019–2023 (T12).

**Tabla 4.6.** Carga de revisión en 2024–2025 (procesos revisados por desierto hallado; al azar: 5.91).

| Fracción revisada | Regla | GBM | GBM + historia |
|---|---|---|---|
| 5 % | 4.59 | 2.89 | 2.77 [2.65, 2.93] |
| 10 % | 4.77 | 3.17 | 3.06 [2.93, 3.18] |
| 20 % | 4.68 | 3.49 | 3.38 [3.27, 3.52] |

![Carga de revisión](figuras/fig_carga_revision.png)

**Figura 4.4.** Procesos que hay que revisar por cada desierto hallado, según la fracción de procesos de mayor riesgo revisada (2024–2025). La línea discontinua es la carga al azar.

Revisando el 10 % superior, el GBM con historia encuentra el 19.3 % de todos los desiertos con 3.06 revisiones por hallazgo, la mitad de las 5.91 que costaría revisar al azar.

**Calibración (T10).** La calibración isotónica, ajustada solo con la validación de 2023, mejora el Brier en apenas 0.0009. En 2025 la pendiente de calibración del modelo crudo cae a 0.36, es decir, el modelo sobreestima la seguridad de sus puntajes. Por eso el producto entrega el puntaje como **ranking de riesgo y percentil**, no como probabilidad.

## 4.7 Interpretabilidad y subgrupos

**Contribución por grupos de variables (T13).** Con valores de Shapley exactos por grupo, en 2024 el tipo de proceso, objeto y sistema de contratación explica el 40.5 % de la contribución; el catálogo CUBSO, el 22.9 %; la historia de la entidad, el 13.3 %; la entidad y el territorio, el 10.2 %; el monto y el número de ítems, el 7.4 %; y el mes, el 5.9 %. En 2025 el orden es el mismo, con proporciones casi iguales.

**Subgrupos 2024–2025 (T14).** El modelo funciona mejor en el gobierno nacional (AUC 0.732) que en los gobiernos locales (0.653), regionales (0.647) y FONAFE (0.626). Por objeto, rinde más en servicios (0.720) y bienes (0.663) que en consultoría de obra (0.609) y obras (0.602). En obras el GBM no supera a la regla (0.620), lo que señala que este objeto requiere información que no está en la convocatoria.

## 4.8 Mejora posterior del modelo (H5)

Después de las pruebas anteriores se intentó mejorar el AUC con un protocolo fijado antes de ver los resultados:

- Las decisiones se tomaron solo con los años 2022, 2023 y 2024.
- Una candidata se adoptaba si su ΔAUC pareado tenía IC 95 % > 0 en los tres años sin reducir la precisión en el 10 % superior.
- 2025 se reportó solo de forma descriptiva.
- 2026 se usó una sola vez, al final.

![Candidatas H5](figuras/fig_h5_candidatas.png)

**Figura 4.5.** ΔAUC (× 1000) de cada candidata frente al GBM con historia, por año de prueba. Marcadores vacíos: 2025, que no decide. Barras: IC 95 % por bootstrap por entidad.

De cinco candidatas:

- **A, historia por CUBSO y por departamento × objeto:** pasó por sí sola (+0.0038 a +0.0043), pero no aportó junto a C.
- **B, monto relativo a la mediana histórica del CUBSO:** IC con cero en algún año; no adoptada.
- **C, puntaje de texto TF-IDF de la descripción del ítem:** +0.0103 a +0.0145; adoptada.
- **D, competencia en los 28 días previos:** IC con cero; no adoptada.
- **E, hiperparámetros:** IC con cero; no adoptada.

La unión A + C solo superó a C sola con IC > 0 en 2022 (+0.0017). Por la regla fijada, la configuración final es **GBM + historia + texto**. Antes de adoptar C se verificó que los textos no estuvieran recortados de forma distinta según la tabla de origen: la mayor diferencia entre clases en la fracción de textos de 250 caracteres fue de 4.7 puntos porcentuales, en 2025, bajo el umbral de 10 puntos.

**Tabla 4.7.** Configuración final frente al GBM con historia.

| Prueba | GBM + historia | GBM + historia + texto |
|---|---|---|
| 2022 (AUC) | 0.7095 | 0.7198 |
| 2023 (AUC) | 0.7130 | 0.7275 |
| 2024 (AUC) | 0.7090 | 0.7229 |
| 2026 ene–sep (AUC) | 0.6748 [0.6561, 0.6954] | **0.6883 [0.6705, 0.7073]** |
| 2026: ΔAUC pareado | — | +0.0135 [+0.0102, +0.0166] |
| 2026: AP | 0.298 | 0.313 |
| 2026: precisión en el 10 % superior | 35.5 % | 37.6 % |
| 2026: carga de revisión (al azar 5.71) | 2.81 | 2.66 |

Cuatro de las cinco candidatas, todas basadas en campos estructurados, no mejoraron el modelo de forma robusta, mientras que el texto libre de la descripción sí lo hizo. Esto sugiere que los campos estructurados de la convocatoria están cerca de su techo predictivo y que la información restante está en el texto. El valor de 2026 es la única evaluación fuera de tiempo de esta configuración y no se reajustó después de conocerlo.

## 4.9 Producto y reproducibilidad

El modelo final (GBM + historia + texto) se entrenó con 511,252 procesos de 2019 a septiembre de 2026, sin calcular métricas de prueba sobre esos datos. Se entrega como:

- una línea de comandos `predecir`, que aplica el control de calidad de fechas y devuelve un ranking con puntaje y percentil;
- un servicio web FastAPI con las rutas `/salud`, `/calidad` y `/predecir`, empaquetado en Docker sin datos ni claves.

El producto cuenta con 29 pruebas automáticas, que incluyen la falla obligatoria ante fechas leídas con día y mes invertidos y la ausencia de información posterior a la convocatoria.

Todo el análisis se regenera con una sola orden (`python scripts/reproducir.py`) en 115.2 minutos. En una corrida independiente, los 26 archivos de resultados reproducidos coincidieron con los originales con diferencia numérica máxima de cero.

## 4.10 Contrastación de hipótesis

**Tabla 4.8.** Resumen de la contrastación.

| Hipótesis | Enunciado | Evidencia | Decisión |
|---|---|---|---|
| H1 (original) | Los artefactos entre tablas permiten predecir el desierto con AUC alto | El AUC de 0.88 provenía de leer fechas con día y mes invertidos | **Refutada** |
| H1 (reformulada) | Existen fugas entre tablas que inflan el desempeño y no se sostienen fuera del periodo | `tipocompra`: AUC 1.000; fechas invertidas: +0.19 en 2022–23 y −0.025 en 2024–25 (T03) | **Confirmada** |
| H2 | Un modelo con variables del día de convocatoria supera a la regla de tasas históricas | GBM + historia − regla: +0.0580 [+0.0515, +0.0649] (T05); mejor en todos los años | **Confirmada** |
| H3 | El desempeño es estable fuera del periodo de entrenamiento | Estable en 2021–2024 (0.709–0.726); cae a 0.658 en 2025 con el cambio de régimen (T04, T06, T08) | **No se cumple** en 2025 |
| H4 | AUC(B) ≥ 0.66 y B − A ≥ 0.03 (prueba 2026) | AUC(B) 0.6748 [0.6561, 0.6954]; B − A +0.0155 (T19, T20) | **No confirmada** con IC |
| H5 | Alguna variable legítima disponible al convocar mejora el AUC | Solo el texto: +0.0135 [+0.0102, +0.0166] en 2026 (results/h4) | **Confirmada para el texto** |

> Pendiente antes de la versión final: revisar que las tablas sigan el formato de la UNSA y pasar las figuras a la numeración del documento completo.
