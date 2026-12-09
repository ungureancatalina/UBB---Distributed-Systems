# src/models/: the models (1: Linear Regression baseline, 2: Decision Tree, 3: Random Forest)

`linear_regression.py` is **one self-contained file**: training, evaluation, saving, a command-line report and a web
interface. The other models (Decision Tree, Random Forest, Gradient Boosting) should follow the same idea.

## Run it
From the repository root, with the virtual environment active (`pip install -r requirements.txt`) and
`data/processed/dataset_model.csv` in place:

```bash
python src/models/linear_regression.py train          # ~2-3 min the first time; later runs skip (model already saved)
python src/models/linear_regression.py train --force  # retrain anyway
python src/models/linear_regression.py report         # print the saved results, no training
python src/models/linear_regression.py app            # web interface (same as: streamlit run src/models/linear_regression.py)
```

Created by `train`:
| File | Content |
|---|---|
| `models/linear_regression.joblib` | all 18 fitted models (small, 43 KB, safe to commit) |
| `reports/results.csv` | test scores of every model (the comparison table for the final slide) |
| `reports/linear_regression/coefficients.csv` | coefficient, cluster-robust standard error, p-value, 95% CI |
| `reports/linear_regression/*.png` | coefficient plots and diagnostics (predicted vs actual, residuals, QQ-plot) |

`train` skips the work if the saved model was built from the same data (checked by file hash). Change the data and it
retrains by itself.

## What is trained
**3 models x 3 targets x 2 feature sets = 18 models**, each fitted independently (they are *not* combined):

| | Options |
|---|---|
| **Models** | `linear_regression` (OLS, no penalty), `ridge` (L2 penalty), `lasso` (L1 penalty, zeroes useless features) |
| **Targets** | `engagement_rate` (primary), `log_views`, `rel_log_views` |
| **Feature sets** | `all` (video + channel features) and `video_only` (without the channel features) |

How:
1. Train on the `split == "train"` channels, test on the unseen `split == "test"` channels.
2. Features are standardized (`StandardScaler`) inside a pipeline; hour, weekday and month are encoded as sin/cos so
   that 23:00 is close to 00:00.
3. Ridge/Lasso strength (`alpha`) is chosen by 5-fold cross-validation **grouped by channel** (a channel is never
   in both the fitting and validation part).
4. The OLS coefficient table uses **standard errors clustered by channel**, because videos of one channel are not independent.
5. Every model is compared with the **mean baseline** (always predict the training average).

Metrics: R² (share of variance explained, 0 = no better than the mean), MAE and RMSE (in the unit of the target).

## Results (test channels never seen in training)
| Target | all features (Ridge) | video only (Ridge) |
|---|---|---|
| `engagement_rate` | R² 0.232, MAE 0.0180 (mean baseline 0.0202) | R² 0.188 |
| `log_views` | R² 0.557, MAE 0.858 (mean baseline 1.396) | R² 0.326 |
| `rel_log_views` | R² 0.006 | R² 0.006 |

Reading them:
- Engagement is only partly predictable from metadata (~23%). A linear model gets about 1.8 percentage points of
  average error, vs 2.0 for guessing the mean.
- `log_views` is mostly explained by **channel size**: drop the channel features and R² falls from 0.56 to 0.33.
- `rel_log_views` removes channel size, and what is left is **essentially unpredictable** from title, duration and
  posting time. That is a finding, not a bug.
- OLS, Ridge and Lasso end up within ~0.01 R² of each other, so the baseline is stable. Lasso keeps 39 of 57 columns
  for engagement.
- These are the numbers the next models have to beat, on the same split and the same metrics.

## The web interface
`app` starts a local Streamlit page (it only *loads* the saved models, it never trains). Sidebar: choose the **target**,
the **feature set** and the **model**. Three tabs:
- **Predict a video:** fill in a hypothetical video (title, duration, publish time, category, captions, channel size...).
  It builds the same features as in training, runs the chosen model and shows the predicted value, the training
  average and the typical error, plus which inputs pushed the prediction up or down.
- **Model results:** the score table and an R² bar chart for the chosen target, and the coefficients of the chosen model.
- **About:** short explanation of data, metric and limits.

Predictions are indicative: with R² ~0.23 the typical error (about 1.8 pp for engagement) is of the same order as
the effect you are trying to see. Use the page to explore, not as a verdict about a video.

## Adding the next model
Reuse the same input and output so the comparison is fair:
- read `data/processed/dataset_model.csv`; `X = df.drop(columns=ID_COLS + TARGET_COLS)`
- fit on `split == "train"`, score on `split == "test"`, report R², MAE, RMSE
- write rows to `reports/results.csv` (the script only replaces its own rows) and save the model to `models/<name>.joblib`

---

# Model 2: Decision Tree

`decision_tree.py` follows the same idea as the baseline: **one file** with training, evaluation, saving, a report
and a web interface. The interface reuses the baseline's feature-building code, so both models see exactly the same
inputs for a hypothetical video.

