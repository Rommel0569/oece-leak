TITLE: Predicting deserted public procurement procedures in Peru under strict temporal validation and a data-leakage audit (OECE/SEACE, 2018–2026)

AUTHORS: Rommel Chambi^1*^ and Víctor Manuel Cornejo Aparicio^1^

AFFIL: ^1^Escuela Profesional de Ingeniería de Sistemas, Universidad Nacional de San Agustín de Arequipa, Arequipa, Peru.

CORR: *Corresponding author. E-mail: [correo institucional]. Contributing author: [correo del asesor].

ABSTRACT: About one in six public procurement procedures in Peru is declared deserted, so the purchase is delayed and the entity must call again, and this outcome is known only after the procedure has failed. This study evaluates the ability of gradient boosting to rank procedures by their risk of being declared deserted using only information available on the day of the call. A process-level panel of 574,687 procedures called between 2018 and 2026 was built from the open data of the Peruvian procurement agency (OECE), and a rate rule, logistic regression, gradient boosting (GBM) and GBM with entity history were compared with rolling-origin validation, a single out-of-time test and bootstrap intervals clustered by entity. A leakage audit found that a field revealing the source table produced a ROC-AUC of 1.000 and that reading dates with day and month swapped raised the ROC-AUC by 0.191 in 2022–2023 but lowered it by 0.025 in 2024–2025. Without leakage, GBM with entity history outperformed the rate rule in every test year, with a pooled paired difference of 0.058 (95% CI: 0.052 to 0.065) and a ROC-AUC between 0.709 and 0.726 in 2021–2024, and reviewing the 10% with the highest risk required 3.06 procedures per deserted procedure found, compared with 5.91 under random selection. Performance fell to 0.658 in 2025, when a new procurement law introduced procedure types unseen in training, and reached 0.675 in 2026. A pre-registered text score from the item description raised the 2026 ROC-AUC to 0.688, a paired gain of 0.0135 (0.0102 to 0.0166). This study demonstrates that information available at the call makes it possible to prioritize the review of procedures at risk of being deserted, provided that leakage is audited and performance is monitored across regulatory changes.

KEYWORDS: Public procurement; Deserted procedures; Data leakage; Temporal validation; Gradient boosting; Concept drift

# Introduction

Public procurement is the channel through which the state acquires goods, services and works, and each procedure that ends without a contract delays a purchase that the entity has already planned and budgeted. A procedure is declared deserted when no valid offer remains, either because no supplier registered, no offer was submitted or none met the requirements. The cost falls on the users of the service that was not purchased, on the time of the procurement office, and on a second call that repeats the administrative work without guaranteeing a different result.

In Peru this outcome is frequent. The former procurement supervisor found that between 14.3% and 16.8% of the items of classic procedures were declared deserted in 2007–2010 and attributed about 71% of a sample of cases to the tender documents, especially to minimum technical requirements and evaluation factors [@OSCE2011]. Item-level figures from the CONOSCE portal rose from 16.4% in 2016 to 24.0% in 2021 [@FloresMilla2023]. Both studies are descriptive and identify causes after the fact, when the procedure has already failed.

Anticipating the risk of desertion moves the review to the stage at which the requirements and estimated value can still be corrected. This is a prioritization task in which a limited review capacity must be concentrated on the procedures most likely to fail. Machine learning has been applied to similar tasks to flag malfeasance [@Gallego2021], cost overruns and delays [@Salazar2024] and corruption risk [@Decarolis2022], but most studies validate with random partitions, in which training and test cases come from the same years.

The Peruvian case adds two difficulties. The outcome and the predictors are published in separate tables with different date formats, so variables can reveal the table a record came from rather than the risk of the procedure, a form of leakage [@Kaufman2012; @Kapoor2023]. In addition, Law 32069, published on 24 June 2024, and its regulation came into force on 22 April 2025 and created new procedure types, so a model trained on earlier years must operate under different rules. This study therefore addresses the following research question. To what extent does the information available on the day of the call predict that a Peruvian public procurement procedure will be declared deserted in later years, including years after a change of procurement law?

The general objective is to evaluate the prediction of deserted procurement procedures with strict temporal validation and a data-leakage audit. The specific objectives are (i) to build a process-level label of deserted procedures from the open tables of the OECE with an explicit date-quality control; (ii) to quantify the apparent performance produced by leakage through an ablation of variable groups and date readings; (iii) to compare gradient boosting, with and without entity history, against a rate rule and logistic regression; (iv) to measure the stability of performance across years and across the 2025 regulatory change; and (v) to evaluate the practical usefulness of the ranking for prioritizing review, together with a pre-registered improvement based on the item description. The contribution of the study comprises a data component, based on the construction of a process-level label from separately published tables, and a methodological component, supported by the leakage audit, rolling-origin and out-of-time validation, and an openly available tool that reproduces every result, while the algorithms used correspond to existing methods.

