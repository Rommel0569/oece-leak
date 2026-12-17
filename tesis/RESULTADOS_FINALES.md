# Resultados finales y contrastación de hipótesis

Fuente única de cifras: `results/TABLAS_FINALES.md` (generado el 2026-12-16 06:26 por `scripts/consolidar_tablas.py`). Todas las cifras llevan el número de tabla de origen. Bootstrap agrupado por entidad, B = 1000, 3 semillas, IC 95 % entre corchetes. Modelo principal: GBM con historia de entidad.

## Hipótesis y veredicto

| Hipótesis | Evidencia | Tabla | Veredicto |
|---|---|---|---|
| **H1 (original)**: las tablas del portal contienen artefactos que inflan el AUC en ≥ 0.15 | Con fechas bien leídas, añadir `dias_bases`, `dias_prop` y día de la semana cambia el AUC en +0.0014 [+0.0002, +0.0028] (2022–23) y +0.0009 [−0.0002, +0.0019] (2024–25) | T03 | **Refutada.** El 0.88 inicial venía de un error de lectura de fechas del autor |
| **H1 (reformulada)**: (a) un campo estructural filtra la etiqueta; (b) una lectura inconsistente de formatos de fecha infla el AUC y no generaliza | (a) `tipocompra` presente: AUC 1.0000. (b) Lectura errónea simulada: 0.8910 [0.8862, 0.8962] frente a 0.6999 (+0.1911 [+0.1814, +0.1999], 2022–23); en 2024–25 el modelo "con todo" cae a 0.6472, por debajo del limpio 0.6719 (−0.0247 [−0.0288, −0.0206]) | T03 | **Confirmada.** Reformulada después de detectar el error; debe declararse así |
| **H2**: el GBM supera a la regla y a la logística | GBM − regla = +0.0514 [+0.0454, +0.0579]; GBM con historia − regla = +0.0580 [+0.0515, +0.0649]; GBM − logística = +0.0403 [+0.0359, +0.0449]; historia − sin historia = +0.0066 [+0.0044, +0.0086] (rolling 2021–2025, pareado) | T05 | **Confirmada** |
| **H3**: el AUC se mantiene estable entre años consecutivos (cambio ≤ 0.03) | GBM: 0.7184, 0.7031, 0.7111, 0.7018 en 2021–2024 (cambios ≤ 0.0153) y 0.6484 en 2025 (−0.0534) | T04 | **No se cumple por 2025.** Estable dentro del mismo régimen normativo |
| **H4a (2026)**: AUC(B) ≥ 0.66 | 0.6748 [0.6561, 0.6954] | T20 | **No confirmada con IC.** Se cumple solo con el valor puntual; el límite inferior (0.6561) queda bajo 0.66 |
| **H4b (2026)**: AUC(B) − AUC(A) ≥ 0.03 | +0.0155 [+0.0102, +0.0217] | T20 | **Rechazada.** Reentrenar ayuda, pero la mitad de lo previsto |

Las hipótesis H4a y H4b se fijaron antes de ver los resultados de 2026 (T20).

| Hipótesis | Evidencia | Fuente | Veredicto |
|---|---|---|---|
| **H5**: alguna variable adicional disponible al convocar mejora el AUC (IC 95 % > 0 en 2022, 2023 y 2024, sin bajar la precisión en el 10 % superior) | Solo el texto de la descripción del ítem: +0.0103, +0.0145, +0.0139. Historia CUBSO/zona pasa sola pero no aporta junto al texto. Monto relativo, competencia e hiperparámetros: IC con cero. En 2026: 0.6883 [0.6705, 0.7073] frente a 0.6748; ΔAUC +0.0135 [+0.0102, +0.0166]; precisión top 10 % 37.6 %; 2.66 revisiones por desierto | `results/h4/` | **Confirmada para el texto** |

La regla de H5 se fijó antes de ver resultados y 2026 se usó una sola vez. La carpeta de resultados conserva el nombre `h4`.

## Cifras para citar

**Datos (T01).** 574,687 procesos en 2018–2026 (partes parciales excluidas). Tasa de desierto por cohorte entre 16.4 % (2018) y 19.7 % (2022); 17.1 % en 2026 (56,729 procesos).

**Calidad de fechas (T02).** En 2018–2026, máximo de convocatorias en fin de semana: 0.44 % (2020, contratados); `dias_prop` negativo: máximo 0.01 % (2026, desiertos). Umbral de falla del control: 1 %.

**Rendimiento por año (T04, entrenamiento 2019..año−1).**

| Año de prueba | Regla | Logística | GBM | GBM + historia |
|---|---|---|---|---|
| 2021 | 0.6732 | 0.6885 | 0.7184 | 0.7260 |
| 2022 | 0.6691 | 0.6768 | 0.7031 | 0.7095 |
| 2023 | 0.6515 | 0.6680 | 0.7111 | 0.7130 |
| 2024 | 0.6424 | 0.6675 | 0.7018 | 0.7090 |
| 2025 | 0.5689 | 0.5798 | 0.6484 | 0.6585 |

**Prueba fuera de tiempo 2026, enero–septiembre, n = 49,556, tasa de desierto 17.51 % (T19).**

| Modelo | Entrenamiento | AUC [IC] | Precisión en el 10 % superior | Procesos revisados por desierto |
|---|---|---|---|---|
| GBM + historia (A) | 2019–2024 | 0.6593 [0.6427, 0.6765] | 0.3487 | 2.87 |
| GBM + historia (B) | 2019–2025 | 0.6748 [0.6561, 0.6954] | 0.3554 | 2.81 |
| Regla (B) | 2019–2025 | 0.6075 [0.5877, 0.6276] | 0.2387 | 4.19 |
| Logística (B) | 2019–2025 | 0.6237 [0.6038, 0.6429] | 0.2753 | 3.63 |

Reentrenar con 2025 mejora las cuatro familias: +0.0155 (GBM con historia), +0.0177 (GBM sin historia), +0.0242 (regla), +0.0169 (logística), todos con IC que excluye cero. Al azar habría que revisar 1/0.1751 ≈ 5.7 procesos por desierto.

**Cambio de régimen (T06, T22, T23).** La nueva Ley General de Contrataciones Públicas (Ley 32069) entró en vigencia el 22 de abril de 2025. En 2026, el 58.4 % de los procesos tiene un tipo no visto en 2019–2024; solo 1 de 56,729 no se vio en 2019–2025. Excluir abril de 2025 cambia el AUC del GBM con historia de 0.6585 a 0.6550.

**Recuperación parcial.** El AUC en 2026 (0.6748) supera al de 2025 (0.6585) pero no vuelve al rango 0.70–0.73 de 2021–2024. Con 2025 en el entrenamiento ya no quedan tipos desconocidos, así que esa brecha no se explica por tipos nuevos. La causa no está identificada.

## Advertencias para la redacción

1. No escribir "alta capacidad predictiva". El resultado es modesto y estable solo dentro de un régimen.
2. La captura top 10 % de la regla tiene IC que a veces no contiene la estimación puntual (por empates, T04). No usar esa métrica como evidencia para la regla; usar AUC y precisión.
3. Las probabilidades no están calibradas (pendiente en 2025 de 0.36–0.40); presentar el resultado como ranking de riesgo.
4. En obras el GBM no mejora a la regla (subgrupos, 2024–25); decirlo.
5. Octubre y noviembre de 2026 quedan fuera por etiquetas sin madurar (la tasa cae a 15.1 % y 12.2 %). El AUC de esos meses no baja (T21), así que el corte no favorece al modelo.
6. La causa de la recuperación parcial en 2026 es una pregunta abierta, no un resultado.
