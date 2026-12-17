# CAPÍTULO I. PLANTEAMIENTO DEL PROBLEMA

**Título provisional:** Predicción de procesos de selección desiertos en la contratación pública peruana con validación temporal estricta y auditoría de fugas de datos (OECE/SEACE, 2018–2026)

**Autor:** Rommel Chambi · **Asesor:** [pendiente de confirmar] · Escuela Profesional de Ingeniería de Sistemas, Universidad Nacional de San Agustín de Arequipa

> Borrador 1. Las cifras vienen de `results/TABLAS_FINALES.md` (tabla entre paréntesis). Los datos citados de la normativa tienen su fuente al final del capítulo.

---

## 1.1 Realidad problemática

En el Perú, las entidades públicas registran sus procesos de selección en el Sistema Electrónico de Contrataciones del Estado (SEACE). El Organismo Especializado para las Contrataciones Públicas Eficientes (OECE) publica estos registros como datos abiertos, en tablas separadas por tema: convocatorias, procesos desiertos, adjudicaciones, contratos, entre otras. Entre 2018 y 2026 hay 574,687 procesos analizables, con una tasa de desierto que oscila entre 16.4 % y 19.7 % según el año (T01).

Un proceso se declara **desierto** cuando termina sin adjudicar ninguno de sus ítems. Eso suele obligar a la entidad a repetir la convocatoria, con el tiempo y el costo administrativo que eso implica. Poder anticipar qué procesos tienen más riesgo de quedar desiertos permitiría a un equipo de supervisión priorizar qué convocatorias revisar primero.

En este trabajo se encontraron dos obstáculos para construir ese tipo de modelo con datos públicos:

1. **Las tablas del portal se publican con criterios distintos entre sí.** Los campos, los formatos de fecha y los vacíos no son homogéneos entre archivos ni entre años. En este trabajo, por ejemplo, CONVOCATORIAS usa fechas en formato ISO (`2026-10-13`) y DESIERTOS usa `dd/mm/yyyy`. Leer ambas con el mismo formato mueve día y mes de lugar y produce variables aparentemente muy predictivas que no existen.
2. **El marco normativo cambió.** La Ley 32069, Ley General de Contrataciones Públicas, derogó la Ley 30225 y entró en vigencia el 22 de abril de 2025 (ver fuentes). Desde esa fecha aparecen tipos de proceso que antes no existían, y un modelo entrenado con los años anteriores deja de ver la población para la que fue entrenado.

Estos dos hechos hacen que un modelo con buen desempeño aparente en validación interna pueda ser un error de procesamiento, o un modelo que ya no corresponde al régimen vigente. Este trabajo evalúa esa posibilidad de forma explícita.

## 1.2 Formulación del problema

**Problema general.** ¿Qué tan bien se puede predecir, al momento de la convocatoria, que un proceso de selección de la contratación pública peruana quedará desierto, cuando la evaluación usa validación temporal estricta y se audita la ausencia de fugas de datos entre las tablas del portal?

**Problemas específicos.**

1. ¿Qué campos o tratamientos de los datos del portal filtran la etiqueta o inflan artificialmente el desempeño?
2. ¿Supera un modelo de aprendizaje automático (GBM) a una regla simple basada en la tasa histórica por tipo de proceso y objeto, y a una regresión logística?
3. ¿Se mantiene el desempeño entre años consecutivos, y qué ocurre con el cambio de régimen normativo de 2025?
4. ¿Cuántos procesos debe revisar una entidad supervisora por cada desierto detectado al usar el modelo para priorizar?
5. ¿Qué información adicional, disponible al convocar, mejora el modelo de forma robusta?

## 1.3 Objetivos

**Objetivo general.** Evaluar con validación temporal estricta el desempeño de modelos predictivos de procesos desiertos sobre los datos abiertos del OECE (2018–2026), y auditar las fugas de datos que pueden inflar ese desempeño.

**Objetivos específicos.**