# Related work

Deserted procedures are a failure of competition: no supplier, or no valid supplier, takes part. @Fazekas2020 use the share of procedures with a single bidder as an objective indicator of restricted competition and corruption risk, and the Peruvian studies attribute most deserted items to requirements and evaluation factors in the tender documents [@OSCE2011; @FloresMilla2023]. These results suggest that characteristics of the call and of the procuring entity carry signals of a later failure of competition that can be incorporated into risk models.

On this basis, Table 1 brings together related work on description and prediction with public procurement data. It includes descriptive studies of deserted procedures in Peru and predictive studies of malfeasance, cost overruns, corruption, bidding outcomes and sanctions, which make it possible to situate the prediction of deserted procedures at the procedure level.

| Author(s) and year | Method or technique | Application | Main contribution | Difference from this study |
|---|---|---|---|---|
| OSCE (2011) [@OSCE2011] | Descriptive analysis of SEACE records | Peruvian procedures, 2007–2010 | Quantifies deserted items and their causes | Does not predict; item-level and after the fact |
| Flores Milla and Castillo Peralta (2023) [@FloresMilla2023] | Descriptive analysis and case review | Peruvian procedures, 2016–2021 | Item-level deserted rates rising from 16.4% to 24.0% | Does not predict; item-level rate |
| Gallego et al. (2021) [@Gallego2021] | Gradient boosting and lasso | Colombian contracts (SECOP), 2011–2015 | Early warning of malfeasance used as an audit ranking | Random hold-out; outcome after award |
| Fazekas and Kocsis (2020) [@Fazekas2020] | Objective risk indicators | Procurement in European countries | Corruption risk indicators, including single bidding | Does not evaluate predictions on later years |
| Decarolis and Giorgiantonio (2022) [@Decarolis2022] | Red flags with random forests | Italian road-works calls | Performance depends on which information is considered available | Outcome is corruption, not desertion |
| Salazar et al. (2024) [@Salazar2024] | Random forest and risk indices | Bogotá contracts (SECOP II) | Deployed tool for cost overruns and delays | 70/30 split; outcomes after signature |
| Acikalin et al. (2024) [@Acikalin2024] | Text models of call descriptions | European calls (TED), 2011–2018 | The description predicts single bidding | Outcome is the number of bids |
| Bonnett Escobar (2025) [@Bonnett2025] | Multilayer perceptron | Peruvian tender documents | REVICOP prototype for reviewing documents | Simulated data; oversampling before the split |
| Rodríguez Saavedra et al. (2026) [@RodriguezSaavedra2026] | Random Forest, XGBoost and SHAP | Suppliers to the Peruvian state, 2018–2025 | Forward temporal validation of supplier sanction risk | Unit is the supplier-year; outcome is a sanction |
| This study | Rate rule, logistic regression, GBM and text score | Peruvian procedures, 2018–2026 | Predicts a deserted procedure at the call, with leakage audit | Rolling-origin and out-of-time validation across a change of law |

TABLE: Related work on description and prediction in public procurement | related

Table 1 shows that the Peruvian studies on deserted procedures are descriptive and item-level, while the predictive studies address other outcomes and mostly validate with random partitions. In this study, the unit of analysis is the procedure, the outcome is the deserted declaration, and the design incorporates a leakage audit and out-of-time validation across a regulatory change.

@Friedman2001 formulated gradient boosting as the stagewise addition of regression trees that minimize a differentiable loss, and the histogram-based implementation of scikit-learn [@Pedregosa2011] makes it practical for hundreds of thousands of records with categorical variables. @Kaufman2012 define leakage as the use of information that would not be available at the moment of prediction, and @Kapoor2023 compiled evidence of leakage in 294 papers across 17 fields, including the use of illegitimate features and test sets that do not represent the population of interest. @MorenoTorres2012 show that changes in the data distribution between training and deployment degrade performance, and @Gama2014 describe concept drift as a change over time in the relation between predictors and outcome, a condition to be expected in public procurement after regulatory reforms. Rolling-origin evaluation makes these changes visible by training up to a point in time and testing on the following period [@Tashman2000]. In the reviewed work, deserted procedures are not used as a predictive outcome, evaluations on years after the training period are rare, and how the separate publication of outcome and predictors can produce leakage is not examined.

# Methodology

