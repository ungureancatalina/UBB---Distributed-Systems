# Random Forest experiment

Trained: 2026-11-09T08:59:05+00:00. Dataset fingerprint (sha256-lf-v1): `35301799516cd98d82070d0d441185e94b209d8776d17fa0da0cffe30473fd3b`. Historical training-file MD5 (provenance only): `1f00e550811683366f547ccc12136101`. Serialized models require scikit-learn==1.9.1.

## Final evaluation

| target | feature_set | train_r2 | cv_r2 | r2 | mae | rmse |
| --- | --- | --- | --- | --- | --- | --- |
| engagement_rate | all | 0.442897 | 0.283788 | 0.274443 | 0.017342 | 0.023695 |
| engagement_rate | video_only | 0.320915 | 0.232498 | 0.266588 | 0.017378 | 0.023823 |
| log_views | all | 0.65282 | 0.594725 | 0.597773 | 0.854235 | 1.118485 |
| log_views | video_only | 0.330546 | 0.24548 | 0.283662 | 1.164752 | 1.492634 |
| rel_log_views | all | 0.038338 | 0.025247 | 0.017353 | 0.632608 | 0.897195 |
| rel_log_views | video_only | 0.03511 | 0.024431 | 0.015232 | 0.633541 | 0.898163 |

CV = pooled row-weighted out-of-fold scores averaged over shuffled channel repeats. CV is reused for selection, so it can be optimistic; it is not nested CV. The final test scores use every row in the original held-out partition.

The winner maximizes mean repeated pooled OOF R² on training channels. Fewer trees break numerical ties. No test metric influences the decision. Stage ranks and final selection flags are recorded in tuning_grid.csv; the complete design is in src/models/README.md.

## Selected parameters

- `engagement_rate|all`: `{"n_estimators": 96, "max_depth": 8, "min_samples_leaf": 0.01, "min_samples_split": 0.02, "max_features": 0.5, "max_samples": 0.5, "bootstrap": true, "channel_weight": false}`
- `engagement_rate|video_only`: `{"n_estimators": 192, "max_depth": 8, "min_samples_leaf": 0.01, "min_samples_split": 0.02, "max_features": 0.5, "max_samples": 0.5, "bootstrap": true, "channel_weight": false}`
- `log_views|all`: `{"n_estimators": 96, "max_depth": 8, "min_samples_leaf": 0.01, "min_samples_split": 0.02, "max_features": 0.5, "max_samples": 0.5, "bootstrap": true, "channel_weight": false}`
- `log_views|video_only`: `{"n_estimators": 192, "max_depth": 10, "min_samples_leaf": 0.003, "min_samples_split": 0.01, "max_features": "sqrt", "max_samples": 0.7, "bootstrap": true, "channel_weight": true}`
- `rel_log_views|all`: `{"n_estimators": 192, "max_depth": 8, "min_samples_leaf": 0.01, "min_samples_split": 0.02, "max_features": 0.5, "max_samples": 0.5, "bootstrap": true, "channel_weight": false}`
- `rel_log_views|video_only`: `{"n_estimators": 96, "max_depth": 8, "min_samples_leaf": 0.01, "min_samples_split": 0.02, "max_features": 0.5, "max_samples": 0.5, "bootstrap": true, "channel_weight": false}`

## Comparison

| target | feature_set | model | r2 | mae | rmse |
| --- | --- | --- | --- | --- | --- |
| engagement_rate | all | mean_baseline | -0.000169 | 0.020222 | 0.027821 |
| engagement_rate | all | ridge | 0.231611 | 0.017961 | 0.024385 |
| engagement_rate | video_only | mean_baseline | -0.000169 | 0.020222 | 0.027821 |
| engagement_rate | video_only | ridge | 0.187544 | 0.0183 | 0.025074 |
| log_views | all | mean_baseline | -0.012154 | 1.396002 | 1.774262 |
| log_views | all | ridge | 0.556835 | 0.858262 | 1.174024 |
| log_views | video_only | mean_baseline | -0.012154 | 1.396002 | 1.774262 |
| log_views | video_only | ridge | 0.326386 | 1.129001 | 1.447438 |
| rel_log_views | all | mean_baseline | -1.2e-05 | 0.6387 | 0.905088 |
| rel_log_views | all | ridge | 0.006207 | 0.637896 | 0.902269 |
| rel_log_views | video_only | mean_baseline | -1.2e-05 | 0.6387 | 0.905088 |
| rel_log_views | video_only | ridge | 0.00602 | 0.637826 | 0.902354 |
| engagement_rate | all | decision_tree | 0.206263 | 0.018175 | 0.024784 |
| engagement_rate | video_only | decision_tree | 0.217371 | 0.017488 | 0.02461 |
| log_views | all | decision_tree | 0.576233 | 0.884988 | 1.148043 |
| log_views | video_only | decision_tree | 0.249824 | 1.194294 | 1.527482 |
| rel_log_views | all | decision_tree | 0.009919 | 0.636055 | 0.900583 |
| rel_log_views | video_only | decision_tree | 0.011412 | 0.635313 | 0.899903 |
| engagement_rate | all | random_forest | 0.274443 | 0.017342 | 0.023695 |
| engagement_rate | video_only | random_forest | 0.266588 | 0.017378 | 0.023823 |
| log_views | all | random_forest | 0.597773 | 0.854235 | 1.118485 |
| log_views | video_only | random_forest | 0.283662 | 1.164752 | 1.492634 |
| rel_log_views | all | random_forest | 0.017353 | 0.632608 | 0.897195 |
| rel_log_views | video_only | random_forest | 0.015232 | 0.633541 | 0.898163 |

