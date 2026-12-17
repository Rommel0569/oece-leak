# DEDICATORIA {.unnumbered}

[Pendiente: texto del autor.]

# AGRADECIMIENTOS {.unnumbered}

[Pendiente: texto del autor.]

# PRESENTACIÓN {.unnumbered}

Señor Decano de la Facultad de Ingeniería de Producción y Servicios, señor Director de la Escuela Profesional de Ingeniería de Sistemas, señores miembros del jurado: de conformidad con el reglamento de grados y títulos vigente, presento la tesis titulada *Predicción de procesos de selección desiertos en la contratación pública peruana con validación temporal estricta y auditoría de fugas de datos (OECE/SEACE, 2018–2026)*, para optar el título profesional de Ingeniero de Sistemas. [Ajustar al texto exacto que exige la Escuela.]

# RESUMEN {.unnumbered}

Un proceso de selección se declara desierto cuando termina sin adjudicar, lo que obliga a la entidad a repetirlo. Esta tesis evalúa si es posible anticipar ese resultado al momento de la convocatoria con los datos abiertos del OECE, bajo validación temporal estricta y con una auditoría explícita de fugas de datos. Se construyó un panel de 574,687 procesos de 2018 a 2026, con etiqueta de desierto total y exclusión de los parciales, y se compararon una regla de tasas históricas, una regresión logística y un modelo de gradient boosting (GBM) mediante validación de origen móvil e intervalos de confianza por bootstrap agrupado por entidad. La auditoría encontró dos trampas en las tablas del portal: un campo que revela la tabla de origen (AUC de 1.000) y una lectura de fechas con día y mes invertidos que eleva el AUC de 0.700 a 0.891 dentro del periodo, pero lo reduce fuera de él. Con datos limpios, el GBM con historia de la entidad superó a la regla en todos los años (+0.058 de AUC agrupado) y obtuvo AUC de 0.709 a 0.726 entre 2021 y 2024. Con la entrada en vigor de la Ley 32069, el 22 de abril de 2025, aparecieron nuevos tipos de proceso y el AUC cayó a 0.658; reentrenar con 2025 lo recuperó solo en parte en 2026 (0.675). De cinco mejoras evaluadas con reglas fijadas de antemano, solo el texto de la descripción del ítem aportó de forma robusta, y la configuración final alcanzó un AUC de 0.688 en enero–septiembre de 2026. Revisando el 10 % de procesos de mayor riesgo, encuentra un desierto cada 2.66 revisiones, frente a 5.71 al azar. El resultado se entrega como un paquete reproducible con línea de comandos, servicio web y 29 pruebas automáticas.

**Palabras clave:** contratación pública, procesos desiertos, aprendizaje automático, fuga de datos, validación temporal, datos abiertos.

# ABSTRACT {.unnumbered}

A public tender is declared *desierto* (void) when it ends without an award, forcing the entity to run it again. This thesis assesses whether that outcome can be anticipated at the time of the call using Peru's OECE open data, under strict temporal validation and an explicit data-leakage audit. A panel of 574,687 procedures from 2018 to 2026 was built, labelled as fully void or contracted with partial cases excluded, and a historical-rate rule, logistic regression and gradient boosting (GBM) were compared through rolling-origin validation with entity-clustered bootstrap confidence intervals. The audit found two traps in the portal tables: a field that reveals the source table (AUC 1.000) and a day–month date misreading that raises the AUC from 0.700 to 0.891 within the period but lowers it out of time. With clean data, GBM with entity history outperformed the rule in every year (+0.058 pooled AUC) and reached AUC 0.709–0.726 in 2021–2024. After Law 32069 took effect on 22 April 2025, new procedure types appeared and the AUC fell to 0.658; retraining with 2025 recovered it only partly in 2026 (0.675). Of five improvements evaluated under pre-registered rules, only the item description text helped robustly, and the final configuration reached AUC 0.688 in January–September 2026. Reviewing the 10 % highest-risk procedures finds one void tender every 2.66 reviews, against 5.71 at random. The work is delivered as a reproducible package with a command-line tool, a web service and 29 automated tests.

**Keywords:** public procurement, void tenders, machine learning, data leakage, temporal validation, open data.

# INTRODUCCIÓN {.unnumbered}

El Estado peruano compra bienes, servicios y obras mediante procesos de selección que registra en el SEACE, y cada año entre el 16 % y el 20 % de esos procesos termina desierto, sin adjudicar ninguno de sus ítems. Cada desierto significa repetir la convocatoria, con el tiempo y el costo que eso implica. Si se pudiera saber, al convocar, qué procesos tienen más riesgo de quedar desiertos, un órgano de control o la propia entidad podría revisarlos primero.

El OECE publica esos registros como datos abiertos, lo que permite construir modelos predictivos sin pedir datos a nadie. Pero los datos se publican en tablas separadas y con formatos distintos, y el marco legal cambió en 2025. Ambas cosas pueden producir modelos que parecen buenos en validación y no lo son. Esta tesis nació de ese problema: un primer resultado con AUC de 0.88 resultó ser un error de lectura de fechas del propio autor, y el trabajo se reorientó a medir qué se puede predecir de verdad y a documentar cómo se engaña uno con estos datos.

El Capítulo I plantea el problema, los objetivos y las hipótesis. El Capítulo II revisa los antecedentes y las bases teóricas. El Capítulo III describe la metodología y el sistema construido. El Capítulo IV presenta los resultados y la contrastación de hipótesis. Al final se exponen las conclusiones, las recomendaciones y los anexos.