1. Construir una tabla a nivel de proceso con etiqueta de desierto, que use solo información disponible al convocar, e implementar un control automático de calidad de fechas.
2. Medir mediante ablación qué variables y qué errores de lectura producen fugas o inflación del desempeño.
3. Comparar una regla de base, una regresión logística y un GBM mediante validación de origen móvil (*rolling-origin*), con intervalos de confianza por entidad.
4. Cuantificar el efecto del cambio de régimen de 2025 y probar fuera de tiempo, con datos de 2026, si reentrenar recupera el desempeño.
5. Expresar el resultado como carga de revisión (procesos revisados por desierto detectado) y como importancia por grupos de variables.
6. Evaluar, con un protocolo fijado antes de ver resultados, variables adicionales disponibles al convocar (historia por catálogo y zona, monto relativo, competencia, texto de la descripción e hiperparámetros).
7. Entregar el pipeline como herramienta reproducible (línea de comandos y servicio web).

## 1.4 Hipótesis

Las hipótesis están declaradas tal como se contrastaron. La hipótesis H1 se reformuló después de detectar un error de procesamiento propio, y la versión original se informa como refutada (resultados en `RESULTADOS_FINALES.md`).

- **H1 (original, refutada).** Las tablas del portal contienen artefactos que inflan el AUC en al menos 0.15. Con fechas correctas, la diferencia es +0.0014 (T03).
- **H1 (reformulada, confirmada).** (a) Existe un campo estructural que filtra la etiqueta. (b) Una lectura inconsistente de formatos de fecha infla el AUC en más de 0.15 y no generaliza fuera de tiempo.
- **H2 (confirmada).** El GBM supera a la regla y a la logística, con diferencia pareada de AUC cuyo IC 95 % excluye cero.
- **H3 (no se cumple por 2025).** El AUC cambia a lo sumo 0.03 entre años consecutivos.
- **H4 (fijada antes de ver 2026; rechazada).** (a) AUC del modelo reentrenado con 2025 ≥ 0.66 en 2026. (b) La mejora del modelo reentrenado sobre el no reentrenado es ≥ 0.03.
- **H5 (fijada antes de ver resultados; confirmada para el texto).** Al menos una variable adicional disponible al convocar mejora el AUC con IC 95 % > 0 en 2022, 2023 y 2024, sin reducir la precisión en el 10 % superior. Solo el puntaje de texto de la descripción del ítem cumplió la regla; en 2026 el AUC pasó de 0.6748 a 0.6883 (`results/h4/`).

## 1.5 Variables

| Tipo | Variable | Definición |
|---|---|---|
| Dependiente | Desierto | 1 si el proceso se declaró desierto en su totalidad; 0 si se contrató. Los procesos que aparecen en ambas tablas (parciales) se excluyen |
| Independientes | Tipo de proceso, objeto, sistema de contratación | Conocidas al convocar |
| | CUBSO | Clasificador del ítem: las 200 categorías más frecuentes del entrenamiento y una categoría "otro" |
| | Monto y número de ítems | Logaritmo del monto referencial (log1p) y número de ítems del proceso |
| | Entidad y territorio | Tipo de entidad y departamento |
| | Mes | Mes de la fecha de convocatoria |
| | Historia de la entidad | Tasa de desierto de la entidad en el año calendario anterior (ya resuelto) y número de procesos de ese año |
| | Puntaje de texto (H5) | Puntaje de un clasificador TF-IDF sobre la descripción del ítem, ajustado solo con los años de entrenamiento y calculado fuera de muestra |
| Control | Año de la prueba | Define el bloque de validación temporal |

No se usan como predictoras las tablas posteriores a la convocatoria (ofertantes, adjudicaciones, contratos), porque contienen información posterior al evento.

## 1.6 Viabilidad

- **Datos:** públicos, abiertos y descargables sin costo desde el portal del OECE.
- **Técnica:** pandas y scikit-learn; la ejecución completa corre en un computador personal.
- **Temporal:** los datos cubren hasta noviembre de 2026; el análisis ya tiene prueba fuera de tiempo con 2026.
- **Validación:** no requiere expertos externos, porque la etiqueta es un hecho registrado (el proceso se declaró desierto o no).