## Feature reliance

- `engagement_rate|all`: topic_politics (0.1130 R² drop), log_channel_subscribers (0.0734 R² drop), age_days (0.0648 R² drop), topic_lifestyle_sociology (0.0361 R² drop), log_channel_avg_views (0.0263 R² drop)
- `engagement_rate|video_only`: age_days (0.2146 R² drop), topic_politics (0.1404 R² drop), topic_society (0.0498 R² drop), topic_lifestyle_sociology (0.0411 R² drop), n_topics (0.0225 R² drop)
- `log_views|all`: log_channel_avg_views (0.7227 R² drop), log_channel_subscribers (0.0521 R² drop), log_duration (0.0241 R² drop), log_channel_video_count (0.0212 R² drop), age_days (0.0021 R² drop)
- `log_views|video_only`: log_duration (0.0355 R² drop), topic_action_adventure_game (0.0239 R² drop), title_length (0.0200 R² drop), has_captions (0.0193 R² drop), cat_gaming (0.0162 R² drop)
- `rel_log_views|all`: age_days (0.0280 R² drop), log_duration (0.0099 R² drop), log_channel_video_count (0.0023 R² drop), log_description_length (0.0017 R² drop), log_channel_avg_views (0.0015 R² drop)
- `rel_log_views|video_only`: age_days (0.0250 R² drop), log_duration (0.0087 R² drop), log_description_length (0.0016 R² drop), has_captions (0.0005 R² drop), title_uppercase_ratio (0.0004 R² drop)

## Generalization and limitations

Forest averaging reduces the variance of a single tree; correlated videos still let small leaves memorize channels. The sensitivity plot uses training channels only; its 3-fold baseline differs from repeated 5-fold selection. All one-factor comparisons use 32 trees except the tree-count experiment, so each non-tree-count change has a common reference. Interactions remain confounded in the bounded candidate search.

Impurity importance favors continuous/high-cardinality predictors. Permutation importance uses a fixed proportional sample retaining every held-out channel (see CSV for counts), after selection. Its standard deviation is shuffle variability, not a confidence interval. Correlated predictors share reliance and shuffling can create unrealistic combinations; group totals are descriptive sums, not joint group permutation importance. R² drops are not a variance decomposition and can exceed the original R² if shuffling produces negative R². Feature reliance is not causal influence.

Ordinary row-level OOB validation cannot guarantee independent channels and is not used for selection. Channel statistics were measured after some videos; preprocessing (cap, imputation, vocabulary and variance filters) used the original full dataset. These inherited limitations are documented rather than changing the team's shared experiment. rel_log_views subtracts the channel MEDIAN log views; near-zero R² indicates limited metadata signal. The sample favors popular English-language channels.

- `engagement_rate|all`: train–CV gap 0.1591; CV–test gap 0.0093. These describe channel generalization, not a formal statistical significance test.

- `engagement_rate|video_only`: train–CV gap 0.0884; CV–test gap -0.0341. These describe channel generalization, not a formal statistical significance test.

- `log_views|all`: train–CV gap 0.0581; CV–test gap -0.0030. These describe channel generalization, not a formal statistical significance test.

- `log_views|video_only`: train–CV gap 0.0851; CV–test gap -0.0382. These describe channel generalization, not a formal statistical significance test.

- `rel_log_views|all`: train–CV gap 0.0131; CV–test gap 0.0079. These describe channel generalization, not a formal statistical significance test.

- `rel_log_views|video_only`: train–CV gap 0.0107; CV–test gap 0.0092. These describe channel generalization, not a formal statistical significance test.