The procedure integrated the call and deserted-item tables into a process-level panel, controlled the quality of the dates, defined the deserted outcome, audited the variables for leakage, built predictors with information available on the day of the call, and evaluated four models through rolling-origin and out-of-time validation, before packaging the final model as a reproducible tool. Fig. 1 depicts the complete procedure.

FIGURE: fig1_pipeline.png | Methodological workflow of the study, from the two open-data tables to the released product. QC: quality control | 15.5 | pipeline

The workflow comprises eight stages. The first three stages read the two tables with explicit date formats, apply the date-quality control and define the process-level label. The fourth stage removes variables that reveal the source table or that are recorded after the call. Stages five to seven compute the predictors, estimate the four models and evaluate them with rolling-origin and out-of-time tests, and the last stage packages the final model as a command-line tool and a web service. The following subsections describe each stage.

## Dataset Description

The population consists of the procurement procedures called by Peruvian public entities between 2018 and 2026, according to the open data of the Agency for Efficient Public Procurement (OECE), formerly the Supervisory Agency for State Procurement (OSCE) [@OECE]. The data come from the CONVOCATORIAS (calls) and DESIERTOS (deserted items) tables, downloaded on 30 November 2026. The unit of analysis is the procedure, identified by its call code, and the cohort is the year of the call date.

The panel contains 574,687 procedures. Table 2 shows the number of procedures and the deserted rate by cohort.

| Cohort | Procedures | Deserted rate |
|---|---|---|
| 2018 | 56,262 | 16.4% |
| 2019 | 58,809 | 17.8% |
| 2020 | 58,554 | 16.5% |
| 2021 | 60,082 | 18.6% |
| 2022 | 72,903 | 19.7% |
| 2023 | 69,909 | 17.0% |
| 2024 | 71,737 | 16.6% |
| 2025 | 69,702 | 17.2% |
| 2026 (Jan–Nov) | 56,729 | 17.1% |
| Total | 574,687 | |

TABLE: Procedures and deserted rate by cohort | cohorts

NOTE: Partial procedures, with both deserted and awarded items, are excluded. Rates are per procedure and are not comparable with item-level rates.

The deserted rate ranged from 16.4% in 2018 to 19.7% in 2022, so differences in performance between years are not explained by changes in prevalence. The two tables publish dates in different formats: CONVOCATORIAS uses year-month-day and DESIERTOS uses day/month/year. Each table was therefore read with an explicit format, never with automatic inference, and a quality control stops the pipeline when more than 1% of calls in any year and class fall on a Saturday or Sunday or show a negative interval between the call and the deadline for offers. With the correct parsing, the maximum weekend share was 0.44% and the maximum share of negative intervals 0.01%; with day and month swapped, the weekend share rises to about 11% and the control fails.

## Outcome Variable and Predictors

For each procedure *p*, the outcome indicates whether all its items were declared deserted, and is defined as

EQ: Y_p = \begin{cases} 1, & \text{if all items of } p \text{ are declared deserted} \\ 0, & \text{if no item of } p \text{ is declared deserted} \end{cases} | 1

Procedures with both deserted and awarded items were excluded, because their outcome is neither. The predictors were computed only with information available on the day of the call, a necessary condition because leakage occurs when the model uses information that was not yet available at the prediction date [@Kaufman2012]. Table 3 presents the predictor groups.

| Predictor group | Indicators | Scale or source |
|---|---|---|
| Procedure | Procedure type, contract object and procurement system | Categories of the call |
| Catalogue | CUBSO code of the first item | 200 most frequent codes plus "other" |
| Entity and territory | Entity, government level and department | Categories of the call |
| Value and items | Estimated value and number of items | Numeric |
| Calendar | Month of the call | 1 to 12 |
| Entity history | Deserted rate and number of procedures of the entity in t−1 | Eq. (2) |
| Description text | Out-of-fold score of the first item description | Final configuration only; Eq. (6) |

TABLE: Predictor groups and indicators | predictors

NOTE: Date-derived variables (days to the documents and offer deadlines, day of the week) and the field tipocompra were excluded after the leakage audit (Section 4.1).

The entity history summarizes the past outcomes of each entity *e* using only procedures called in the previous calendar year, so that no outcome from the year of the call enters the predictors:

EQ: h_{e,t} = \frac{D_{e,t-1}}{N_{e,t-1}}, \qquad n_{e,t} = N_{e,t-1} | 2

where *D*~e,t−1~ is the number of deserted procedures and *N*~e,t−1~ the number of procedures with a defined outcome called by entity *e* in year t−1. For entities without procedures in t−1 the history is missing.

## Temporal Validation

