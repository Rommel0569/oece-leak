# Notas de datos y configuración (generadas el 2026-12-15)

## Control oficial del GBM
- HistGradientBoosting, max_iter=250, learning_rate=0.06, CUBSO del primer ítem top-200 (+OTRO), mes numérico,
  variables: tipoentidad, objetocontractual, sistema_contratacion, tipoprocesoseleccion, departamento_item, CUBSO,
  log1p(monto), n_items, mes. Sin historia de entidad.
- Parada temprana: early_stopping=True, validation_fraction=0.1 (10 % aleatorio del entrenamiento; nunca datos
  de validación 2021 ni de prueba).
- Split 2019-20 -> 2022-23: AUC prueba 0.6942 (semilla 0), rango 0.6929-0.6942 (semillas 0-2).
  Referencia externa: 0.698 (otro pipeline). Desfase <= 0.0054 (0.0038 con la semilla 0). Sin más variantes.
- Sin parada temprana la misma configuración dio 0.6926 (desfase 0.0054).

## Tasa de desierto por mes de convocatoria (2024-2025)
- No hay caída hacia el final de 2025: no se excluye ningún mes.
- Enero y febrero tienen tasas bajas (ene-24 11.8 %, feb-24 16.0 %, ene-25 10.2 %, feb-25 11.7 %), con pocos
  procesos en enero (~1,000): estacionalidad, no registro tardío.
- Diciembre de 2025: 21.2 %, algo sobre el rango histórico 16-20 %.
- Tasas anuales: 2024 16.6 %, 2025 17.2 %.

## Fechas
- DESIERTOS no trae fecha de declaración de desierto (ni el Diccionario la describe).
- Fecha de presentación de propuestas en desiertos: mediana 11 días tras la convocatoria; vacía en 3.0 % de
  desiertos vs 11.5 % de contratados (artefacto de tabla: se usa SOLO para fechar el resultado de un previo
  desierto, nunca como predictor).
