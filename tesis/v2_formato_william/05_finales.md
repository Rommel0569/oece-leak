# CONCLUSIONES {.unnumbered}

1. Se logró construir el panel de 574,687 procesos de selección de 2018 a 2026 con etiqueta de desierto total (OE1), gracias a que el sistema lee cada tabla con su formato de fecha explícito, excluye los procesos parciales y aplica un control automático de fechas, logrando una tasa de desiertos estable entre 16.4 % y 19.7 % y anomalías de fecha de a lo sumo 0.44 %, bajo el umbral de 1 %.
2. Se logró auditar las fugas de datos del portal (OE2), gracias a una ablación pareada con intervalos por entidad, logrando identificar un campo que revela la tabla de origen (AUC de 1.000) y mostrar que leer las fechas con día y mes invertidos sube el AUC en +0.191 dentro del periodo y lo baja en −0.025 fuera de él; por ello la HE1 se cumple. La hipótesis original, que atribuía a las tablas un aporte predictivo alto, se refutó: el AUC de 0.88 inicial era un error de lectura.
3. Se logró entrenar y comparar la regla de tasas, la regresión logística y el GBM (OE3), gracias a la validación de origen móvil, logrando que el GBM con historia de la entidad supere a la regla en todos los años, con una diferencia agrupada de +0.058 y un AUC de 0.709 a 0.726 entre 2021 y 2024; por ello la HE2 se cumple.
4. Se logró cuantificar la estabilidad temporal y el efecto del cambio de régimen (OE4), gracias a la prueba por año, por mes y fuera de tiempo, logrando mostrar que el AUC cae a 0.658 en 2025, cuando los tipos de proceso creados por la Ley 32069 llegan al 64 % de las convocatorias, y se recupera solo en parte en 2026 (0.675); por ello la HE3 no se cumple en 2025 y la HE4 no se confirma con su intervalo.
5. Se logró expresar el resultado como carga de revisión y explicarlo por grupos (OE5), gracias a las curvas de carga y a los valores de Shapley, logrando que al revisar el 10 % de mayor riesgo se encuentre un desierto cada 3.06 revisiones en 2024–2025, frente a 5.91 al azar, con el tipo de proceso como principal factor (40.5 % de la contribución).
6. Se logró mejorar el modelo con un protocolo fijado de antemano (OE6), gracias a que solo se adoptaron variables con mejora consistente en tres años, logrando que el texto de la descripción del ítem eleve el AUC de 2026 de 0.6748 a 0.6883 (+0.0135 [+0.0102, +0.0166]); por ello la HE5 se cumple para el texto, y las demás candidatas estructuradas no aportaron.
7. Se logró entregar el sistema como herramienta reproducible (OE7), gracias a un paquete de Python con línea de comandos, servicio web en Docker y 29 pruebas automáticas, logrando ordenar 6,182 procesos nuevos en unos 4 segundos y regenerar todos los resultados con una sola orden en 115.2 minutos, con resultados idénticos; por ello la HE6 se cumple.
8. En consecuencia, la hipótesis general se acepta dentro de un mismo régimen normativo y se acepta parcialmente a través del cambio de régimen de 2025: el sistema prioriza mejor que una regla y que el azar, pero su desempeño depende del régimen con que fue entrenado.

# CONCLUSIONS {.unnumbered}

1. A panel of 574,687 public tenders from 2018 to 2026 with a fully-void label was built (OE1), because the system reads each table with its explicit date format, excludes partial cases and applies an automatic date check, yielding a stable void rate of 16.4 % to 19.7 % and date anomalies of at most 0.44 %, below the 1 % threshold.
2. The data leakage in the portal was audited (OE2) through a paired ablation with entity-clustered intervals, identifying a field that reveals the source table (AUC 1.000) and showing that reading dates with day and month swapped raises the AUC by +0.191 within the period and lowers it by −0.025 outside it; therefore HE1 holds. The original hypothesis, which attributed high predictive value to the tables, was refuted: the initial AUC of 0.88 was a reading error.
3. The historical-rate rule, logistic regression and GBM were trained and compared (OE3) with rolling-origin validation; GBM with entity history outperformed the rule in every year, with a pooled difference of +0.058 and an AUC of 0.709 to 0.726 in 2021–2024; therefore HE2 holds.
4. Temporal stability and the effect of the regime change were quantified (OE4) through yearly, monthly and out-of-time tests: the AUC fell to 0.658 in 2025, when the procedure types created by Law 32069 reached 64 % of calls, and recovered only partly in 2026 (0.675); therefore HE3 does not hold in 2025 and HE4 is not confirmed with its interval.
5. The result was expressed as review workload and explained by feature groups (OE5): reviewing the 10 % highest-risk tenders finds one void tender every 3.06 reviews in 2024–2025, against 5.91 at random, with procedure type as the main factor (40.5 % of the contribution).
6. The model was improved under a pre-registered protocol (OE6): only the item description text met the rule, raising the 2026 AUC from 0.6748 to 0.6883 (+0.0135 [+0.0102, +0.0166]); therefore HE5 holds for the text, and the other structured candidates did not help.
7. The system was delivered as a reproducible tool (OE7): a Python package with a command-line tool, a Docker web service and 29 automated tests, which ranked 6,182 new tenders in about 4 seconds and regenerated all results with one command in 115.2 minutes, with identical outputs; therefore HE6 holds.
8. Consequently, the general hypothesis is accepted within a single regulatory regime and partially accepted across the 2025 regime change: the system prioritises better than a rule and than chance, but its performance depends on the regime it was trained on.