The evaluation was organized into five rolling-origin folds, in which each model is trained on 2019 up to the year before the test year and evaluated on a year that takes no part in any modeling decision [@Tashman2000]. In the 2021 fold, training covers 2019 and 2020 with 117,363 procedures; each later fold extends the training period by one year, up to the 2025 fold. The out-of-time test used the procedures called from January to September 2026 (n = 49,556; deserted rate 17.5%), with two training windows fixed before the data were opened: A (2019–2024) and B (2019–2025). October and November 2026 were excluded because their deserted rates, 15.1% and 12.2%, show that many labels were not yet final. Before opening the 2026 data, the thresholds AUC(B) ≥ 0.66 and AUC(B) − AUC(A) ≥ 0.03 were fixed. The leakage audit used two additional windows, with training on 2019–2021 and testing on 2022–2023, and training on 2019–2023 and testing on 2024–2025, and repeated each model with the dates read correctly and with day and month swapped.

## Predictive Models

Four models were estimated on the same data in each fold. The simplest benchmark is a rate rule that assigns to each procedure the training deserted rate of its procedure type × contract object cell *c*,

EQ: \hat{r}(c) = \frac{D_c^{\mathrm{train}}}{N_c^{\mathrm{train}}} | 3

which represents an entity that looks only at the historical frequency of desertion for that kind of procedure. Logistic regression estimates the probability of desertion as

EQ: P(Y_p = 1 \mid \mathbf{x}_p) = \frac{1}{1 + \exp\left(-(\beta_0 + \mathbf{x}_p^{\top}\boldsymbol{\beta})\right)} | 4

where **x**~p~ is the vector of predictors, with numeric variables imputed with the training median and standardized, and categories one-hot encoded with a minimum frequency of 20. Gradient boosting [@Friedman2001] builds an additive function of M regression trees,

EQ: F_M(\mathbf{x}) = F_0 + \sum_{m=1}^{M} \eta\, f_m(\mathbf{x}), \qquad \hat{p} = \frac{1}{1 + e^{-F_M(\mathbf{x})}} | 5

where each *f*~m~ is fitted to the gradient of the log loss of the previous ensemble and η is the learning rate. The histogram-based implementation of scikit-learn [@Pedregosa2011] was used with a maximum of 250 iterations, a learning rate of 0.06 and early stopping on 10% of the training data. The fourth model is the same GBM with the entity history of Eq. (2).

The text score of the final configuration represents the description of the first item with TF-IDF weights [@Salton1988], using unigrams and bigrams, a minimum document frequency of 5 and sublinear term frequency,

EQ: w_{t,d} = \left(1 + \ln \mathrm{tf}_{t,d}\right)\left(\ln \frac{1 + N}{1 + \mathrm{df}_t} + 1\right) | 6

where tf~t,d~ is the frequency of term *t* in description *d*, N the number of descriptions and df~t~ the number of descriptions that contain *t*. A logistic regression on these weights produces the score, computed out of fold with five folds grouped by entity, so that no procedure is scored by a model that saw its own entity.

## Evaluation

Discrimination was measured with the area under the ROC curve (ROC-AUC) and with average precision (AP), the latter being more informative when the positive class is a minority and having a no-skill value equal to the deserted rate [@Saito2015]. Operational usefulness was measured by ranking procedures by estimated risk and selecting the k% with the highest scores, with capture and precision defined as

EQ: \text{Capture@}k = \frac{\text{TP}_k}{\text{TP}_k + \text{FN}_k}, \qquad \text{Precision@}k = \frac{\text{TP}_k}{\text{TP}_k + \text{FP}_k} | 7

where *TP*~k~ are the deserted procedures within the top k%, *FN*~k~ the deserted procedures outside that group and *FP*~k~ the contracted procedures within it. Review workload was expressed as the number of procedures that must be reviewed for each deserted procedure found, equal to 1/Precision@k for k of 5%, 10% and 20%, and was compared with random selection. The quality of the probabilities was summarized with the Brier score

EQ: BS = \frac{1}{N}\sum_{i=1}^{N} (\hat{p}_i - y_i)^2 | 8

and with the calibration slope, before and after isotonic recalibration fitted on 2023 [@VanCalster2019]. The 95% confidence intervals were obtained with 1,000 bootstrap resamples clustered by entity, which draw entities with replacement together with all their procedures [@Cameron2008], repeated with three seeds, and differences between models were assessed in a paired manner on the same resamples,

EQ: \Delta^{(b)} = \text{AUC}_{1}^{(b)} - \text{AUC}_{2}^{(b)}, \qquad b = 1, \ldots, B | 9

with the interval given by the 2.5th and 97.5th percentiles of Δ^(b)^.

## Explainability, Pre-registered Improvement and Software

