# Bloque H4: plan fijado antes de ver resultados (versión 2, con correcciones del autor)

- Fijado el 2026-12-16. La versión 1 se fijó y lanzó el mismo día. Al llegar las correcciones se detuvo: solo había escrito la grilla E (validación interna 2021) y su log. Ambos archivos se borraron sin abrirse. No se vio ningún resultado de ventanas ni de 2026.
- Código: `src/oece_leak/h4_features.py` (variables) y `src/oece_leak/h4.py` (corrida).
- Pruebas: `tests/test_h4.py`.
- Salidas solo en `results/h4/`.

## Línea base

La línea base es la configuración actual: GBM control oficial + historia de entidad (`ent_tasa`, `ent_n`), con CUBSO top-200 y 3 semillas (0, 1, 2) promediadas. Es la misma de T04 (GBM_B+historia) y de T19 B.

## Años de decisión (nunca 2026)

Se evalúa por año, entrenando 2019..año−1, igual que en T04:

| Año de prueba | Entrenamiento | Papel |
|---|---|---|
| 2022 | 2019–2021 | decide |
| 2023 | 2019–2022 | decide |
| 2024 | 2019–2023 | decide |
| 2025 | 2019–2024 | solo descriptivo, no decide (cambio de régimen de abril 2025) |

Datos:
- `procesos_full.parquet` (2018–2025), el mismo de T04.
- Para las variables de conteo y de monto se usan además todas las convocatorias de las tablas crudas 2018–2025: contratados, desiertos y parciales.

Las ventanas comparten años de entrenamiento: las tres pruebas NO son independientes. Exigir IC95 > 0 en las tres no equivale a tres replicaciones independientes.

## Regla de adopción de una candidata

Se adopta solo si cumple las dos condiciones:
1. **Métrica primaria (AUC):** el ΔAUC pareado (candidata − línea base), con bootstrap por entidad (B = 1000, semilla 0), tiene límite inferior del IC95 > 0 en 2022, 2023 y 2024.
2. **Métrica secundaria (precisión en el 10 % superior):** la candidata NO baja la precisión en el 10 % superior (estimación puntual, candidata < línea base) en 2 o más de esos 3 años. Si sube el AUC pero baja esta precisión en ≥ 2 años, no se adopta y se anota.

Se registran todas las candidatas, también las que fallan.

## Candidatas (máximo 6 configuraciones, contando la unión)

1. **A:** línea base + historia por CUBSO (`cub_tasa`, `cub_n`) y por departamento×objeto (`dobj_tasa`, `dobj_n`). Son la tasa de desiertos y el nº de procesos etiquetados del AÑO CALENDARIO ANTERIOR, con el mismo esquema que `historia_entidad`.
2. **B:** línea base + `monto_rel` = log1p(monto) − mediana de log1p(monto) de su CUBSO en el año calendario anterior. La mediana se toma sobre todas las convocatorias de ese año; si el CUBSO no tuvo convocatorias, queda NaN.
3. **C:** línea base + `txt_score`, un puntaje de texto sobre `descripcion_item` del primer ítem.
   - Normalización: minúsculas, se eliminan los caracteres no ASCII y queda solo letras.
   - TF-IDF de palabras 1-2, min_df=5, máx. 200 000 términos, sublinear_tf.
   - El vectorizador y la logística (C=1, liblinear) se ajustan SOLO con los años de entrenamiento.
   - Puntaje de entrenamiento fuera de muestra: GroupKFold de 5 pliegues por entidad. Ni la propia fila ni otra de su entidad aportan a su puntaje.
   - Puntaje de prueba: modelo ajustado con todo el entrenamiento.
   - **Control previo obligatorio:** se ejecuta antes de evaluar C y sin ningún modelo.
     - A nivel de proceso y por año (2019–2025), se compara entre desiertos y contratados la distribución de longitud (percentiles) de `descripcion_proceso` y `descripcion_item`.
     - También se compara la fracción de textos con longitud exactamente 250 y 300. Por el diagnóstico previo se añade 490, el corte observado en ambas tablas.
     - Si alguna fracción difiere por clase en más de 10 puntos porcentuales en algún año, C se descarta y no se evalúa, porque sería un recorte distinto por tabla y no señal.
4. **D:** línea base + `comp28`, el nº de convocatorias (todas, con cualquier resultado) del mismo CUBSO y departamento con fecha en [fecha − 28 días, fecha). Es estrictamente anterior: el mismo día no cuenta.
5. **E:** hiperparámetros.
   - Grilla 2×2×2: learning_rate {0.06, 0.10} × max_depth {None, 6} × min_samples_leaf {20, 100}. max_iter 250 y la parada temprana quedan como en el control.
   - La combinación se elige con validación interna: entrenar 2019–2020 y quedarse con el mayor AUC en 2021, que es anterior a todos los años de decisión (3 semillas).
   - La combinación elegida pasa por 2022/2023/2024 como UNA configuración.
   - Si gana la del control, E = línea base y no se adopta.
   - Nota para el informe: aunque la elección no usa 2022–2024, el ΔAUC de E en esos años puede quedar optimista. 2021 está en todos los entrenamientos, cercano en el tiempo, y E se valida en esos mismos años. La cifra honesta de E es la de 2026.
6. **Unión** (obligatoria si se adoptan ≥ 2 candidatas, antes de tocar 2026):
   - Todas las adoptadas juntas, evaluadas en 2022, 2023 y 2024 (y 2025 descriptivo) frente a la línea base.
   - También se compara pareada frente a la **mejor candidata individual**: la adoptada con mayor ΔAUC promedio en 2022–2024.
   - La unión se queda solo si su ΔAUC pareado frente a la mejor individual tiene IC95 inferior > 0 en los tres años; si no, se queda la individual. Se reportan ambas.

Toda variable nueva usa solo información anterior a `fecha_convocatoria`, pasa por `asegurar_sin_fuga` y tiene pruebas en `tests/test_h4.py`. Las pruebas verifican:
- que las variables no cambien al alterar datos posteriores;
- que el puntaje de texto no cambie al alterar la etiqueta de su propia fila o de su entidad.

## Configuración final y prueba 2026 (una sola vez)

Configuración final según el número de candidatas adoptadas:
- ninguna: la línea base; la prueba 2026 reproduce T19 B y se dice tal cual;
- una: esa candidata;
- dos o más: la unión o la mejor individual, según la regla anterior.

Prueba única:
- Entrenar 2019–2025 con `procesos_full_2026.parquet`, el mismo de T19, y probar ene–sep 2026.
- Se reporta:
  - AUC con IC95;
  - AP;
  - precisión en el 10 % superior, con IC;
  - carga de revisión en el top 10 %;
  - ΔAUC pareado frente a la línea base recalculada, que debe dar 0.6748 = T19 B.
- La fase 2026 corre automáticamente tras la decisión, lee la decisión de un archivo y se niega a correr de nuevo si su salida ya existe.

## Diagnóstico previo (sin AUC)

La codificación del texto es igual en CONVOCATORIAS y DESIERTOS de cada año, y ambas tablas están truncadas a 490 caracteres:

| Año | % no ASCII, CONVOCATORIAS | % no ASCII, DESIERTOS |
|---|---|---|
| 2019 | 51.1 % | 49.7 % |
| 2022 | 53.1 % | 51.9 % |
| 2025 | 60.0 % | 58.8 % |