# RECOMENDACIONES {.unnumbered}

1. Al OECE, publicar todas las tablas del portal con un mismo formato de fecha, documentarlo en el diccionario de datos y homologar los campos comunes entre tablas, como `tipocompra` y `tipo_compra`.
2. Al OECE, publicar una tabla de equivalencias entre los tipos de proceso de la Ley 30225 y los de la Ley 32069, para que los análisis puedan seguir la continuidad entre regímenes.
3. A las entidades y órganos de control, usar el ranking como apoyo para decidir qué convocatorias revisar antes de publicarlas, no como criterio de sanción ni de adjudicación, y revisar con especial cuidado las obras, donde el modelo no supera a la regla simple.
4. A quienes trabajen con estos datos, leer cada tabla con su formato de fecha explícito, aplicar un control automático antes de entrenar y evaluar siempre fuera de tiempo, no con particiones aleatorias.
5. Ejecutar la segunda ronda de mejora ya preinscrita (Anexo C): el texto de la descripción del proceso, representaciones por embeddings y XGBoost, evaluados una sola vez en octubre–diciembre de 2026, cuando maduren sus etiquetas, y después en 2027.
6. Verificar con la cohorte de 2027 si el AUC vuelve al rango de 2021–2024 al acumularse datos del nuevo régimen, e investigar las causas de la brecha restante y del menor desempeño en obras.
7. Reentrenar el modelo del producto cada año, porque el vocabulario de las descripciones y los tipos de proceso cambian con el tiempo.

# GLOSARIO DE TÉRMINOS {.unnumbered}

- **AUC-ROC:** área bajo la curva ROC; probabilidad de que el modelo dé mayor puntaje a un desierto que a un contratado elegido al azar.
- **Bootstrap agrupado:** remuestreo de entidades completas para calcular intervalos de confianza.
- **Carga de revisión:** procesos revisados por cada desierto hallado.
- **CUBSO:** Catálogo Único de Bienes, Servicios y Obras del Estado.
- **Desierto total / parcial:** proceso con todos sus ítems desiertos / con algunos ítems desiertos y otros adjudicados.
- **Docker:** plataforma que empaqueta una aplicación y sus dependencias en un contenedor.
- **FastAPI:** framework de Python para construir APIs web.
- **Fuga de datos:** uso, al entrenar o evaluar, de información que no estaría disponible al predecir.
- **GBM:** gradient boosting machine; modelo que suma árboles de decisión ajustados a los errores de los anteriores.
- **OECE:** Organismo Especializado para las Contrataciones Públicas Eficientes.
- **Preinscripción:** registro de hipótesis y reglas de decisión antes de ver los resultados.
- **SEACE:** Sistema Electrónico de Contrataciones del Estado.
- **TF-IDF:** ponderación de términos por su frecuencia en el documento y su rareza en la colección.
- **Validación de origen móvil:** entrenar con el pasado y probar en el periodo siguiente, avanzando año por año.

# REFERENCIAS BIBLIOGRÁFICAS {.unnumbered}

::: {custom-style="Referencias"}
Acikalin, U. U., Gorgun, M. K., Kutlu, M., y Tas, B. K. O. (2024). How you describe procurement calls matters: Predicting outcome of public procurement using call descriptions. *Natural Language Engineering, 30*(6), 1255–1276. https://doi.org/10.1017/S135132492300030X

Bonnett Escobar, F. R. (2025). *Innovación en la supervisión de las contrataciones del Estado: Aplicación de la inteligencia artificial para la prevención de irregularidades en licitaciones públicas* [Trabajo de investigación de maestría, Universidad del Pacífico]. https://repositorio.up.edu.pe/backend/api/core/bitstreams/289705cf-496e-4e55-adc5-129c75589310/content

Cameron, A. C., Gelbach, J. B., y Miller, D. L. (2008). Bootstrap-based improvements for inference with clustered errors. *The Review of Economics and Statistics, 90*(3), 414–427. https://doi.org/10.1162/rest.90.3.414