## 1.7 Justificación

**Metodológica.** Muestra, con una ablación pareada, que un error de lectura de fechas basta para llevar el AUC de 0.70 a 0.89 en validación interna y que el efecto desaparece al probar en años posteriores. El mismo resultado puede servir como lista de verificación a quien trabaje con estos datos.

**Práctica.** Convierte el resultado en una cifra operativa: con el modelo, al revisar el 10 % de procesos de mayor riesgo en 2026 se necesitan 2.81 revisiones por desierto detectado, frente a 5.7 al azar (T19); con el texto de la descripción (H5), 2.66.

**Científica.** Hasta donde se revisó, no se identificó una evaluación peruana de procesos desiertos con validación temporal estricta y auditoría de fugas entre tablas. Esta afirmación se basa en una búsqueda que leyó resúmenes y no incluyó repositorios de código; debe actualizarse antes de la defensa.

## 1.8 Alcance y limitaciones

**Alcance.** Procesos de selección registrados entre 2018 y noviembre de 2026; predicción al momento de la convocatoria; unidad de análisis: proceso.

**Limitaciones.**

1. El desempeño es modesto: AUC de 0.70–0.73 en años del mismo régimen y 0.6748 en 2026 (T19), 0.6883 con el texto de la descripción (H5). El modelo sirve para priorizar la revisión, no para decidir.
2. Las probabilidades no están calibradas, sobre todo después del cambio de régimen; el resultado se presenta como un ranking.
3. En obras, el GBM no mejora a la regla.
4. Octubre y noviembre de 2026 se excluyen de la prueba porque las etiquetas aún no maduran.
5. La causa de la recuperación solo parcial en 2026 no está identificada.
6. Se conoce el cambio normativo en su fecha, pero no se mide su efecto causal sobre la tasa de desiertos.

## 1.9 Línea, tipo y nivel de investigación

[Completar con la línea de investigación de la Escuela y los términos exactos del reglamento de la UNSA.] Propuesta: investigación aplicada, de nivel explicativo-predictivo, con diseño no experimental longitudinal.

## 1.10 Técnicas e instrumentos

Descarga y consolidación de tablas abiertas; control automático de calidad de fechas; validación de origen móvil; representación TF-IDF del texto de la descripción; bootstrap agrupado por entidad (B = 1000, 3 semillas); diferencias pareadas de AUC; valores de Shapley exactos por grupos de variables; calibración isotónica.

## 1.11 Cronograma

[Pendiente: completar con las fechas de la UNSA y del asesor.]

---

## Fuentes de las afirmaciones normativas (verificadas el 2026-12-15)

- Ley 32069, publicada el 24 de junio de 2024; reglamento (DS 009-2025-EF) publicado el 22 de enero de 2025; vigencia desde el 22 de abril de 2025: https://lpderecho.pe/ley-general-de-contrataciones-publicas-actualizada/
- La Ley 32069 derogó la Ley 30225, vigente desde 2016: https://cms.law/en/per/publication/luces-y-sombras-de-la-nueva-ley-general-de-contrataciones-publicas-y-su-reglamento
- Los procedimientos iniciados antes de la vigencia se rigen por las normas vigentes al convocarse: https://elperuano.pe/noticia/246306-publican-nueva-ley-de-contrataciones-del-estado
- El 21 de abril de 2025, último día de la ley anterior, se registraron 2,135 convocatorias en un solo día: https://gestion.pe/economia/seace-nuevo-regimen-de-contrataciones-inicia-con-68-procedimientos-registrados-licitacion-publica-subasta-contratacion-entidades-del-estado-noticia/

*Pendiente para el Capítulo II:* antecedentes y estado del arte con referencias verificadas una por una (DOI), marco conceptual (desierto, validación temporal, fuga de datos, GBM, AUC) y descripción del marco normativo.
