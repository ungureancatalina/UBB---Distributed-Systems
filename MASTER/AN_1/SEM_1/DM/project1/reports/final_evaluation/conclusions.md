# Final comparison

Same channel-disjoint test partition, same targets and metrics. All values below were recomputed from saved models; this evaluator never fits models. Ridge represents the linear family, matching the existing team comparison. Unpruned/depth-3 trees and OLS/Lasso remain in the original reports.

| target | feature_set | model | r2 | mae | rmse |
| --- | --- | --- | --- | --- | --- |
| engagement_rate | all | mean_baseline | -0.000169 | 0.020222 | 0.027821 |
| engagement_rate | all | ridge | 0.231611 | 0.017961 | 0.024385 |
| engagement_rate | all | decision_tree | 0.206263 | 0.018175 | 0.024784 |
| engagement_rate | all | random_forest | 0.274443 | 0.017342 | 0.023695 |
| engagement_rate | all | gradient_boosting | 0.33876 | 0.016533 | 0.022621 |
| engagement_rate | video_only | mean_baseline | -0.000169 | 0.020222 | 0.027821 |
| engagement_rate | video_only | ridge | 0.187544 | 0.0183 | 0.025074 |
| engagement_rate | video_only | decision_tree | 0.217371 | 0.017488 | 0.02461 |
| engagement_rate | video_only | random_forest | 0.266588 | 0.017378 | 0.023823 |
| engagement_rate | video_only | gradient_boosting | 0.294751 | 0.016837 | 0.023361 |
| log_views | all | mean_baseline | -0.012154 | 1.396002 | 1.774262 |
| log_views | all | ridge | 0.556835 | 0.858262 | 1.174024 |
| log_views | all | decision_tree | 0.576233 | 0.884988 | 1.148043 |
| log_views | all | random_forest | 0.597773 | 0.854235 | 1.118485 |
| log_views | all | gradient_boosting | 0.613005 | 0.827383 | 1.097103 |
| log_views | video_only | mean_baseline | -0.012154 | 1.396002 | 1.774262 |
| log_views | video_only | ridge | 0.326386 | 1.129001 | 1.447438 |
| log_views | video_only | decision_tree | 0.249824 | 1.194294 | 1.527482 |
| log_views | video_only | random_forest | 0.283662 | 1.164752 | 1.492634 |
| log_views | video_only | gradient_boosting | 0.363685 | 1.093379 | 1.406794 |
| rel_log_views | all | mean_baseline | -1.2e-05 | 0.6387 | 0.905088 |
| rel_log_views | all | ridge | 0.006207 | 0.637896 | 0.902269 |
| rel_log_views | all | decision_tree | 0.009919 | 0.636055 | 0.900583 |
| rel_log_views | all | random_forest | 0.017353 | 0.632608 | 0.897195 |
| rel_log_views | all | gradient_boosting | 0.01907 | 0.632518 | 0.896411 |
| rel_log_views | video_only | mean_baseline | -1.2e-05 | 0.6387 | 0.905088 |
| rel_log_views | video_only | ridge | 0.00602 | 0.637826 | 0.902354 |
| rel_log_views | video_only | decision_tree | 0.011412 | 0.635313 | 0.899903 |
| rel_log_views | video_only | random_forest | 0.015232 | 0.633541 | 0.898163 |
| rel_log_views | video_only | gradient_boosting | 0.016387 | 0.633719 | 0.897636 |

Maximum metric difference versus matching existing shared CSV rows: 2.22e-16.

## Observed results

- `engagement_rate`, `all`: highest observed test R2 is 0.3388 (XGBoost). XGBoost: R2 0.3388, MAE 0.016533, RMSE 0.022621. 
- `engagement_rate`, `video_only`: highest observed test R2 is 0.2948 (XGBoost). XGBoost: R2 0.2948, MAE 0.016837, RMSE 0.023361. 
- `log_views`, `all`: highest observed test R2 is 0.6130 (XGBoost). XGBoost: R2 0.6130, MAE 0.827383, RMSE 1.097103. 
- `log_views`, `video_only`: highest observed test R2 is 0.3637 (XGBoost). XGBoost: R2 0.3637, MAE 1.093379, RMSE 1.406794. 
- `rel_log_views`, `all`: highest observed test R2 is 0.0191 (XGBoost). XGBoost: R2 0.0191, MAE 0.632518, RMSE 0.896411. 
- `rel_log_views`, `video_only`: highest observed test R2 is 0.0164 (XGBoost). XGBoost: R2 0.0164, MAE 0.633719, RMSE 0.897636. 

## Conclusions

- Engagement: XGBoost MAE is 1.65 percentage points versus 2.02 for predicting the training mean. This is an observed MAE reduction of 18.2% on this test.

- Absolute views: XGBoost R2 is 0.613 with all inputs and 0.364 without explicit channel statistics.

- Relative performance: the largest observed R2 across compared models is 0.019. Interpret this as the measured metadata signal, without claiming that other data could not improve it.

- Greater model complexity does not guarantee the best score in every target/feature combination. The table reports the outcome even when XGBoost loses. Ranking test scores here is descriptive; no model is tuned again based on this table.

## Limitations

The inherited dataset/protocol is preserved. Channel statistics were collected after publication; video ages vary, and shared preprocessing inspected the full dataset. Channels were selected from popular charts. Relative views use the channel's observed median. These are observational results, not causal claims or a strictly prospective publication-time validation. R2 is not classification accuracy; MAE is not an individual prediction interval.