Chambi, R. (s.f.). *oece-leak* [Código fuente]. GitHub. Recuperado el 16 de diciembre de 2026, de https://github.com/Rommel0569/oece-leak

Decarolis, F., y Giorgiantonio, C. (2022). Corruption red flags in public procurement: New evidence from Italian calls for tenders. *EPJ Data Science, 11*(1), 16. https://doi.org/10.1140/epjds/s13688-022-00325-x

Docker Inc. (s.f.). *Docker documentation*. Recuperado el 16 de diciembre de 2026, de https://docs.docker.com/

Encode OSS Ltd. (s.f.). *Uvicorn documentation*. Recuperado el 16 de diciembre de 2026, de https://uvicorn.dev/

Fazekas, M., y Kocsis, G. (2020). Uncovering high-level corruption: Cross-national objective corruption risk indicators using public procurement data. *British Journal of Political Science, 50*(1), 155–164. https://doi.org/10.1017/S0007123417000461

Flores Milla, L. C., y Castillo Peralta, C. S. (2023). *Optimización del RNP y otras medidas de simplificación con enfoque en el proveedor para enfrentar la alta prevalencia de procedimientos de selección declarados desiertos en el caso peruano (2016-2021)* [Trabajo de investigación de maestría, Pontificia Universidad Católica del Perú]. http://hdl.handle.net/20.500.12404/27828

Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. *The Annals of Statistics, 29*(5), 1189–1232. https://doi.org/10.1214/aos/1013203451

Gallego, J., Rivero, G., y Martínez, J. (2021). Preventing rather than punishing: An early warning model of malfeasance in public procurement. *International Journal of Forecasting, 37*(1), 360–377. https://doi.org/10.1016/j.ijforecast.2020.06.006

Gama, J., Žliobaitė, I., Bifet, A., Pechenizkiy, M., y Bouchachia, A. (2014). A survey on concept drift adaptation. *ACM Computing Surveys, 46*(4), 1–37. https://doi.org/10.1145/2523813

Kapoor, S., y Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns, 4*(9), 100804. https://doi.org/10.1016/j.patter.2023.100804

Kaufman, S., Rosset, S., Perlich, C., y Stitelman, O. (2012). Leakage in data mining: Formulation, detection, and avoidance. *ACM Transactions on Knowledge Discovery from Data, 6*(4), 1–21. https://doi.org/10.1145/2382577.2382579

Ley N.° 30225, Ley de Contrataciones del Estado. (2014). Congreso de la República del Perú.

Ley N.° 32069, Ley General de Contrataciones Públicas. (2024, 24 de junio). Congreso de la República del Perú. https://lpderecho.pe/ley-general-de-contrataciones-publicas-actualizada/

Lundberg, S. M., Erion, G., Chen, H., DeGrave, A., Prutkin, J. M., Nair, B., Katz, R., Himmelfarb, J., Bansal, N., y Lee, S.-I. (2020). From local explanations to global understanding with explainable AI for trees. *Nature Machine Intelligence, 2*(1), 56–67. https://doi.org/10.1038/s42256-019-0138-9

Moreno-Torres, J. G., Raeder, T., Alaiz-Rodríguez, R., Chawla, N. V., y Herrera, F. (2012). A unifying view on dataset shift in classification. *Pattern Recognition, 45*(1), 521–530. https://doi.org/10.1016/j.patcog.2011.06.019

Organismo Especializado para las Contrataciones Públicas Eficientes. (s.f.). *Acceder al Portal de Datos Abiertos del OECE*. Recuperado el 16 de diciembre de 2026, de https://www.gob.pe/14272-acceder-al-portal-de-datos-abiertos-del-oece

Organismo Supervisor de las Contrataciones del Estado. (2011). *¿Por qué razones un proceso de selección queda desierto? Delimitación de causales*. OSCE. https://cdn.www.gob.pe/uploads/document/file/898347/Estudio_desiertos_PUBLICACION220200630-20479-kw5v8z.pdf

Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., y Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research, 12*, 2825–2830.

pytest-dev. (s.f.). *pytest documentation*. Recuperado el 16 de diciembre de 2026, de https://docs.pytest.org/

Python Software Foundation. (s.f.). *Python documentation*. Recuperado el 16 de diciembre de 2026, de https://docs.python.org/3/

Ramírez, S. (s.f.). *FastAPI*. Recuperado el 16 de diciembre de 2026, de https://fastapi.tiangolo.com/

Rodríguez Saavedra, M. O., Almanza Cabe, R. B., y Arguedas Catasi, R. W. (2026). Explainable prediction of supplier sanction risk in public procurement: Comparing Random Forest and XGBoost under forward temporal validation. *Babylonian Journal of Machine Learning, 2026*, 258–273. https://doi.org/10.58496/BJML/2026/016