Predictor contributions were estimated as exact Shapley values over the six predictor groups of Table 3 without the text score [@Lundberg2020], and were interpreted as contributions to the prediction and not as causal effects. Five candidate improvements were specified with their decision rule before the 2026 data were used: (A) entity history by CUBSO code and region, (B) estimated value relative to similar procedures, (C) the text score of Eq. (6), (D) competition from procedures of the same entity in the previous 28 days, and (E) a hyperparameter grid. A candidate was adopted if its paired ΔAUC had a 95% interval above zero in each of 2022, 2023 and 2024 without reducing Precision@10%; 2025 was reported descriptively, and the final configuration was tested once on January–September 2026. Before adopting the text score, it was verified that descriptions were not truncated differently in the two source tables. The pipeline was implemented as an open Python package with a command-line interface and a FastAPI web service packaged in Docker, and a single script regenerates every result from the raw tables.

# Results

## Leakage Audit

Table 4 summarizes the ROC-AUC of the GBM in the two audit windows when variable groups are added or removed, with dates read correctly and with day and month swapped. Fig. 2 shows the effect of the date-derived variables.

| Variant | 2022–23 correct | 2022–23 swapped | 2024–25 correct | 2024–25 swapped |
|---|---|---|---|---|
| Base | 0.6946 | 0.6999 | 0.6723 | 0.6719 |
| + date-derived variables | 0.6960 | 0.8910 | 0.6731 | 0.6472 |
| + tipocompra | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| Categorical only | 0.6782 | 0.6782 | 0.6568 | 0.6568 |
| Value and items only | 0.5431 | 0.5431 | 0.5505 | 0.5505 |

TABLE: ROC-AUC of the GBM by variable group and date reading | ablation

NOTE: Training on 2019–2021 for the 2022–2023 test and on 2019–2023 for the 2024–2025 test. Date-derived variables: days to the documents and offer deadlines and day of the week.

FIGURE: fig2_ablation.png | ROC-AUC of the GBM with and without date-derived variables under correct and swapped date parsing in the 2022–2023 (a) and 2024–2025 (b) test windows. Error bars: 95% intervals from 1,000 bootstrap resamples clustered by entity | 15.5 | ablation

Two sources of leakage were identified. The field tipocompra is empty for every deserted procedure because the DESIERTOS table publishes it under another name, and its presence alone produces a ROC-AUC of 1.000, since the model learns which file each record came from. With day and month swapped, the date-derived variables raised the ROC-AUC by 0.191 (95% CI: 0.181 to 0.200) in 2022–2023 but lowered it by 0.025 in 2024–2025. With the dates read correctly, the same variables added only 0.0014 (0.0002 to 0.0028), so they were excluded from the model. A first version of this study reported a ROC-AUC of 0.88 that came from this parsing error.

## Comparative Performance of the Models

Table 5 summarizes the performance of the four models on the 71,737 procedures of the 2024 test year, the last complete year before the new regulation, with a deserted rate of 16.6%, together with the paired differences pooled over the 2021–2025 test years. The three models that use all predictors performed better than the rate rule, and GBM with entity history obtained the best values in every metric.

| Model | ROC-AUC (95% CI) | AP | Capture@10% (%) | Precision@10% (%) |
|---|---|---|---|---|
| Rate rule | 0.642 (0.625–0.660) | 0.222 | 11.9 | 19.7 |
| Logistic regression | 0.668 (0.651–0.685) | 0.248 | 15.6 | 25.9 |
| GBM | 0.702 (0.687–0.718) | 0.287 | 19.6 | 32.6 |
| GBM + entity history | 0.709 (0.694–0.725) | 0.296 | 20.3 | 33.8 |
| Paired differences, 2021–2025 | ΔROC-AUC (95% CI) | | | |
| GBM − rate rule | 0.051 (0.045 to 0.058) | | | |
| GBM + history − rate rule | 0.058 (0.052 to 0.065) | | | |
| GBM − logistic regression | 0.040 (0.036 to 0.045) | | | |
| GBM + history − GBM | 0.007 (0.004 to 0.009) | | | |

TABLE: Predictive performance in the 2024 test year and paired differences | performance

NOTE: N = 71,737 procedures, 16.6% deserted, the reference value for AP. Training on 2019–2023. Intervals from 1,000 bootstrap resamples clustered by entity with three seeds.

GBM with entity history achieved a ROC-AUC of 0.709 and an AP of 0.296, 1.8 times the deserted rate. When the 10% of procedures with the highest risk were reviewed, it captured 20.3% of deserted procedures with a precision of 33.8%, compared with 11.9% and 19.7% for the rate rule. Relative to logistic regression, GBM obtained a ROC-AUC higher by 0.040, and entity history added a small but consistent 0.007 to the GBM.

