# CONCLUSIONES

Autor: Rommel Chambi · Borrador 1 · 16 de diciembre de 2026

**Primera.** Con los datos abiertos del OECE (2018–2026, 574,687 procesos) es posible ordenar los procesos de selección por su riesgo de quedar desiertos usando solo información disponible al momento de la convocatoria. El desempeño es modesto pero consistente: en los años de un mismo régimen normativo (2021–2024), el AUC del mejor modelo estuvo entre 0.709 y 0.726, y la configuración final alcanzó 0.6883 [0.6705, 0.7073] en la prueba fuera de tiempo de enero a septiembre de 2026.

**Segunda.** Las tablas del portal contienen trampas que producen desempeños aparentes sin valor predictivo real (H1 reformulada, confirmada). El campo `tipocompra` revela la tabla de origen y da un AUC de 1.000. Leer las fechas de CONVOCATORIAS con día y mes invertidos sube el AUC de 0.700 a 0.891 dentro del periodo, pero el efecto se invierte fuera de él (−0.025 en 2024–2025). La hipótesis original, que atribuía a las tablas un aporte predictivo alto, se refutó: el AUC de 0.88 provenía de un error de lectura del propio autor. Un control automático de calidad de fechas detecta ese error antes de entrenar.

**Tercera.** El GBM supera a la regla de tasas históricas y a la regresión logística en todos los años de prueba (H2, confirmada). La diferencia agrupada frente a la regla es de +0.0580 [+0.0515, +0.0649], y la historia de la entidad en el año anterior añade +0.0066 [+0.0044, +0.0086].

**Cuarta.** El desempeño es estable dentro de un mismo régimen normativo, pero no a través del cambio de 2025 (H3, no se cumple). Con la entrada en vigor de la Ley 32069 el 22 de abril de 2025 aparecieron tipos de proceso nuevos que llegaron al 64 % de las convocatorias, y el AUC cayó a 0.658. En los tipos ya conocidos el modelo mantuvo 0.674. El AUC mensual ya bajaba en marzo y abril, por lo que el cambio de régimen explica la mayor parte de la caída, pero no toda.

**Quinta.** Reentrenar con los datos del nuevo régimen recupera solo parte del desempeño (H4, no confirmada con su intervalo). En 2026 el AUC subió de 0.659 a 0.675 al incluir 2025, una mejora de +0.0155 frente a la de +0.03 fijada de antemano, y no regresó al rango de 2021–2024. Como casi ningún proceso de 2026 tiene un tipo desconocido, la brecha restante no se explica por tipos nuevos y queda como pregunta abierta.

**Sexta.** De cinco mejoras evaluadas con un protocolo fijado antes de ver resultados, solo el texto de la descripción del ítem mejoró el modelo de forma robusta (H5, confirmada para el texto): +0.0135 [+0.0102, +0.0166] en 2026. Las variables estructuradas adicionales (historia por catálogo y zona, monto relativo, competencia) e hiperparámetros no aportaron de forma consistente. Los campos estructurados de la convocatoria parecen estar cerca de su techo predictivo, y la información que queda está en el texto libre.

**Séptima.** Como herramienta de priorización, el modelo reduce a la mitad el esfuerzo de revisión. En 2026, revisando el 10 % de procesos de mayor riesgo, la configuración final encuentra un desierto cada 2.66 revisiones, frente a 5.71 al azar, con una precisión de 37.6 % frente a una tasa base de 17.5 %. Las probabilidades no están calibradas tras el cambio de régimen, por lo que el resultado debe usarse como ranking y no como probabilidad.

**Octava.** El trabajo se entrega como un producto reproducible: un paquete de Python con línea de comandos, un servicio web en Docker y 29 pruebas automáticas, una de las cuales falla a propósito ante la lectura errónea de fechas. Todo el análisis se regenera con una sola orden en 115.2 minutos, y una corrida independiente reprodujo los 26 archivos de resultados sin diferencias.

# RECOMENDACIONES

**Al OECE.**

1. Publicar todas las tablas del portal con un mismo formato de fecha y documentarlo en el diccionario de datos, que hoy declara formatos distintos para CONVOCATORIAS y DESIERTOS.
2. Homologar los nombres y el contenido de los campos comunes entre tablas, como `tipocompra` y `tipo_compra`, o advertir en el diccionario cuándo un campo no es comparable.
3. Publicar una tabla de equivalencias entre los tipos de proceso de la Ley 30225 y los de la Ley 32069, para que los análisis puedan seguir la continuidad entre regímenes.

**A las entidades y órganos de control.**

4. Usar el ranking como apoyo para decidir qué convocatorias revisar antes de publicarlas, no como criterio de sanción ni de adjudicación.
5. Revisar con especial cuidado las obras y consultorías de obra, donde el modelo rinde menos y la regla simple es igual de útil.

**A quienes trabajen con estos datos.**

6. Leer cada tabla con su formato de fecha explícito y aplicar un control automático (fines de semana y plazos negativos) antes de entrenar.
7. Evaluar siempre fuera de tiempo, con cortes por año, y no con particiones aleatorias, que esconden los cambios de régimen.
8. Desconfiar de desempeños muy altos: comprobar con una ablación que no dependen de un campo que delata la tabla de origen.

**Para trabajos futuros.**

9. Verificar con la cohorte de 2027 si el AUC vuelve al rango de 2021–2024 al acumularse datos del nuevo régimen.
10. Ejecutar la segunda ronda de mejora ya preinscrita (`PREREGISTRO_ronda2.md`): el texto de `descripcion_proceso`, embeddings en lugar de TF-IDF y XGBoost, evaluados una sola vez en octubre–diciembre de 2026 y después en 2027, ventanas que aún no se han usado.
11. Investigar las causas de la brecha restante en 2026 y del menor desempeño en obras, que probablemente dependen de información no publicada en la convocatoria, como el realismo del valor referencial frente al mercado.
12. Reentrenar el modelo del producto cada año, porque el vocabulario de las descripciones cambia con el tiempo.
