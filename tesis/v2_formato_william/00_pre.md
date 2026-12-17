# DEDICATORIA {.unnumbered}

A mi mamá, por su esfuerzo de todos los días y por enseñarme con su ejemplo que el trabajo constante rinde frutos. A mis padrinos, por su apoyo durante toda mi carrera. A mis docentes y compañeros de Ingeniería de Sistemas, que me enseñaron a dudar de un resultado demasiado bueno antes de celebrarlo.

# AGRADECIMIENTOS {.unnumbered}

Agradezco a la Universidad Nacional de San Agustín de Arequipa y a la Escuela Profesional de Ingeniería de Sistemas por mi formación profesional. Al Dr. Víctor Manuel Cornejo Aparicio, mi asesor, por su orientación y sus observaciones durante el desarrollo de esta tesis. Al Organismo Especializado para las Contrataciones Públicas Eficientes, por publicar como datos abiertos los registros del SEACE que hicieron posible este trabajo. A mi familia y a mis compañeros, por su apoyo y su ánimo.

# PRESENTACIÓN {.unnumbered}

Señor Decano de la Facultad de Ingeniería de Producción y Servicios, señores miembros del jurado:

En cumplimiento del Reglamento de Grados y Títulos de la Universidad Nacional de San Agustín de Arequipa, presento a su consideración la tesis titulada «Predicción de procesos de selección desiertos en la contratación pública peruana con validación temporal estricta y auditoría de fugas de datos (OECE/SEACE, 2018–2026)», para optar el título profesional de Ingeniero de Sistemas.

El trabajo propone y evalúa un sistema que, con los datos abiertos del OECE, ordena los procesos de selección según su riesgo de quedar desiertos usando solo la información disponible al momento de la convocatoria, audita las fugas de datos que pueden inflar ese desempeño y lo valida año por año, incluido el cambio de régimen de 2025. Espero que sus observaciones contribuyan a mejorar esta investigación.

Arequipa, 2026

# RESUMEN {.unnumbered}

El presente trabajo desarrolla un sistema que predice, al momento de la convocatoria, qué procesos de selección de la contratación pública peruana tienen mayor riesgo de quedar desiertos. El problema es que los datos abiertos del OECE se publican en tablas separadas y con formatos distintos, y el marco legal cambió en 2025, de modo que un modelo puede parecer bueno en validación interna sin serlo. Se construyó un panel de 574,687 procesos de 2018 a 2026 y se compararon una regla de tasas históricas, una regresión logística y un modelo de gradient boosting (GBM), con validación temporal de origen móvil e intervalos de confianza por bootstrap agrupado por entidad. La auditoría encontró un campo que revela la tabla de origen (AUC de 1.000) y una lectura de fechas con día y mes invertidos que eleva el AUC de 0.700 a 0.891 dentro del periodo, pero lo reduce fuera de él. Con datos limpios, el GBM con historia de la entidad superó a la regla en todos los años (+0.058 de AUC) y obtuvo AUC de 0.709 a 0.726 en 2021–2024. Con la entrada en vigor de la Ley 32069 el AUC cayó a 0.658 en 2025 y se recuperó en parte en 2026 (0.675). De cinco mejoras fijadas de antemano, solo el texto de la descripción del ítem aportó de forma robusta, y la configuración final alcanzó un AUC de 0.688 en 2026. Revisando el 10 % de mayor riesgo se encuentra un desierto cada 2.66 revisiones, frente a 5.71 al azar. El sistema se entrega con línea de comandos, servicio web en Docker y 29 pruebas automáticas.

**Palabras Clave:** contratación pública; procesos desiertos; aprendizaje automático; fuga de datos; validación temporal.

# ABSTRACT {.unnumbered}

This thesis develops a system that predicts, at the time of the call, which public tenders in Peru are most likely to be declared void (*desiertos*). The problem is that the OECE open data are published in separate tables with different formats, and the legal framework changed in 2025, so a model can look good in internal validation without being so. A panel of 574,687 procedures from 2018 to 2026 was built, and a historical-rate rule, logistic regression and gradient boosting (GBM) were compared through rolling-origin temporal validation with entity-clustered bootstrap confidence intervals. The audit found a field that reveals the source table (AUC 1.000) and a day–month date misreading that raises the AUC from 0.700 to 0.891 within the period but lowers it out of time. With clean data, GBM with entity history outperformed the rule in every year (+0.058 AUC) and reached AUC 0.709–0.726 in 2021–2024. After Law 32069 took effect, the AUC fell to 0.658 in 2025 and recovered partly in 2026 (0.675). Of five pre-registered improvements, only the item description text helped robustly, and the final configuration reached AUC 0.688 in 2026. Reviewing the 10 % highest-risk procedures finds one void tender every 2.66 reviews, against 5.71 at random. The system is delivered with a command-line tool, a Docker web service and 29 automated tests.

**Keywords:** public procurement; void tenders; machine learning; data leakage; temporal validation.

# ÍNDICE DE CONTENIDOS {.unnumbered}

TOC_CONTENIDOS

# ÍNDICE DE FIGURAS {.unnumbered}

TOC_FIGURAS

# ÍNDICE DE TABLAS {.unnumbered}

TOC_TABLAS

# INTRODUCCIÓN {.unnumbered}

El Estado peruano compra bienes, servicios y obras mediante procesos de selección que se registran en el SEACE, y cada año entre el 16 % y el 20 % de esos procesos termina desierto, sin adjudicar ninguno de sus ítems. Cada desierto obliga a la entidad a convocar de nuevo, con el tiempo y el costo que eso implica, y retrasa la provisión del bien o servicio. Si se pudiera saber, al convocar, qué procesos tienen más riesgo de quedar desiertos, un órgano de control o la propia entidad podría revisarlos primero.

El OECE publica esos registros como datos abiertos, lo que permite construir modelos predictivos sin pedir información a nadie. Sin embargo, los datos se publican en tablas separadas y con formatos distintos, y el marco legal cambió en abril de 2025. Ambas cosas pueden producir modelos que parecen buenos en validación interna y no lo son. Esta tesis nació de ese problema: un primer resultado con AUC de 0.88 resultó ser un error de lectura de fechas del propio autor, y el trabajo se reorientó a medir qué se puede predecir de verdad y a documentar cómo se cometen esos errores.

El objetivo general es desarrollar un sistema que identifique de forma anticipada los procesos con mayor riesgo de quedar desiertos, evaluado con validación temporal estricta y con una auditoría explícita de fugas de datos. El sistema construye el panel por proceso, controla automáticamente la calidad de las fechas, entrena y compara tres modelos, y se entrega como paquete reproducible con línea de comandos y servicio web en Docker.

El documento se organiza en cuatro capítulos. El Capítulo I plantea el problema, los objetivos, las hipótesis y el alcance. El Capítulo II presenta los antecedentes y el marco teórico. El Capítulo III describe la propuesta: los pasos del esquema, los requisitos y la infraestructura. El Capítulo IV expone los experimentos, los resultados y la contrastación de las hipótesis. Al final se incluyen las conclusiones, las recomendaciones, el glosario, las referencias y los anexos.