Fig. 3 presents the review workload of the models in the pooled 2024–2025 test years.

FIGURE: fig5_workload.png | Procedures reviewed per deserted procedure found when the top 5%, 10% or 20% of the 2024–2025 ranking is reviewed. Error bars: 95% intervals from 1,000 bootstrap resamples clustered by entity | 10.5 | workload

The review workload of GBM with entity history was 2.77, 3.06 and 3.38 procedures for each deserted procedure found when the 5%, 10% and 20% with the highest risk were reviewed, compared with 4.59, 4.77 and 4.68 for the rate rule and 5.91 for random selection. Isotonic recalibration improved the Brier score only from 0.1296 to 0.1287 in 2024 and from 0.1387 to 0.1378 in 2025, while the calibration slope of the raw scores fell from 0.90 in 2024 to 0.36 in 2025, indicating that the model ranks procedures better than it estimates their probabilities.

## Performance by Test Year and Regulatory Change

Table 6 breaks down the ROC-AUC of the four models by test year, and Fig. 4 shows its trajectory.

| Test year | N | Rate rule | Logistic | GBM | GBM + history (95% CI) |
|---|---|---|---|---|---|
| 2021 | 60,082 | 0.673 | 0.689 | 0.718 | 0.726 (0.714–0.738) |
| 2022 | 72,903 | 0.669 | 0.677 | 0.703 | 0.709 (0.695–0.727) |
| 2023 | 69,909 | 0.652 | 0.668 | 0.711 | 0.713 (0.701–0.728) |
| 2024 | 71,737 | 0.642 | 0.668 | 0.702 | 0.709 (0.694–0.725) |
| 2025 | 69,702 | 0.569 | 0.580 | 0.648 | 0.658 (0.643–0.676) |
| 2026 (Jan–Sep) | 49,556 | 0.607 | 0.624 | 0.669 | 0.675 (0.656–0.695) |

TABLE: ROC-AUC by test year and model | byyear

NOTE: Training from 2019 to the year before each test year; 2026 with training window B (2019–2025). 95% CI from 1,000 bootstrap resamples clustered by entity.

FIGURE: fig3_auc_year.png | ROC-AUC by test year for the four models. The band is the 95% interval of GBM with entity history; the shaded area marks the years under Law 32069 | 15.5 | auc

The ROC-AUC of GBM with entity history remained between 0.709 and 0.726 in 2021–2024 and fell to 0.658 in 2025, while the rate rule fell from 0.642 to 0.569. Fig. 5 presents the monthly ROC-AUC in 2025 and the share of procedures of the new types created by Law 32069.

FIGURE: fig4_monthly2025.png | Monthly ROC-AUC in 2025 (a) and share of procedures of the new types created by Law 32069 (b). The dotted line marks the entry into force of the new regulation on 22 April 2025 | 15.5 | monthly

Fig. 5a shows that the monthly ROC-AUC of GBM with entity history was 0.728, 0.732 and 0.703 from January to March 2025 and fell to between 0.605 and 0.638 from June to December, while in Fig. 5b the share of new procedure types rose from 0% to 64%. On 2025 procedures of types seen in 2019–2024 the GBM reached 0.674 (0.653–0.699), compared with 0.584 (0.572–0.597) on the new types, which the rate rule cannot rank (0.500). Excluding April 2025, the month with a record number of calls before the new regulation, changed the 2025 ROC-AUC only from 0.6585 to 0.6550. Because performance had already dropped to 0.703 in March and 0.679 in April, when new types were 1.4% of procedures, the regulatory change explains most of the decline, but not all of it.

## Out-of-Time Test in 2026

Table 7 compares the two training windows fixed before the 2026 data were opened.

| Model | ROC-AUC A (2019–2024) | ROC-AUC B (2019–2025) | B − A (95% CI) |
|---|---|---|---|
| Rate rule | 0.5832 | 0.6075 | 0.0242 |
| Logistic regression | 0.6069 | 0.6237 | 0.0169 |
| GBM | 0.6509 | 0.6686 | 0.0177 |
| GBM + entity history | 0.6593 (0.6427–0.6765) | 0.6748 (0.6561–0.6954) | 0.0155 (0.0102 to 0.0217) |

TABLE: Out-of-time test on January–September 2026 | test2026

NOTE: N = 49,556 procedures, 17.5% deserted. October and November 2026 excluded because their labels were not yet final.

Adding 2025 to the training data improved every model family. For GBM with entity history the ROC-AUC rose from 0.6593 to 0.6748, a paired gain of 0.0155 (0.0102 to 0.0217). The pre-registered thresholds were not confirmed: AUC(B) exceeded 0.66 but its interval includes lower values, and the gain was below 0.03. The remaining gap with 2021–2024 is not due to unknown types, because 58.4% of 2026 procedures had a type absent from 2019–2024, but only 1 of 56,729 had a type absent from 2019–2025.

