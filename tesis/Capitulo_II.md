# CAPÍTULO II. MARCO TEÓRICO

Autor: Rommel Chambi · Borrador 1 · 16 de diciembre de 2026

> Las referencias llevan su DOI comprobado. Las marcadas "(no leído en su totalidad)" se revisaron solo por su resumen o registro: antes de la versión final hay que leerlas completas o limitar lo que se dice de ellas a su resumen. Las demás se leyeron en texto completo.

## 2.1 Antecedentes de la investigación

### 2.1.1 Antecedentes internacionales

El aprendizaje automático se ha aplicado a la contratación pública sobre todo para detectar corrupción, sobrecostos y colusión, y casi siempre con particiones aleatorias de los datos. Una revisión sistemática de métodos basados en datos para fraude, corrupción y colusión en contratación pública confirma que el campo creció rápido, pero con objetivos y validaciones muy heterogéneos ([Lyra 2022](https://doi.org/10.1007/s41109-022-00523-6) (no leído en su totalidad)).

El antecedente más cercano en diseño es el sistema de alerta temprana de Colombia. Con los contratos del SECOP entre 2011 y 2015, Gallego, Rivero y Martínez entrenaron una regresión logística con lasso y un GBM para predecir investigaciones de la Contraloría, incumplimientos de contrato y prórrogas en tiempo o dinero. El GBM superó al lasso en todos los escenarios, con AUC de 0.785 a 0.912 en una muestra de reserva tomada al azar (75/25) ([Gallego 2021](https://doi.org/10.1016/j.ijforecast.2020.06.006)). Los autores plantean los puntajes como un ranking para decidir qué contratos auditar, por lo que miden la precisión entre los K primeros, y advierten del problema de etiquetas selectivas: la Contraloría solo investiga lo que decide mirar. Su validación, sin embargo, no separa los años.

El mismo grupo llevó la idea a una herramienta en uso. VigIA, construida para la Veeduría Distrital de Bogotá con 87,027 contratos del SECOP II, predice sobrecostos y retrasos con bosques aleatorios y alcanza un AUC de 0.943 para sobrecostos con una partición 70/30, sin validación temporal ([Salazar 2024](https://doi.org/10.1017/dap.2024.83)). Un dato relevante para este trabajo es que su modelo de intervención temprana, que usa solo información disponible antes de firmar el contrato, rinde claramente peor que el modelo con información completa: la información disponible al inicio del proceso tiene un techo más bajo.

Los indicadores de riesgo o "banderas rojas" son la otra gran línea. Fazekas y Kocsis propusieron la oferta única en mercados competitivos como indicador objetivo de corrupción y un índice compuesto de banderas rojas comparable entre países europeos ([Fazekas 2017](https://doi.org/10.1017/S0007123417000461) (no leído en su totalidad)). Decarolis y Giorgiantonio evaluaron esas banderas con 12,786 contratos de obras viales italianas de 2009 a 2015. Los bosques aleatorios superaron con amplitud a los modelos lineales, y las banderas más vigiladas, como la urgencia o la duración de la publicidad, resultaron asociadas negativamente con el riesgo de corrupción ([Decarolis 2022](https://doi.org/10.1140/epjds/s13688-022-00325-x)). Las variables que la autoridad no tendría al momento de decidir mejoraron solo al bosque aleatorio, lo que muestra cómo el desempeño depende de qué información se considera disponible.

El texto de las convocatorias también se ha usado para predecir su resultado. Con 333,832 avisos del portal europeo TED de 2011 a 2018, Acikalin y colaboradores predijeron, solo a partir de la descripción de la convocatoria, el número de ofertas, si habría una sola oferta y si el precio final superaría al estimado, con modelos de lenguaje multilingües ([Acikalin 2023](https://doi.org/10.1017/S135132492300030X)). Para la oferta única obtuvieron una precisión de 0.606 con una exhaustividad de 0.340. El trabajo no precisa si la partición fue aleatoria o temporal. Es el antecedente directo de la hipótesis H5: que la redacción de la convocatoria contiene información sobre su resultado.

### 2.1.2 Antecedentes nacionales

El fenómeno del desierto ya preocupaba al regulador hace más de una década. Un estudio del OSCE con datos del SEACE de 2007 a 2010 encontró que entre 14.3 % y 16.8 % de los ítems del procedimiento clásico se declaraban desiertos ([OSCE 2011](https://cdn.www.gob.pe/uploads/document/file/898347/Estudio_desiertos_PUBLICACION220200630-20479-kw5v8z.pdf)). En una muestra de 1,212 ítems desiertos de 2009 y 2010, el 45 % no tuvo propuestas válidas, el 26 % no tuvo postores y el 27 % no tuvo participantes registrados. El estudio atribuyó cerca del 71 % de los casos a las bases, en especial a los requisitos técnicos mínimos y los factores de evaluación, y señaló como causas probables un valor referencial bajo, condiciones restrictivas y costos altos de participación. Es un análisis descriptivo, sin modelo predictivo.

Trabajos posteriores confirman que el problema persiste y lo miden por ítem. Con datos del portal CONOSCE, Flores Milla y Castillo Peralta reportan que el porcentaje de ítems desiertos a nivel nacional pasó de 16.4 % en 2016 a 24.0 % en 2021 y 23.9 % en 2022, con alzas de 17 % a 27 % en bienes y de 18 % a 25 % en servicios, mientras que en obras se mantuvo entre 7.7 % y 11.8 % ([Flores Milla y Castillo Peralta 2024](http://hdl.handle.net/20.500.12404/27828)). Con una muestra de 931 ítems desiertos de 2016 a 2021, encontraron que el 51 % se debió a la ausencia de ofertas válidas, el 40 % a que no se presentaron ofertas, el 5 % a que el postor no firmó el contrato y el 4 % a que no hubo participantes registrados. Atribuyen estas situaciones a deficiencias en la formulación del requerimiento y en la indagación de mercado, errores en la admisión o calificación de ofertas, percepción de corrupción y la dificultad del proceso, y proponen optimizar el Registro Nacional de Proveedores, unas "bases amigables" y un programa de apoyo a las mypes.

Sus cifras no son comparables con las de este trabajo, y la diferencia importa. Ellos cuentan ítems, incluidos los ítems desiertos dentro de procesos que adjudicaron otros ítems; aquí la unidad es el proceso, un proceso es desierto solo si lo son todos sus ítems y los parciales se excluyen. Para los mismos años, la tasa por ítem de CONOSCE sube de 18.9 % (2018) a 24.0 % (2021), mientras que la tasa de desierto total por proceso de esta tesis pasa de 16.4 % a 18.6 % (Tabla 4.1). Parte del aumento que ellos observan estaría entonces en desiertos parciales y en procesos con muchos ítems, que este trabajo no modela.

En el Perú también se han propuesto herramientas de inteligencia artificial para la supervisión. El prototipo REVICOP clasifica las bases de licitaciones como conformes, observadas o rechazadas con un perceptrón multicapa ([Bonnett Escobar 2025](https://repositorio.up.edu.pe/backend/api/core/bitstreams/289705cf-496e-4e55-adc5-129c75589310/content)). Se entrenó con 20,000 registros simulados a partir de irregularidades del OECE de 2022 a 2024, con partición aleatoria 70/30 y sobremuestreo aplicado antes de dividir los datos, y reporta una exactitud base de 67 %. Ese orden de pasos es una de las formas de fuga que describe la literatura ([Kapoor 2023](https://doi.org/10.1016/j.patter.2023.100804)), y las etiquetas no provienen de resultados reales.

El antecedente metodológico más cercano es un estudio de la Escuela de Posgrado de la UNSA. Con un panel de 210,434 observaciones proveedor-año, Rodríguez Saavedra y colaboradores predijeron inhabilitaciones y multas del año siguiente con validación temporal hacia adelante (2022–2024). El bosque aleatorio obtuvo un AUC de 0.792 y capturó el 42.7 % de los proveedores sancionados al revisar el 10 % de mayor riesgo ([Rodríguez Saavedra 2026](https://doi.org/10.58496/BJML/2026/016)). Comparte con esta tesis la validación temporal, la auditoría de la disponibilidad de los predictores y la explicación por grupos con SHAP, pero su unidad es el proveedor y su evento, la sanción.

### 2.1.3 Síntesis y vacío

Los antecedentes coinciden en tres puntos. Los modelos de árboles superan a los lineales en estos datos ([Gallego 2021](https://doi.org/10.1016/j.ijforecast.2020.06.006); [Decarolis 2022](https://doi.org/10.1140/epjds/s13688-022-00325-x); [Salazar 2024](https://doi.org/10.1017/dap.2024.83)). La información disponible al inicio del proceso predice peor que la información completa ([Salazar 2024](https://doi.org/10.1017/dap.2024.83)). Y el uso previsto es priorizar revisiones, no decidir ([Gallego 2021](https://doi.org/10.1016/j.ijforecast.2020.06.006)).

También comparten una debilidad: casi todos validan con particiones aleatorias. Los AUC altos que reportan (0.79 a 0.94) no informan cómo se comportaría el modelo en un año posterior, ni ante un cambio de normativa, y ninguno documenta cómo se construyó la etiqueta a partir de tablas publicadas por separado. Solo el estudio de la UNSA usa validación temporal.

No se identificó un trabajo que prediga el desierto a nivel de proceso con datos abiertos peruanos, con validación temporal estricta, prueba fuera de tiempo tras un cambio de ley y una auditoría explícita de fugas entre tablas. Ese es el vacío que cubre esta tesis. [Actualizar esta afirmación antes de la defensa tras buscar en ALICIA, el repositorio de la UNSA y GitHub.]

## 2.2 Bases teóricas

### 2.2.1 Fuga de datos

La fuga de datos ocurre cuando el modelo usa, durante el entrenamiento o la evaluación, información que no estaría disponible al momento real de predecir, lo que produce un desempeño aparente mayor al real ([Kaufman 2012](https://doi.org/10.1145/2382577.2382579) (no leído en su totalidad)). Kapoor y Narayanan reunieron 22 revisiones de 17 disciplinas que documentan fugas en 294 artículos y propusieron una taxonomía de ocho tipos en tres grupos ([Kapoor 2023](https://doi.org/10.1016/j.patter.2023.100804)):

- **L1, separación incompleta** entre entrenamiento y prueba, por ejemplo al sobremuestrear antes de dividir.
- **L2, variables ilegítimas**, que son un sustituto de la etiqueta o no estarían disponibles al predecir.
- **L3, prueba que no representa la población de interés**, que incluye la fuga temporal.

En su caso de estudio sobre predicción de guerras civiles, al corregir las fugas los modelos complejos dejaron de superar sustancialmente a la regresión logística.

En esta tesis, el campo `tipocompra` es una fuga L2: su ausencia delata la tabla de origen. La lectura de fechas con día y mes invertidos es otra L2, porque fabrica variables que dependen de la tabla y no del proceso. La validación temporal responde a L3.

### 2.2.2 Cambio de distribución y validación temporal

Un modelo supone que los datos futuros se parecen a los de entrenamiento. Cuando cambian las distribuciones de las variables, de la etiqueta o de su relación, hay un cambio de distribución (*dataset shift*) ([Moreno-Torres 2012](https://doi.org/10.1016/j.patcog.2011.06.019) (no leído en su totalidad)). Si el cambio ocurre en el tiempo, se habla de deriva de concepto, que exige vigilar y reentrenar los modelos ([Gama 2014](https://doi.org/10.1145/2523813) (no leído en su totalidad)). Un cambio de ley que crea nuevos tipos de proceso es un caso claro.

Para medir el desempeño de forma honesta en datos ordenados en el tiempo se usa la evaluación fuera de muestra con origen móvil: se entrena hasta un punto, se prueba en el periodo siguiente y se avanza el origen ([Tashman 2000](https://doi.org/10.1016/S0169-2070%2800%2900065-0) (no leído en su totalidad)). Es el esquema de esta tesis.

### 2.2.3 Gradient boosting y explicación por Shapley

El gradient boosting construye un modelo sumando árboles de decisión pequeños, cada uno ajustado a los errores de los anteriores mediante el gradiente de una función de pérdida ([Friedman 2001](https://doi.org/10.1214/aos/1013203451) (no leído en su totalidad)). Su versión por histogramas, usada aquí, agrupa los valores de cada variable en intervalos para entrenar rápido con cientos de miles de filas.

Para explicar las predicciones se usan los valores de Shapley, que reparten cada predicción entre las variables según su contribución promedio en todas las combinaciones posibles; sobre árboles se calculan de forma exacta y eficiente ([Lundberg 2020](https://doi.org/10.1038/s42256-019-0138-9) (no leído en su totalidad)). Aquí se agregan por grupos de variables, como hacen [Rodríguez Saavedra 2026](https://doi.org/10.58496/BJML/2026/016).

### 2.2.4 Representación del texto

TF-IDF pondera cada término por su frecuencia en el documento y por lo raro que es en la colección, de modo que las palabras comunes pesan poco y las distintivas pesan más ([Salton 1988](https://doi.org/10.1016/0306-4573%2888%2990021-0) (no leído en su totalidad)). Sobre ese vector, una regresión logística produce un puntaje que resume la información del texto en una sola variable.

### 2.2.5 Métricas de evaluación

- **AUC-ROC:** probabilidad de que el modelo asigne a un desierto un puntaje mayor que a un contratado elegido al azar. Vale 0.5 para un orden aleatorio y 1.0 para uno perfecto.
- **Precisión media (AP) y curva precisión-exhaustividad:** más informativas que la ROC cuando la clase de interés es minoritaria ([Saito 2015](https://doi.org/10.1371/journal.pone.0118432) (no leído en su totalidad)).
- **Carga de revisión:** procesos que hay que revisar por cada desierto hallado; traduce el ranking a esfuerzo operativo.
- **Calibración:** concordancia entre la probabilidad predicha y la frecuencia observada. Un modelo puede ordenar bien y estar mal calibrado, lo que lo invalida para interpretar sus puntajes como probabilidades ([Van Calster 2019](https://doi.org/10.1186/s12916-019-1466-7) (no leído en su totalidad)).
- **Intervalos por bootstrap agrupado:** cuando las observaciones de una misma entidad no son independientes, se remuestrean entidades completas en lugar de filas ([Cameron 2008](https://doi.org/10.1162/rest.90.3.414) (no leído en su totalidad)).

## 2.3 Marco normativo

- **Ley 30225, Ley de Contrataciones del Estado (2014, vigente desde 2016).** Rigió los procesos de 2018 a abril de 2025. Fue derogada por la Ley 32069.
- **Ley 32069, Ley General de Contrataciones Públicas,** publicada el 24 de junio de 2024, y su reglamento, aprobado por el **Decreto Supremo 009-2025-EF** el 22 de enero de 2025. Rigen desde el 22 de abril de 2025 y crearon procedimientos como la licitación pública abreviada y el concurso público abreviado. Los procedimientos convocados antes de esa fecha siguen las normas vigentes al convocarse.
- **Declaratoria de desierto.** Un procedimiento o ítem se declara desierto cuando no queda ninguna oferta válida, ya sea porque nadie se registró, nadie presentó oferta o ninguna cumplió los requisitos. La entidad debe volver a convocar.
- **Datos abiertos del OECE.** El Organismo Especializado para las Contrataciones Públicas Eficientes, que reemplazó al OSCE, publica los registros del SEACE como datos abiertos por año y tema.

Fuentes: [LP Derecho, texto actualizado de la Ley 32069](https://lpderecho.pe/ley-general-de-contrataciones-publicas-actualizada/); [CMS, análisis de la nueva ley](https://cms.law/en/per/publication/luces-y-sombras-de-la-nueva-ley-general-de-contrataciones-publicas-y-su-reglamento); [El Peruano](https://elperuano.pe/noticia/246306-publican-nueva-ley-de-contrataciones-del-estado). [Pendiente: citar el texto oficial de cada norma publicado en El Peruano y el artículo exacto que regula la declaratoria de desierto en cada ley.]

## 2.4 Definición de términos

- **Proceso de selección:** procedimiento por el que una entidad pública elige al proveedor de un bien, servicio u obra.
- **Desierto total:** proceso cuyos ítems fueron todos declarados desiertos. **Parcial:** proceso con algunos ítems desiertos y otros adjudicados.
- **CUBSO:** Catálogo Único de Bienes, Servicios y Obras del Estado.
- **Fuga de datos:** uso de información que no estaría disponible al momento de predecir.
- **Validación de origen móvil:** evaluación en que se entrena con el pasado y se prueba en el periodo siguiente, avanzando año por año.
- **AUC-ROC:** área bajo la curva ROC.
- **Carga de revisión:** procesos revisados por desierto hallado.
- **Preinscripción:** registro de hipótesis, umbrales y reglas de decisión antes de ver los resultados.
