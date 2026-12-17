# Preinscripción de la segunda ronda de mejora (ronda 2)

Autor: Rommel Chambi · Fijado el 16 de diciembre de 2026, **antes** de existir los datos de prueba.

Este documento fija las candidatas, las reglas y la ventana de prueba de la siguiente ronda. No se cambia después de ver resultados. Si algo se cambia, se anota aquí con fecha y motivo, y la ronda pasa a ser exploratoria.

## Cuándo ejecutar

- **Prueba A:** octubre a diciembre de 2026, cuando sus etiquetas maduren. Criterio de madurez: que la tasa de desiertos mensual de esos meses esté dentro del rango 15–20 % observado en enero–septiembre de 2026 (T21). Estimado: marzo de 2027.
- **Prueba B:** 2027 completo, cuando sus etiquetas maduren (estimado: marzo de 2028).

Enero–septiembre de 2026 **no** se usa como prueba: ya se usó en H4 y H5.

## Referencia

Configuración final de H5: GBM + historia de entidad + puntaje de texto de `descripcion_item` (TF-IDF + logística), hiperparámetros del control.

## Candidatas (máximo 3, más su unión)

1. **P: texto del proceso.** Puntaje TF-IDF de `descripcion_proceso`, construido igual que el de `descripcion_item` (fuera de muestra, GroupKFold por entidad).
2. **E: embeddings del texto.** Reemplazar TF-IDF por un modelo de embeddings multilingüe abierto y fijado por versión, sobre `descripcion_item`. Puntaje fuera de muestra igual que arriba.
3. **X: XGBoost.** Misma tabla de variables que la referencia, con XGBoost en lugar de HistGradientBoosting. Hiperparámetros elegidos solo con 2022–2024.

## Reglas de decisión

- Las decisiones se toman con 2022, 2023, 2024 y 2025 (entrenar 2019..año−1). 2025 ahora también decide, porque ya hay datos del nuevo régimen para entrenar en 2026.
- Se adopta una candidata solo si su ΔAUC pareado frente a la referencia tiene IC 95 % > 0 (bootstrap por entidad, B = 1000, 3 semillas) en los cuatro años, y no reduce la precisión en el 10 % superior en dos o más de ellos.
- La unión de las adoptadas debe superar a la mejor individual con IC > 0 en al menos tres de los cuatro años; si no, se queda la individual.
- Control obligatorio para P: la longitud y la fracción de textos recortados de `descripcion_proceso` no pueden diferir por clase en más de 10 puntos en ningún año.
- Control obligatorio para E: el modelo de embeddings no se ajusta con los datos de prueba.

## Evaluación final

- Una sola vez en la prueba A y otra en la prueba B, con la configuración elegida, entrenando con todo lo anterior a cada prueba.
- Se reportan AUC con IC, AP, precisión en el 10 % superior y carga de revisión, frente a la referencia en la misma ventana.
- Hipótesis fijada: la configuración elegida supera a la referencia con ΔAUC pareado IC 95 % > 0 en la prueba A. Si no se adopta ninguna candidata, se reporta así.
- El script se niega a repetir cada prueba.

## Prompt para el asistente (pegar cuando maduren las etiquetas)

```
Ronda 2 de mejora, según tesis/PREREGISTRO_ronda2.md. Léelo completo antes de empezar y no cambies ninguna regla. Salidas solo en results/ronda2/. No modifiques resultados existentes.

0. Descarga CONVOCATORIAS y DESIERTOS 2026 actualizados. Verifica la madurez de oct–dic 2026 con el criterio del documento y repórtala. Si no se cumple, detente y avísame.
1. Implementa las candidatas P, E y X tal como están descritas, con asegurar_sin_fuga y pruebas que verifiquen que no usan información posterior.
2. Corre los controles obligatorios de P y E.
3. Evalúa cada candidata en 2022, 2023, 2024 y 2025 con las reglas del documento. Registra todas, también las que fallen.
4. Evalúa la unión si corresponde.
5. Una sola evaluación en oct–dic 2026 con la configuración elegida, frente a la referencia H5 en la misma ventana.
6. Si se adopta algo, reentrena el modelo del producto con datos hasta el último mes maduro, actualiza README y metadatos, corre pytest y Docker, y etiqueta la versión.
Reporta cada punto por separado, con tiempos de cómputo.
```