## Subgroups and Shapley Contributions

Table 8 reports the performance of the rate rule and of GBM with entity history by government level, contract object and department in the 2024–2025 test years.

| Subgroup | N | Deserted rate (%) | Rate rule ROC-AUC | GBM + history ROC-AUC (95% CI) |
|---|---|---|---|---|
| National government | 38,230 | 13.5 | 0.667 | 0.732 (0.690–0.775) |
| Local government | 61,574 | 16.6 | 0.582 | 0.653 (0.646–0.661) |
| Regional government | 32,490 | 20.1 | 0.565 | 0.647 (0.632–0.662) |
| State companies (FONAFE) | 7,491 | 23.3 | 0.576 | 0.626 (0.599–0.641) |
| Goods | 63,716 | 17.4 | 0.574 | 0.663 (0.653–0.673) |
| Services | 49,536 | 17.0 | 0.647 | 0.720 (0.685–0.755) |
| Works | 14,555 | 11.3 | 0.620 | 0.602 (0.580–0.623) |
| Works consultancy | 13,632 | 20.3 | 0.490 | 0.609 (0.589–0.628) |
| Lima | 31,917 | 13.1 | 0.673 | 0.717 (0.681–0.759) |
| Arequipa | 6,445 | 19.8 | 0.564 | 0.644 (0.607–0.670) |

TABLE: Performance by subgroup, 2024–2025 test years | subgroups

NOTE: Training on 2019–2023. Department of the first item. 95% CI from 1,000 bootstrap resamples clustered by entity.

The model performed best for national government entities and services, with ROC-AUC values of 0.732 and 0.720, and outperformed the rule in every subgroup except works, where it obtained 0.602 compared with 0.620. When the Shapley values of 2024 were aggregated by group, the procedure group accounted for 40.5% of the total contribution, followed by the catalogue with 22.9% and entity history with 13.3%. Entity and territory contributed 10.2%, value and items 7.4%, and the calendar 5.9%.

## Pre-registered Improvement

Table 9 reports the paired change in ROC-AUC of each candidate over GBM with entity history in the three decision years.

| Candidate | 2022 | 2023 | 2024 | Decision |
|---|---|---|---|---|
| A. History by CUBSO and region | 0.0042 | 0.0038 | 0.0043 | Passes alone; no gain together with C |
| B. Relative estimated value | −0.0002 | −0.0005 | 0.0005 | Rejected (CI includes 0) |
| C. Item description text | 0.0103 | 0.0145 | 0.0139 | Adopted |
| D. Competition in 28 days | −0.0006 | 0.0002 | −0.0002 | Rejected (CI includes 0) |
| E. Hyperparameters | −0.0014 | −0.0001 | 0.0004 | Rejected (CI includes 0) |

TABLE: Paired ΔROC-AUC of each candidate over GBM with entity history | candidates

NOTE: Adoption required a 95% interval above zero in 2022, 2023 and 2024 without reducing Precision@10%.

Only the text score met the adoption rule. The largest difference between source tables in the share of truncated descriptions was 4.7 percentage points, below the 10-point threshold, and in 2026 an indicator of truncation alone obtained a ROC-AUC of 0.508, so the gain comes from the content of the description. In the single 2026 test, the final configuration raised the ROC-AUC from 0.6748 to 0.6883 (0.6705–0.7073), a paired gain of 0.0135 (0.0102 to 0.0166), the AP from 0.298 to 0.313, Precision@10% from 35.5% to 37.6%, and reduced the workload at 10% from 2.81 to 2.66 procedures per deserted procedure found, compared with 5.71 under random selection.

The final model was trained on 511,252 procedures from 2019 to 30 September 2026 in 80 s, and the command-line tool ranked the 6,182 procedures called in October and November 2026 in about 4 s, with the same ranking returned by the web service. A full reproduction from the raw tables took 115.2 min, and in an independent run the 26 result files matched the originals with a maximum numerical difference of zero.

# Discussion

GBM with entity history ranked deserted procedures with a ROC-AUC between 0.709 and 0.726 within one regulatory regime and outperformed the rate rule in every test year, with a pooled advantage of 0.058. With a precision of 33.8% in the top 10% of risk in 2024, the ranking reduces from 5.91 to 3.06 the number of procedures that must be reviewed for each deserted procedure found in 2024–2025, although two of every three prioritized procedures will still be contracted, so the list serves to order review and does not constitute evidence of a defect in the call. The lower performance relative to studies that report ROC-AUC values between 0.79 and 0.94 with random partitions [@Gallego2021; @Salazar2024] is consistent with @Kapoor2023, who showed that correcting leakage and evaluation design reduces apparent performance. In this study, the same data produced a ROC-AUC of 0.88 with one parsing error and 1.000 with one source-revealing field, and both leaks would have gone unnoticed in a random split because they affect training and test data alike.

