# Gradient Boosting (XGBoost)

Six models: three targets, two feature sets. Same channel train/test split as the team.

Four predefined candidates, five-fold cross-validation grouped by channel on training data only. Selection minimizes mean fold RMSE; CV R2 is a mean of fold R2 values. The selected model is refitted on all training rows, then evaluated on test. No early stopping or test-based tuning is used.

| target | feature_set | train_r2 | cv_r2 | r2 | mae | rmse |
| --- | --- | --- | --- | --- | --- | --- |
| engagement_rate | all | 0.55509 | 0.2818 | 0.33876 | 0.016533 | 0.022621 |
| engagement_rate | video_only | 0.540537 | 0.293162 | 0.294751 | 0.016837 | 0.023361 |
| log_views | all | 0.706695 | 0.62373 | 0.613005 | 0.827383 | 1.097103 |
| log_views | video_only | 0.48389 | 0.261798 | 0.363685 | 1.093379 | 1.406794 |
| rel_log_views | all | 0.101955 | 0.026861 | 0.01907 | 0.632518 | 0.896411 |
| rel_log_views | video_only | 0.089375 | 0.027241 | 0.016387 | 0.633719 | 0.897636 |

Gain importance describes training reliance, not causal effects. The inherited limitations of the shared dataset apply: snapshot channel statistics, popular-channel selection, and shared preprocessing. CV scores are used for selection, not an independent final evaluation. Results are per video.