Saito, T., y Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLOS ONE, 10*(3), e0118432. https://doi.org/10.1371/journal.pone.0118432

Salazar, A., Pérez, J. F., y Gallego, J. (2024). VigIA: Prioritizing public procurement oversight with machine learning models and risk indices. *Data & Policy, 6*, e75. https://doi.org/10.1017/dap.2024.83

Salton, G., y Buckley, C. (1988). Term-weighting approaches in automatic text retrieval. *Information Processing & Management, 24*(5), 513–523. https://doi.org/10.1016/0306-4573(88)90021-0

Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: An analysis and review. *International Journal of Forecasting, 16*(4), 437–450. https://doi.org/10.1016/S0169-2070(00)00065-0

The pandas development team. (s.f.). *pandas documentation*. Recuperado el 16 de diciembre de 2026, de https://pandas.pydata.org/docs/

Van Calster, B., McLernon, D. J., van Smeden, M., Wynants, L., y Steyerberg, E. W. (2019). Calibration: The Achilles heel of predictive analytics. *BMC Medicine, 17*(1), 230. https://doi.org/10.1186/s12916-019-1466-7
:::

# ANEXOS {.unnumbered}

## ANEXO A. REQUISITOS FUNCIONALES ADICIONALES

FICHA: RF01

FICHA: RF02

FICHA: RF06

FICHA: RF08

FICHA: RF09

FICHA: RF12

## ANEXO B. REPOSITORIO Y REPRODUCCIÓN DE LOS EXPERIMENTOS

El código, las pruebas y la documentación están en el repositorio https://github.com/Rommel0569/oece-leak (versión `v1.1-h4`). Los datos no se incluyen en el repositorio; se descargan del Portal de Datos Abiertos del OECE y se colocan en `data/raw/`. Para instalar, probar y regenerar todas las tablas:

```
pip install -e ".[web,dev]"
pytest -q
python scripts/reproducir.py
```

Para usar el producto:

```
oece-leak predecir --archivo CONVOCATORIAS_nuevas.xlsx --salida ranking.csv
docker build -t oece-leak .
docker run -p 8000:8000 -v "$(pwd)/results/producto/modelo:/modelo:ro" oece-leak
```

## ANEXO C. PREINSCRIPCIÓN DE LA SEGUNDA RONDA DE MEJORA

Las candidatas, las reglas y las ventanas de prueba de la siguiente ronda quedaron fijadas el 16 de diciembre de 2026, antes de existir los datos de prueba:

- **Candidatas:** puntaje de texto de `descripcion_proceso`; embeddings multilingües en lugar de TF-IDF; XGBoost con las mismas variables.
- **Regla de adopción:** diferencia pareada de AUC con IC 95 % > 0 en 2022, 2023, 2024 y 2025, sin reducir la precisión en el 10 % superior en dos o más años.
- **Pruebas:** octubre a diciembre de 2026, cuando maduren sus etiquetas, y después 2027 completo, una sola vez cada una. Enero a septiembre de 2026 no se vuelve a usar como prueba.

El documento completo está en `tesis/PREREGISTRO_ronda2.md` del repositorio.

## ANEXO D. MATRIZ DE TRAZABILIDAD

La matriz relaciona cada paso del esquema del Capítulo III con su objetivo específico, su hipótesis, sus requisitos funcionales, las pruebas del Capítulo IV que lo verifican y la evidencia.

| Paso | OE | HE | Requisitos | Prueba que lo verifica | Evidencia |
|---|---|---|---|---|---|
| P1. Carga de tablas y control de fechas | OE1 | HE1 | RF01, RF02, RF03 | Lectura de 18 archivos; control de fechas | Tablas de cohortes y de calidad de fechas |
| P2. Etiquetado por proceso | OE1 | HE1 | RF04 | 574,687 procesos; prueba de parciales | Tabla de cohortes |
| P3. Variables sin fuga y auditoría | OE2 | HE1 | RF05, RF06 | Ablación con lectura correcta e invertida | Tabla y figura de ablación |
| P4. Entrenamiento de modelos | OE3, OE5 | HE2 | RF08 | Comparación de cuatro modelos; carga de revisión | Tablas de AUC, diferencias y carga |
| P5. Validación temporal y prueba 2026 | OE4 | HE3, HE4 | RF09 | Rolling-origin, AUC mensual y prueba 2026 | Tablas de AUC, tipos y prueba 2026 |
| P6. Mejora preinscrita | OE6 | HE5 | RF07 | Candidatas en 2022–2024 y prueba única 2026 | Tablas y figura de candidatas |
| P7. Producto | OE7 | HE6 | RF10, RF11, RF12 | Línea de comandos, Docker, 29 pruebas, reproducción | Tabla de tiempos y de cumplimiento |

TABLA: Matriz de trazabilidad | trazabilidad