The swapped-date leak raised performance by 0.19 in one window and lowered it by 0.025 in the next. Leakage is usually described as an inflation of performance [@Kaufman2012], but here its sign depended on the period, because the swapped dates produced valid-looking but wrong intervals whose relation with the outcome changed over time. A domain check as simple as the share of calls on weekends detected it before any model was trained, which suggests that date-quality controls should precede modeling whenever tables with different formats are merged.

Discrimination fell from 0.709 in 2024 to 0.658 in 2025, a pattern that corresponds to the concept drift described by @Gama2014 and to the dataset shift of @MorenoTorres2012, because the new procedure types created by Law 32069 could not be ranked by a rule that had never seen them and were ranked worse by the GBM. Retraining with 2025 recovered part of the loss, but the 2026 ROC-AUC remained below the 2021–2024 level although virtually all 2026 types had been seen in training. The calibration slope of 0.36 in 2025 agrees with @VanCalster2019, who note that discrimination does not guarantee correct probabilities, so the tool reports a rank and a percentile rather than a probability, and recalibration and retraining should follow each regulatory change.

The procedure group, the catalogue and entity history accounted for the largest Shapley contributions, and the model performed worst for works, where it did not outperform the rule. This suggests that the outcome of works depends on information not present in the call record, such as technical files or site conditions. The text of the item description added a consistent improvement of 0.010 to 0.015, in line with @Acikalin2024, who showed that the wording of a call predicts its bidding outcome. Because the decision rules were fixed before the test data were used and 2026 was used once, this improvement is less likely to result from repeated testing.

# Limitations

The limitations of the study relate to the construction of the outcome and to the period analyzed. The label depends on how the OECE records deserted items, partial procedures were excluded, and the labels of the most recent months were not yet final when the data were downloaded. The three decision years of the pre-registered improvement share training years and do not constitute independent tests, and the cause of the partial recovery in 2026 was not identified. The analysis covers one country and one regulatory change, and the model was not evaluated in use by an oversight body, so its effect on the frequency of deserted procedures is unknown; the predictions indicate a risk of desertion and not a defect or irregularity of the call.

# Conclusions

The information available on the day of the call made it possible to anticipate which Peruvian procurement procedures would be declared deserted. GBM with entity history achieved the best performance, with a ROC-AUC between 0.709 and 0.726 in 2021–2024 and an advantage of 0.058 over the rate rule, and the review of the 10% with the highest risk required 3.06 procedures per deserted procedure found, compared with 5.91 under random selection. A pre-registered text score from the item description raised the 2026 ROC-AUC from 0.675 to 0.688.

The leakage audit showed that the evaluation design determines the conclusions that can be drawn from these data. A field revealing the source table produced a ROC-AUC of 1.000, and a date-parsing error raised performance by 0.191 in one window and lowered it in the next. These errors are not visible with random partitions, and they were detected only through explicit date formats, a domain-based quality control and an ablation across several test windows.

The 2025 change of procurement law reduced the ROC-AUC to 0.658, and retraining recovered it only in part, to 0.675 in 2026. A model of this kind should therefore be monitored by month, retrained after each regulatory change, and used to prioritize the review of calls rather than to take administrative decisions automatically. The code, tests and a pre-registration of the next round of improvements are openly available, so that the results can be reproduced and the model re-evaluated as new data are published.

BACKMATTER

**Data and Code Availability.** The data are publicly available from the OECE open data portal (https://www.gob.pe/14272-acceder-al-portal-de-datos-abiertos-del-oece); the tables used were downloaded on 30 November 2026. The code, tests, Docker image definition and reproduction script are available at https://github.com/Rommel0569/oece-leak (version v1.1-h4) under the MIT license.

DECLARATIONS

**Funding.** This research received no internal or external funding.

**Competing interests.** The authors declare no competing interests.

**Ethics approval.** Not applicable. The study uses public administrative data on procurement procedures and contains no personal data.

**Use of AI-assisted tools.** [Declarar aquí el uso de herramientas de IA si la revista lo exige.]

**Author Contributions.** Rommel Chambi: Conceptualization, Data curation, Methodology, Software, Formal analysis, Investigation, Writing – original draft. Víctor Manuel Cornejo Aparicio: Supervision, Validation, Writing – review & editing.

REFERENCES
