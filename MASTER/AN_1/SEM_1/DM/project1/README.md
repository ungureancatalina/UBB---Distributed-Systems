# DataMining: Predicting YouTube Video Engagement

A team data mining project (4 people). We apply four methods of increasing difficulty to a dataset we collect ourselves, and compare them.

## 1. Problem

A creator publishing a video does not know in advance how well it will perform. We want to find out whether **a video's performance (engagement) can be predicted from information available at publication time** (hour, weekday, duration, title length, category, number of tags, channel size) and **which of these factors matter most**.

Problem type: **supervised regression**.

## 2. Project Idea

1. Collect a large, recent dataset of YouTube videos through the official API.
2. Build features from information known at publication time.
3. Train 4 models, from simple to complex, on the same data and with the same metrics.
4. Compare the results and interpret which factors influence performance.
5. Answer honestly: *how much of engagement can be predicted, and how much stays unpredictable?*

### Targets (what we predict)
- **Primary:** `engagement_rate = (likes + comments) / views`
- **Secondary:** `log_views = log(1 + views)` (mostly reflects channel size) and `rel_log_views` (`log_views` minus the channel's median `log_views`: "better or worse than usual for this channel")

### Features (model inputs)
54 numeric features known at publication time (plus channel statistics), grouped as:

| Group | Examples |
|---|---|
| Timing (UTC) | `publish_hour`, `publish_weekday`, `publish_month`, `is_weekend` |
| Video | `age_days`, `log_duration`, `tags_count`, `has_captions`, description length / link / hashtags |
| Title | length, word count, has number / question / exclamation / emoji / brackets, uppercase ratio |
| Topic and category | one-hot YouTube category (`cat_*`), Wikipedia topics (`topic_*`), `n_topics` |
| Channel | `log_channel_subscribers`, `log_channel_video_count`, `log_channel_avg_views`, `channel_shorts_share` |

The full list and how each column is built is in [`data/README.md`](data/README.md).

**Avoid data leakage:** `likes`, `comments` and `views` are outcomes, so they are never inputs.

## 3. Data Collection

Source: **YouTube Data API v3** (official, free, default quota 10,000 units/day; `videos.list` costs 1 unit per call, up to 50 videos each). `search.list` is too limited (100 calls/day), so channels are found through the "most popular" charts instead.

Three scripts in `data/` (details, rules and limitations in [`data/README.md`](data/README.md)):

1. `discover_channels.py`: samples the most-popular charts of 14 categories in 8 English-speaking regions, drops channels that mostly post Shorts (we keep channels with at least 1.35x more long-form videos than Shorts), writes `data/channels.csv`.
2. `collect_data.py`: downloads long-form videos 30 days to ~3 years old, at most 250 newest per channel, into `data/raw/videos_raw.csv`. Resumable, so it can be stopped when the daily quota runs out.
3. `preprocess.py`: cleans the data (English, no Shorts, views >= 1000, visible likes) and builds the modeling table.

Result: **141,166 raw videos, 123,510 after cleaning, from 719 channels**, collected with an API key stored in `.env` (never committed).

## 4. Project Steps and Status

1. **Data collection** (section 3): **done**.
2. **Cleaning and preprocessing:** **done** (`data/preprocess.py`, report in `reports/preprocessing_report.txt`).
3. **EDA:** distributions, correlations, plots (e.g. engagement by hour, by category, by duration): todo (`notebooks/`).
4. **Data split:** done, and it is **by channel** (575 train channels / 144 test channels, seed 42; column `split`). Splitting by random video would let a model recognize a channel and inflate the score. On the training set we use 5-fold cross-validation grouped by channel for tuning.
5. **Models (simple to complex):**
   1. Linear Regression / Ridge / Lasso (baseline): **done** ([`src/models/README.md`](src/models/README.md))
   2. Decision Tree: **done** ([`src/models/README.md`](src/models/README.md#model-2-decision-tree))
   3. Random Forest: **done** (six final models, full grouped tuning, reports and automated validation) ([`src/models/README.md`](src/models/README.md#model-3-random-forest))
   4. Gradient Boosting (XGBoost or LightGBM): todo
6. **Shared evaluation:** MAE, RMSE, R² on the test channels, compared against a naive baseline (predicting the mean). Scores go to `reports/results.csv`.
7. **Interpretation:** feature importance, error analysis, what extra complexity actually buys.
8. **Conclusions and presentation.**

## 5. Evaluation and Validity

A model is valid if it works on data it **has not seen**. Therefore:
- The test set is never used for training or tuning.
- All models are compared on the **same split (the `split` column, by channel) and the same metrics**.
- We report the naive baseline too. If a complex model does not clearly beat it, we say so in the conclusions.

## 6. Repository Structure

```
DataMining/
├── README.md                 this file
├── requirements.txt
├── .gitignore
├── .env                      API key, NOT committed to GitHub
├── data/                     everything about building the dataset (see data/README.md)
│   ├── yt_api.py, discover_channels.py, collect_data.py, preprocess.py
│   ├── channels.csv          the 800 collected channels
│   ├── raw/                  raw API output (not committed)
│   └── processed/            dataset.csv, dataset_model.csv (committed, so everyone has the same data)
├── src/
│   └── models/               one file per model (see src/models/README.md)
│       ├── linear_regression.py   model 1: training + saving + web interface, in a single file
│       ├── decision_tree.py       model 2: same structure (tuning, overfitting analysis, tree rules)
│       └── random_forest.py       model 3: grouped tuning, ensemble importance, diagnostics and interface
├── models/                   saved trained models (.joblib)
├── notebooks/                EDA and experiments
├── reports/                  result tables, plots, preprocessing report
└── presentation/             final slides
```

Each folder with non-obvious content has its own README: [`data/README.md`](data/README.md) explains how the dataset was built, [`src/models/README.md`](src/models/README.md) explains the models and their interfaces.

## 7. Running the Project

All commands from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Dataset (already in the repo; only re-run these if you want to rebuild it)
python -m data.discover_channels --target 800   # -> data/channels.csv
python -m data.collect_data                     # -> data/raw/videos_raw.csv (needs .env)
python -m data.preprocess                       # -> data/processed/dataset_model.csv

# Model 1: Linear / Ridge / Lasso baseline
python src/models/linear_regression.py train    # fit + test + save (skipped if already saved)
python src/models/linear_regression.py report   # print the saved scores
python src/models/linear_regression.py app      # web interface

# Model 2: Decision Tree
python src/models/decision_tree.py train        # tune + test + save (~18 min the first time, then skipped)
python src/models/decision_tree.py report       # print the saved scores
python src/models/decision_tree.py app          # web interface (prediction + the path through the tree)

# Model 3: Random Forest (uses the existing dataset; no API requests)
python src/models/random_forest.py train --jobs 2  # full staged grouped search, six models and reports
python src/models/random_forest.py report          # saved results; does not train
python src/models/random_forest.py app             # five-tab Streamlit interface
python src/models/random_forest.py train --smoke --jobs 2  # isolated preliminary check, no shared results
```

**Teammates do not need to collect the data again.** The processed dataset (`data/processed/dataset_model.csv`) is in the
repository: after `git pull`, every model reads that same file. This guarantees that everyone uses the same rows and
the same train/test split. Do not regenerate it unless the team agrees, otherwise results stop being comparable.

`.env` format: `YOUTUBE_API_KEY=your_key_here`

## 8. Results So Far

Test scores on channels the model has never seen (R²: share of variance explained, 0 = same as predicting the mean):

| Model | `engagement_rate` R² | `log_views` R² | `rel_log_views` R² |
|---|---|---|---|
| Mean baseline | 0.000 | -0.012 | 0.000 |
| Linear (Ridge, all features) | **0.232** | **0.557** | 0.006 |
| Linear (Ridge, video-only features) | 0.188 | 0.326 | 0.006 |
| Decision Tree (unpruned, sklearn defaults) | -0.639 | 0.033 | -1.300 |
| Decision Tree (tuned, all features) | 0.206 | **0.576** | 0.010 |
| Decision Tree (tuned, video-only features) | 0.217 | 0.250 | **0.011** |
| Random Forest (all features) | 0.274 | 0.598 | 0.017 |
| Random Forest (video-only features) | 0.267 | 0.284 | 0.015 |
| Gradient Boosting | todo | todo | todo |

Main observations: engagement is partly predictable from metadata (Random Forest test R² 0.274 with all features and 0.267 with video-only features); view counts are mostly explained by channel size; relative-to-channel performance (`rel_log_views`) remains weakly predictable (R² 0.015-0.017). Details in [`src/models/README.md`](src/models/README.md).

Decision Tree: an unpruned tree memorizes the training channels (train R² = 1.0) and is **worse than the mean** on new channels. Tuned with large leaves (so every rule must hold across several channels), it reaches about the same level as Ridge: better on `log_views` (0.576 vs 0.557) and on engagement with video-only features (0.217 vs 0.188, lower MAE than Ridge), slightly worse on engagement with all features (0.206 vs 0.232). So the extra flexibility of one tree buys little: most of the signal is simple, and a single tree is unstable. Random Forest below evaluates whether averaging trees improves this result; Gradient Boosting remains the next team assignment.

Random Forest uses the same 54 raw features (50 without channel statistics), separate models for all six target/feature-set combinations, and repeated validation on held-out training channels. The completed full-data run took about 23.5 minutes with four tree workers and saved six models; after the fingerprint metadata upgrade the bundle is 1.70 MiB. It improves test R² over the tuned Decision Tree in all six combinations and over Ridge in five; for video-only `log_views`, Ridge remains better (0.326 versus forest 0.284). Channel average views dominates absolute-view importance, while video age and politics/category topics lead engagement reliance. Train-CV gaps show remaining channel overfitting, especially with all features; importance is predictive association rather than causal influence. Final scores and explanations are in [`reports/random_forest/report.md`](reports/random_forest/report.md). Preliminary smoke outputs are kept in `reports/random_forest_smoke/` and do not enter the comparison table. See [Model 3](src/models/README.md#model-3-random-forest) for the protocol, reproducibility and scientific limitations.

## 9. Work Split (4 people)

| Person | Responsibilities |
|---|---|
| **Person 1: Data** | Channel list, collection script, running the collection, basic cleaning, documenting the collection methodology |
| **Person 2: EDA and simple models** | EDA, feature engineering, Linear / Ridge Regression (baseline) and Decision Tree |
| **Person 3: Random Forest** | Training and tuning Random Forest, feature importance, overfitting analysis |
| **Person 4: Gradient Boosting and final evaluation** | XGBoost/LightGBM with tuning, `evaluate.py`, final comparison table, conclusions, assembling the presentation |

**Presentation:** everyone presents their own part (data, EDA and simple models, Random Forest, Gradient Boosting and comparison). Person 4 assembles the slides, and everyone rehearses once together.

**Rough weekly plan**
| Week | Activities |
|---|---|
| 1 | API key, channel list, collection script, start collecting; in parallel, the others prepare modeling code on a small sample |
| 2 | Final clean dataset, EDA, baseline, decision tree |
| 3 | Random Forest, Gradient Boosting, tuning |
| 4 | Comparative evaluation, conclusions, slides, rehearsal |

## 10. Git Workflow

- The `main` branch contains only working code.
- Everyone works on their own branch: `git checkout -b name/feature`.
- Open a Pull Request into `main`; at least one teammate reviews it.
- Run `git pull` before starting work. Do not commit `.env`, large raw data, or temporary files.

## 11. References

- [YouTube Data API v3: quota costs](https://developers.google.com/youtube/v3/determine_quota_cost)
- Moro, S., Rita, P., Vala, B. (2016). *Predicting social media performance metrics and evaluation of the impact on brand building: A data mining approach.* Journal of Business Research (reference paper on predicting post performance).
- scikit-learn documentation: https://scikit-learn.org