## Run it
```bash
python src/models/decision_tree.py train          # ~18 min the first time (20 cores); later runs skip
python src/models/decision_tree.py train --force  # retrain anyway
python src/models/decision_tree.py report         # print the saved results, no training
python src/models/decision_tree.py app            # web interface
```

Created by `train`:
| File | Content |
|---|---|
| `models/decision_tree.joblib` | the 12 tuned + depth-3 trees (the unpruned ones are not saved: 20 MB, only their scores are kept), importances, depth curves, rules |
| `reports/results.csv` | rows `decision_tree_default`, `decision_tree`, `decision_tree_shallow` (other models' rows are kept) |
| `reports/decision_tree/tuning_grid.csv` | cross-validation score of every setting tried, ranked |
| `reports/decision_tree/depth_curve*.png/.csv` | train vs. cross-validation vs. test R² as the tree gets deeper (overfitting picture) |
| `reports/decision_tree/importance_*.png`, `feature_importance.csv` | permutation importance on test channels (+ impurity importance) |
| `reports/decision_tree/tree_depth3_*.png`, `rules_depth3.txt` | a depth-3 tree drawn as a picture / as text rules, for slides |
| `reports/decision_tree/diagnostics_*.png` | predicted vs. actual and residuals of the tuned tree |

## What is trained
**3 trees x 3 targets x 2 feature sets = 18 models**, same split, same targets, same feature sets as the baseline:

| Tree | Why it is there |
|---|---|
| `decision_tree_default` | sklearn defaults, grown until every leaf is one video: shows overfitting |
| `decision_tree` | **the real model**: size chosen by cross-validation (this one is compared with the others) |
| `decision_tree_shallow` | depth 3, small enough to read and put on a slide |

How the tuned tree is chosen:
1. Trees need no scaling and no sin/cos: a split is a threshold, so the raw columns are used.
2. Grid: `max_depth` 3–14 or unlimited, `min_samples_leaf` 50–8000, and `channel_weight` (every channel counts the
   same in the fit, instead of every video; channels have between a few and 250 videos). 198 settings.
3. Each setting is scored with **3 repeats x 5-fold cross-validation grouped by channel** (different channel shuffles),
   on the training channels only. The score is the R² of the pooled out-of-fold predictions, averaged over repeats:
   with only ~115 channels per fold, single folds are very noisy (±0.05 R²), and a single 5-fold run picked
   unstable settings.
4. The best setting is refit on all training channels and scored **once** on the test channels.

### The key finding during tuning: trees memorize channels
A first version used the usual small leaves (1–800 videos). The tuned tree reached train R² 0.73 but only 0.14 on
test for engagement. Reason: all videos of a channel share the same `channel_*` values (and often the same category /
topics), so a small leaf can contain one single channel, and the tree learns *"this channel has high engagement"*,
which is useless for a new channel. **Large leaves (hundreds to thousands of videos) force every rule to hold across
several channels**, and weighting channels equally stops big channels from dominating. That moved the engagement
R² from 0.14 to 0.21, and the cross-validation and test curves now agree (see `depth_curve_*.png`).

## Results (test channels never seen in training)
| Target | Features | Tuned tree R² | Ridge R² | Unpruned tree R² | Chosen setting |
|---|---|---|---|---|---|
| `engagement_rate` | all | 0.206 (MAE 0.0182) | **0.232** | -0.639 | depth 4, leaf ≥ 300, channel-weighted, 14 leaves |
| `engagement_rate` | video only | **0.217** (MAE **0.0175**) | 0.188 | -0.375 | depth 6, leaf ≥ 200, channel-weighted, 42 leaves |
| `log_views` | all | **0.576** (MAE 0.885) | 0.557 | 0.033 | depth 4, leaf ≥ 500, 15 leaves |
| `log_views` | video only | 0.250 | **0.326** | -0.369 | depth 6, leaf ≥ 1000, 30 leaves |
| `rel_log_views` | all | **0.010** | 0.006 | -1.300 | depth 4, leaf ≥ 6000, 9 leaves |
| `rel_log_views` | video only | **0.011** | 0.006 | -1.197 | depth 4, leaf ≥ 6000, 9 leaves |

Reading them:
- **Overfitting is the main story of a single tree.** The unpruned tree fits training perfectly (R² = 1.0, ~98,000
  leaves) and is *worse than predicting the mean* on new channels. The tuned trees have only 9–42 leaves.
- **Tuned, the tree is about as good as Ridge**: better on 4 of 6 combinations, worse on 2. With video-only
  features it improves engagement error over Ridge (MAE 1.75 pp vs 1.83 for Ridge); the Random Forest comparison appears below.
- **What the tree uses** (permutation importance, engagement): `age_days`, the *politics* and *lifestyle* topics,
  and channel size (`log_channel_avg_views`). Politics / society videos get clearly more likes and comments per view.
  For `log_views` with all features, almost everything is `log_channel_avg_views` (channel size again).
- **Readable rules** (depth-3 tree, engagement): smaller channels (< ~370k subscribers) posting politics get ~7.6%
  engagement vs ~3.2% for the average video; on big channels, very recent videos (< 2 months) have lower engagement.
- `rel_log_views` stays unpredictable for trees too (R² 0.01), which confirms the baseline's conclusion.
- A single tree is unstable (a different sample gives different splits) and predicts in steps. Random Forest and
  Gradient Boosting average many trees; Model 3 below tests whether this improves generalization, and Gradient Boosting remains assigned to Person 4.

## The web interface
`app` starts a local Streamlit page (it only loads the saved trees). Sidebar: target, feature set, and which of the
tuned or depth-3 tree. Tabs:
- **Predict a video:** the same form as the baseline; shows the prediction and **the path the video takes through the
  tree** (each rule, the video's value, how many training videos passed there).
- **Model results:** R² of all models in `reports/results.csv` side by side, the tree scores, the depth curve and
  the permutation importance.
- **Tree:** the depth-3 tree as a picture and as text rules.
- **About:** what a tree is, why the leaves are so big, limits.

---

# Model 3: Random Forest

`random_forest.py` implements Person 3's contribution: six separately optimized Random Forest regressors, grouped hyperparameter selection, feature importance, overfitting analysis, diagnostics, reproducible reports, saved inference and a Streamlit application. It follows `decision_tree.py` and reuses the baseline's feature selection, feature construction, metrics, checksum, channel presets and shared CSV writer. The existing dataset and the other models are preserved.

**Status: complete.** The full experiment produced six fitted models and their analytical outputs. The automated suite contains 36 tests; Streamlit inference has been checked for all target/feature combinations. [The experiment report](../../reports/random_forest/report.md) contains the observed results and limitations.

## Objective and ensemble theory

The primary question is how much `engagement_rate` can be predicted for a video from a channel absent during fitting. The secondary questions concern absolute views (`log_views`) and performance relative to the channel (`rel_log_views`).

A regression tree learns thresholds and predicts the mean target within each terminal leaf. A Random Forest averages many trees. With bootstrapping, each tree sees a different sample drawn with replacement; random feature selection at each split further reduces similarity between trees. Averaging reduces variance when trees make partly different errors. It can yield smoother, more stable predictions than one tree, while retaining nonlinear thresholds and interactions. It does not guarantee better generalization: all trees can still learn the same channel-specific pattern. Leaf size, depth, sample size, feature selection and validation by channel therefore matter alongside the number of trees.

Increasing the tree count mainly stabilizes the average; it does not remove bias or channel memorization. Restricting tree complexity can reduce variance while increasing bias. Unbootstrapped candidates have no bootstrap sample variation; feature subsampling can still diversify them. An unbootstrapped candidate using every feature can produce nearly identical trees apart from random tie-breaking, so merely increasing its tree count may add little. Forests use the raw numeric/one-hot columns, without standardization or the linear model's cyclical transformations.

## Dataset, targets and features

The current shared `data/processed/dataset_model.csv` contains **123,510 videos, 719 channels, 61 columns and 54 candidate predictors**. Verified partitions are **98,340 training rows / 575 channels** and **25,170 test rows / 144 channels**, with no overlapping channel IDs, no missing values and video ages 30-1094 days. A channel contributes at most 250 videos. Loading validates the schema, numeric values and split integrity; it never regenerates the dataset.

| Target | Meaning | Feature sets |
|---|---|---|
| `engagement_rate` (primary) | `(likes + comments) / views`, already capped during shared preprocessing | `all`, `video_only` |
| `log_views` | Natural logarithm `log(1 + views)` | `all`, `video_only` |
| `rel_log_views` | `log_views` minus the channel's **median** `log_views` | `all`, `video_only` |

The relative target uses a median in the actual preprocessing code, even where older project prose says average. Exponentiating it gives an approximate ratio to the channel's typical video, not an arithmetic mean view count. Exponentiating a prediction of `log_views` is also not a bias-corrected estimate of expected views.

`all` uses 54 columns; `video_only` uses 50 and excludes channel-related columns exactly as the existing `select_features` helper does. IDs, split flags, all three targets and raw outcomes never enter the predictor matrix. `channel_id` only determines grouping or optional fit weights. The original feature order is saved and reused for manual-input prediction.

## Training and hyperparameter selection

A complete `train` run optimizes and fits all **3 targets x 2 feature sets = 6 models** independently. Only the existing `split == "train"` rows may influence hyperparameters; the existing `split == "test"` rows supply final held-out metrics after selection. No random video split is introduced.

The default protocol is deliberately staged instead of an expensive Cartesian grid:

1. Screen 12 designed structural candidates using 32 trees, three grouped folds, and a deterministic subset of whole training channels with approximately 30,000 rows. Keeping whole channels prevents screening from treating correlated videos as independent units.
2. Retain the three most promising settings and evaluate them with 96 trees on the complete training partition, using **two shuffled repeats of five-fold GroupKFold**.
3. For the winning structure, compare 96 and 192 trees with the same repeated full-training grouped validation. Refit the selected configuration on all training rows, then evaluate on the unchanged test partition.

The candidate designs investigate `max_depth`, `min_samples_leaf`, `min_samples_split`, `max_features`, `max_samples`, `bootstrap` and optional `channel_weight`. Leaf sizes are fractions of the rows in each fitting partition (0.001-0.06); split sizes are either the integer 2 or a fraction (0.01-0.12). This keeps regularization comparable when moving from the screening subset to full training. A fractional leaf threshold is applied to the number of rows supplied to a fit, rather than imposing a fixed number of channels. Bootstrap sample sizes are only set when bootstrapping is enabled. Optional inverse-frequency channel weights are computed from the fitting rows only and normalized to mean one. With bootstrapping disabled, every channel has equal total weight in the fitted objective. In the installed scikit-learn 1.9.1, bootstrapping draws rows with probabilities proportional to the supplied sample weights, so channels have equal draw mass in expectation; realized contributions vary across trees. This is still a bootstrap over rows, not whole channels. The shared headline metrics remain unweighted per-video metrics for comparability with teammates, regardless of the fitting weights. These library-specific semantics are one reason the exact scikit-learn version is recorded and checked by the cache.

The 12 screening designs below all use 32 trees; full-data refinement and the final tree-count comparison replace only their tree count. Fractional `max_features` values are shares of available predictors. `None` means unlimited depth or no bootstrap fraction, as applicable.

| Candidate | Depth | Leaf fraction | Minimum split | Features | Bootstrap fraction | Bootstrap | Channel weight |
|---|---|---|---|---|---|---|---|
| 1 | None | 0.001 | 2 | 1.0 | 0.8 | yes | no |
| 2 | 12 | 0.003 | 2 | 0.7 | 0.7 | yes | no |
| 3 | 8 | 0.005 | 0.02 | 1.0 | 0.7 | yes | yes |
| 4 | 6 | 0.010 | 0.04 | 0.7 | 0.7 | yes | yes |
| 5 | 5 | 0.020 | 0.04 | 1.0 | 0.8 | yes | no |
| 6 | 4 | 0.030 | 0.06 | 0.7 | 0.6 | yes | yes |
| 7 | 8 | 0.010 | 0.02 | 0.5 | 0.5 | yes | no |
| 8 | 6 | 0.005 | 0.02 | 1.0 | None | no | yes |
| 9 | 4 | 0.060 | 0.12 | 1.0 | 0.8 | yes | no |
| 10 | 10 | 0.003 | 0.01 | sqrt | 0.7 | yes | yes |
| 11 | 6 | 0.020 | 0.04 | 0.5 | None | no | no |
| 12 | 5 | 0.010 | 0.04 | 1.0 | 0.5 | yes | yes |

Every repeat gives each training row exactly one out-of-fold prediction, with no channel shared between a fitting fold and its validation fold. R², MAE and RMSE are calculated on those **pooled out-of-fold predictions**, then averaged across repeats. This differs from averaging fold-level R² values, which can be unstable when channel distributions differ. Reported repeat variability describes these channel shuffles, not a statistical confidence interval. CV is used for selection and is consequently subject to selection optimism; this is not nested CV. The untouched test channels remain the final generalization check.

A limited designed search is practical on a Windows development machine, covers meaningful bias/variance settings, and records all examined candidates rather than claiming exhaustive optimization. Defaults use `--jobs 2` to parallelize trees only; candidates, folds and permutation columns are processed sequentially to avoid nested process pools and excess memory use. The exact realized protocol and sample sizes are saved with each experiment. Runtime depends on CPU and chosen complexity.

### Selected configurations and evaluation

Final values below were read from the trained bundle, `summary.json`, `tuning_grid.csv` and `reports/results.csv`; none are inferred from the earlier models. The final report contains one row for every target/feature-set pair with selected parameters, training R², pooled grouped CV metrics, and full-test R²/MAE/RMSE. Only rows with `model == "random_forest"` are replaced in the shared CSV on a successful official run.

| Target | Features | Training R² | Grouped CV R² | Test R² | Test MAE | Test RMSE |
|---|---|---|---|---|---|---|
| `engagement_rate` | all | 0.442897 | 0.283788 | 0.274443 | 0.017342 | 0.023695 |
| `engagement_rate` | video_only | 0.320915 | 0.232498 | 0.266588 | 0.017378 | 0.023823 |
| `log_views` | all | 0.652820 | 0.594725 | 0.597773 | 0.854235 | 1.118485 |
| `log_views` | video_only | 0.330546 | 0.245480 | 0.283662 | 1.164752 | 1.492634 |
| `rel_log_views` | all | 0.038338 | 0.025247 | 0.017353 | 0.632608 | 0.897195 |
| `rel_log_views` | video_only | 0.035110 | 0.024431 | 0.015232 | 0.633541 | 0.898163 |

All selected models use `bootstrap=True`. Every target/feature pair was tuned separately; matching final structures are an observed search outcome.

| Target / features | Trees | Depth | Leaf fraction | Minimum split | Features per split | Bootstrap fraction | Channel weight |
|---|---|---|---|---|---|---|---|
| `engagement_rate\|all` | 96 | 8 | 0.01 | 0.02 | 0.5 | 0.5 | no |
| `engagement_rate\|video_only` | 192 | 8 | 0.01 | 0.02 | 0.5 | 0.5 | no |
| `log_views\|all` | 96 | 8 | 0.01 | 0.02 | 0.5 | 0.5 | no |
| `log_views\|video_only` | 192 | 10 | 0.003 | 0.01 | sqrt | 0.7 | yes |
| `rel_log_views\|all` | 192 | 8 | 0.01 | 0.02 | 0.5 | 0.5 | no |
| `rel_log_views\|video_only` | 96 | 8 | 0.01 | 0.02 | 0.5 | 0.5 | no |

At the full 98,340-row fit, leaf fractions 0.01 and 0.003 correspond to minimum leaf thresholds of 984 and 296 rows, respectively; each CV fit recomputes its threshold from its own fitting partition. Selection used the grouped scores, not these final test values.

| Target | Features | Ridge test R² | Tuned tree test R² | Forest test R² |
|---|---|---|---|---|
| `engagement_rate` | all | 0.231611 | 0.206263 | 0.274443 |
| `engagement_rate` | video_only | 0.187544 | 0.217371 | 0.266588 |
| `log_views` | all | 0.556835 | 0.576233 | 0.597773 |
| `log_views` | video_only | 0.326386 | 0.249824 | 0.283662 |
| `rel_log_views` | all | 0.006207 | 0.009919 | 0.017353 |
| `rel_log_views` | video_only | 0.006020 | 0.011412 | 0.015232 |

The forest improves test R² over the tuned single tree in all six combinations and over Ridge in five. The exception is `log_views` without channel features: forest 0.283662 versus Ridge 0.326386, despite improving over the tree's 0.249824. Averaging nonlinear trees therefore does not guarantee a gain over a linear model; the bounded search and stronger regularization may also limit performance. This comparison does not isolate a unique cause or establish statistical significance.

Engagement is better captured than by the earlier models: test R² is 0.274443 with all features and 0.266588 without channel statistics. MAE is about 1.73-1.74 percentage points, compared with the mean baseline's 2.02 percentage points. With all features, `log_views` reaches R² 0.597773; removing channel statistics reduces it to 0.283662, reinforcing the role of channel scale. Relative views remain weakly predictable: R² 0.017353 and 0.015232 explain only around 1.5-1.7% of test variation, even though these are modest improvements over the earlier models.

The completed run used four tree workers, took approximately **23 minutes 31 seconds** before final serialization/report writing, and originally produced a **1,651,664-byte (~1.58 MiB)** bundle before the metadata-only portability migration; the current size is recorded in `summary.json`. Screening retained exactly **30,000 rows from 176 complete training channels**. The tuning table has 102 stage entries across all six models, including reused 96-tree scores in the tree-count stage; the sensitivity table has 62 settings. Recorded versions: Python 3.13.0, scikit-learn 1.9.1, NumPy 2.5.4 and pandas 3.1.1. Original byte-level training MD5 (provenance only): `1f00e550811683366f547ccc12136101`. The portable compatibility fingerprint is documented below.

The comparison report reads the actual mean-baseline, Ridge and tuned Decision Tree rows from the shared results CSV. The forest is not required to win. A worse score can reflect limited signal, averaging bias, correlated trees, residual channel memorization or a limited search; the metric alone cannot identify the cause. A relative-view R² close to zero indicates little predictive information in these features, not a defective implementation.

## Feature importance and interpretation

Two complementary analyses are produced for all six models:

- **Impurity importance:** the forest's `feature_importances_`, aggregated over fitted trees. It describes training split reliance, favors continuous/high-cardinality predictors and can divide reliance among correlated columns.
- **Permutation importance:** the reduction in R² when one column is shuffled after model selection. Five fixed-seed repetitions use a fixed, channel-stratified subset of at most 4,000 test videos. Allocation is approximately proportional to channel size, with at least one row retained from every test channel; that minimum slightly changes row proportions for small channels. The exact sample video IDs and channel IDs are recorded in `permutation_sample.csv`. The full-test headline metrics still use all 25,170 rows.

Sampling controls the cost of repeatedly predicting 54 shuffled columns with many trees. Its sampled baseline and repeat standard deviations are reported; the standard deviation describes shuffle variability, not sampling uncertainty or a confidence interval. Small or negative values can arise from noise. A permutation drop can exceed the original model R² if shuffling makes the resulting R² negative; permutation effects are not an additive decomposition of explained variance. Correlated predictors can substitute for one another, so an individually weak permutation score need not mean a feature group is useless. Shuffling can also create unrealistic combinations, particularly for channel statistics or one-hot columns. The test-based explanation is descriptive and must not be used for further tuning on those channels.

Plots show the top 15 features with readable labels. The group table summarizes publishing time, video characteristics, title characteristics, category/topics and channel statistics. Summed individual permutation effects are descriptive and are not joint group permutation effects. Feature reliance is predictive association, not causal influence; changing a title or publication time does not guarantee the corresponding outcome change.

## Overfitting analysis and diagnostics

The saved analysis compares final-fit training metrics, grouped cross-validation metrics and held-out test metrics. Separate complexity experiments vary tree count, depth, leaf size, feature subsampling, bootstrap/sample fraction and channel weighting while holding other settings fixed around the selected configuration. For a practical common reference, these experiments use **32 trees and three grouped folds with one repeat**, except the explicit 192-tree count variant. This sensitivity protocol differs from the final repeated five-fold selection; its scores should be compared within the sensitivity table. These experiments use training-channel CV only; test scores are not used to choose complexity. They diagnose sensitivity around the chosen configuration rather than exhaustively identifying interactions.

The number of videos in a leaf is not a guarantee of channel diversity: a single channel has at most 250 rows, but a larger leaf can still be dominated by correlated channels. Optional equal-channel weights address sample imbalance, not the underlying temporal limitations. Ordinary row-level out-of-bag scoring would allow other videos from the same channel in a tree's fitting sample; it cannot replace held-out-channel validation and is not the selection criterion.

For each target/feature pair, diagnostics include predicted versus actual values, residuals versus predictions, an error-distribution view, and train/CV/test comparison. A persistent train-CV gap indicates reliance on patterns that fail on unseen channels; CV-test differences also reflect finite and heterogeneous channel samples. No tree-disagreement interval is presented as a calibrated predictive confidence interval.

### Observed feature reliance

The fixed 4,000-row interpretation sample represents all 144 test channels. Its leading permutation effects are:

| Target | Features | Leading features (sampled test R² drop) |
|---|---|---|
| `engagement_rate` | all | politics topic 0.1130; channel subscribers 0.0734; video age 0.0648 |
| `engagement_rate` | video only | video age 0.2146; politics topic 0.1404; society topic 0.0498 |
| `log_views` | all | channel average views 0.7227; subscribers 0.0521; duration 0.0241 |
| `log_views` | video only | duration 0.0355; action/adventure topic 0.0239; title length 0.0200 |
| `rel_log_views` | all | video age 0.0280; duration 0.0099; channel video count 0.0023 |
| `rel_log_views` | video only | video age 0.0250; duration 0.0087; description length 0.0016 |

For engagement with all features, native impurity assigns 52.1% of its normalized mass to channel statistics, while the sum of individual permutation effects is larger for category/topics (0.1871) than for channel statistics (0.1214). These methods answer different questions; the discrepancy is consistent with correlated predictors and split-selection bias. For `log_views` with all features, channel statistics account for 93.1% of impurity importance, led by average channel views (66.5%). Its permutation drop of 0.7227 can exceed the original R² because the shuffled predictor produces negative R². Such effects are not additive shares of explained variance.

Video characteristics and category/topics supply most of the observed video-only reliance. Title characteristics have a clearer role for video-only `log_views` (descriptive permutation sum 0.0468) than for all-feature engagement (0.0001). Publishing hour, weekday and month contribute little under this analysis; for video-only engagement, their summed permutation effects are slightly negative (-0.0024), compatible with noise or harmful reliance. These are associations within the collected data, and the strong age effect inherits the snapshot/publication-frequency limitations.

### Observed overfitting and sensitivity

The largest final train-CV R² gap is for all-feature engagement: **0.442897 - 0.283788 = 0.159109**. The corresponding test score, 0.274443, is close to the grouped CV score, so the forest still fits the seen channels substantially better while delivering a real held-out improvement. Video-only engagement has a smaller train-CV gap (0.088417); its test score exceeds CV by 0.034090, showing that channel partitions differ in difficulty. For all-feature `log_views`, train/CV/test are 0.652820/0.594725/0.597773. Relative-view training scores remain small too; weak test performance cannot be explained solely by extreme training memorization.

The training-only three-fold sensitivity experiments expose the tradeoff. For video-only engagement, shrinking the leaf fraction from 0.01 to 0.001 raises mean fold training R² from 0.3504 to 0.4301 while reducing pooled validation R² from 0.2034 to 0.1898. With all-feature engagement, the smaller leaf raises training from 0.4798 to 0.5559 for only a small validation change (0.2567 to 0.2603). Using every feature per split reduces engagement validation to 0.2186 (all) and 0.1560 (video only), relative to 0.2567 and 0.2034 with 50% feature subsampling. Increasing the leaf fraction to 0.06 sharply lowers both training and validation scores, indicating underfitting.

More trees are not uniformly better: in the three-fold sensitivity run, 32 to 192 trees improves all-feature engagement validation from 0.2567 to 0.2704, while video-only relative views changes from 0.023706 to 0.023468. Removing bootstrap sampling often increases training fit more than validation. Some alternatives slightly improve these separate three-fold scores, but they do not trigger reselection after seeing test results; the official models retain the original repeated five-fold selection. The 62-row table is a local sensitivity analysis, with interactions and finite-channel variability left unresolved. Numeric CSV files and the generated report provide the evidence for the presentation.

## Saved files and cache

| File | Content |
|---|---|
| `models/random_forest.joblib` | Six fitted forests, ordered features, selected parameters, dataset hash, version/library metadata, metrics, training means, channel presets, importances and tuning/analysis tables |
| `reports/results.csv` | Six official `random_forest` rows; other model rows are retained |
| `reports/random_forest/tuning_grid.csv` | All screened, refined and tree-count candidates, grouped CV/fold metrics, per-stage ranks and final-selection flags |
| `reports/random_forest/feature_importance.csv` | Impurity/permutation importance and permutation repeat variability for each feature/configuration |
| `reports/random_forest/feature_groups.csv` | Descriptive importance summaries by feature group |
| `reports/random_forest/permutation_sample.csv` | Exact fixed evaluation subset (video IDs and channel IDs) used for permutation analysis |
| `reports/random_forest/overfitting_analysis.csv` | Complexity settings and train versus grouped-validation metrics |
| `reports/random_forest/comparison.csv` | Shared metrics for mean baseline, Ridge, tuned tree and forest |
| `reports/random_forest/summary.json`, `report.md` | Machine-readable experiment metadata and human-readable observed findings |
| `reports/random_forest/importance_*.png` | Six feature importance figures |
| `reports/random_forest/overfitting_*.png` | Six complexity and generalization figures |
| `reports/random_forest/diagnostics_*.png` | Six held-out prediction/error diagnostic figures |
| `reports/random_forest/comparison_*.png` | Three comparisons with the existing models |

A normal `train` reuses a compatible saved bundle when the portable dataset fingerprint, model/protocol version and required library metadata match. If an existing artifact cannot be loaded, ordinary `train` refuses an automatic refit: migrate an older MD5-only bundle, or review a genuine incompatibility before intentionally using `--force`. `--force` intentionally repeats the experiment. Unreadable or incompatible artifacts produce a helpful message and can be rebuilt; `report` and the app do not train. Only load trusted local joblib files. Model binaries can be much larger than a single tree: inspect the resulting size before Git staging. An artifact over GitHub's standard 100 MB file limit must remain local; retain code, metadata and reports for reproducibility rather than adding LFS or external storage without agreement.

### Portable dataset compatibility and serialized-model version

Random Forest compatibility uses `data_fingerprint`, an explicit object with `algorithm: sha256-lf-v1` and a SHA-256 `hexdigest`. The digest is computed from the existing CSV bytes after replacing CRLF byte pairs with LF in memory; the dataset file is never rewritten. This makes a Linux/Git LF checkout and a Windows CRLF checkout equivalent. No other canonicalization is applied: standalone CR, whitespace, UTF-8/BOM bytes, row order and the presence of a final newline remain significant. A real data edit is rejected rather than silently accepted.

For the shared dataset, the fingerprint is **`35301799516cd98d82070d0d441185e94b209d8776d17fa0da0cffe30473fd3b`**. The original repository's LF bytes have MD5 `8aebd141b0f6289610086ce3a1c3a094`, while the Windows CRLF bytes have MD5 `1f00e550811683366f547ccc12136101`. Those byte hashes differ despite equivalent data. The saved `data_md5` remains the historical training-byte hash for provenance only; it is no longer the compatibility criterion. The fingerprint algorithm has its own version tag, so the unchanged model-training version and tuning protocol do not invalidate the six fitted forests.

An older MD5-only bundle can be upgraded explicitly with `python src/models/random_forest.py migrate`. The migration first verifies the legacy checksum against the current dataset's exact byte hash or its strict LF/CRLF variants, then adds the portable fingerprint and atomically rewrites the local bundle. It preserves the six estimators, predictions, parameters, metrics and training timestamp. Only Random Forest metadata in `summary.json` and `report.md` is refreshed; the shared results CSV, analytical CSVs/plots, other models and datasets are untouched. Existing metadata reports are validated before replacing the bundle. A failed validation leaves the artifact unchanged; repeating migration can repair metadata reports while leaving an already-compatible bundle untouched. Ordinary loading remains read-only and never treats a mismatched fingerprint as permission to migrate.

The distributed artifact requires **scikit-learn 1.9.1** to load. `sklearn_version` is stored in the bundle and the loader enforces an exact match; an incompatible version is rejected with a useful message. If a separate environment needs that dependency, install it there with the following command (not required in the already configured project environment):

```powershell
& .\.venv\Scripts\python.exe -m pip install 'scikit-learn==1.9.1'
```

`--smoke` is a distinct preliminary experiment using a smaller deterministic whole-channel training subset and reduced search settings. It writes **only** `models/random_forest_smoke.joblib` and `reports/random_forest_smoke/`, never replaces the official bundle or shared results, and must not be quoted as the final comparable study. Smoke artifacts and temporary atomic-save files are excluded by `.gitignore`. To inspect it explicitly, run `report --smoke`.

## Commands and Streamlit

From the repository root in Windows PowerShell, using the existing virtual environment:

```powershell
# Upgrade an older MD5-only artifact without retraining (idempotent):
& .\.venv\Scripts\python.exe src/models/random_forest.py migrate

& .\.venv\Scripts\python.exe src/models/random_forest.py train --jobs 2
& .\.venv\Scripts\python.exe src/models/random_forest.py train --force --jobs 2
& .\.venv\Scripts\python.exe src/models/random_forest.py report
& .\.venv\Scripts\python.exe src/models/random_forest.py app
& .\.venv\Scripts\python.exe -m streamlit run src/models/random_forest.py

# Preliminary verification, isolated from official artifacts/results
& .\.venv\Scripts\python.exe src/models/random_forest.py train --smoke --jobs 2
& .\.venv\Scripts\python.exe src/models/random_forest.py report --smoke

# Focused automated checks
& .\.venv\Scripts\python.exe -m unittest discover -s tests -v
& .\.venv\Scripts\python.exe -W error -m py_compile src/models/random_forest.py tests/test_random_forest.py
Get-Item .\models\random_forest.joblib | Select-Object Name,Length
```

The app loads the saved official models and shares the existing models' hypothetical-video input conventions. The sidebar selects the target and feature set. Five tabs provide:

1. **Predict a video:** title, duration, publication hour/weekday/month, age, category/topics, tags, description, captions and channel metadata; predicted units, training reference and held-out typical error. Errors are empirical MAE summaries, not guaranteed bounds.
2. **Model results:** R²/MAE/RMSE, comparisons with the other models, selected hyperparameters and performance plots.
3. **Feature importance:** native and permutation tables/figures, with limitations.
4. **Overfitting and analysis:** training/CV/test behavior, complexity experiments and diagnostics.
5. **About:** ensemble theory, split design, dataset and prediction limits.

The interface reuses `build_feature_row` and the stored feature order. It never trains, and it explains forest-level behavior rather than displaying one decision path as an explanation for the whole ensemble.

## Reproducibility, validation and limitations

Seed **42** controls channel sampling, shuffled grouped folds, forests and permutations; repeats use deterministic seed offsets. The portable dataset fingerprint, historical training-byte MD5, training timestamp, library versions, protocol, selected parameters, feature order and sample metadata accompany the model. Different dependency versions, hardware or parallel floating-point reductions can produce very small numerical differences; use the recorded environment for close reproduction. The shared dataset is read without modification, no API key is requested, and no collection/preprocessing command is needed.

The 36 automated tests cover dataset validation, channel separation, feature exclusion/order, grouped cross-validation, pooled metrics, deterministic fitting, manual-input predictions, serialization/cache behavior, results preservation, Streamlit execution and LF/CRLF portability. Run the suite with `python -m unittest discover -s tests -v`; test artifacts are isolated in temporary directories.

Portability tests verify equivalent LF/CRLF fingerprints, rejection of genuine edits, metadata-only migration, preservation of fitted tree state and predictions, failure handling and idempotency. Streamlit checks cover all six models with both line-ending formats. The serialized bundle is approximately 1.70 MiB and requires scikit-learn 1.9.1.

Scientific limits inherited from the shared experiment must be stated in the presentation:

- Channel subscribers, video totals and average views were collected after some videos were published. They are partly future information for historical prediction. `age_days` is also a snapshot horizon, not a property known at initial publication. The app forecasts a snapshot at the entered age rather than proving a pure publication-time forecast.
- Shared preprocessing capped engagement, computed imputation medians, chose topics/categories and filtered low-variation columns using the dataset before its split. Grouped training does not undo this inherited preprocessing leakage; the dataset is preserved for team comparability, and the present study is not a fully prospective pipeline.
- `rel_log_views` depends on a channel median computed using its collected video outcomes. Its evaluation is a retrospective relative-performance task; the reference median would require historical information in a deployment scenario.
- Popular-chart channel selection, visible likes, a minimum 1,000 views, English filtering and at most 250 newest eligible videos per channel constrain generalization. Results should not be extrapolated to very small creators, other languages, Shorts or all YouTube videos.
- Snapshot engagement is capped and imperfect; hidden comments, creator language labels and UTC publication times add measurement limitations. Targets and predictor reliance describe association, not causation.
- Repeated grouped CV measures generalization across sampled channels, not across future time periods. The fixed test partition is one finite sample; small differences between models do not by themselves establish a significant improvement.
- The limited search can miss better configurations, and screened rankings on fewer channels may differ from full-training rankings despite comparable fractional regularization. More trees reduce Monte Carlo variability, but cannot create predictive information absent from the metadata. Low relative-view R² is scientifically meaningful.



Official methodological references: [RandomForestRegressor](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html), [GroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html), and [permutation importance](https://scikit-learn.org/stable/modules/permutation_importance.html).
