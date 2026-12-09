"""Linear models (OLS, Ridge, Lasso): the baseline for predicting YouTube video performance.

Everything for this model lives in this one file.

  python src/models/linear_regression.py train            fit, test on unseen channels, save everything
  python src/models/linear_regression.py train --force    retrain even if a saved model already exists
  python src/models/linear_regression.py report           print the saved results (no training)
  python src/models/linear_regression.py app              open the interface in the browser
  (the interface can also be started with:  streamlit run src/models/linear_regression.py)

What "train" does
  data         data/processed/dataset_model.csv. Fit on split == "train", test on split == "test".
               The split is by CHANNEL, so the test channels were never seen during training.
  targets      engagement_rate (primary), log_views and rel_log_views (secondary)
  features     "all" and "video_only" (the second one drops every channel_* feature)
  models       mean baseline, OLS, Ridge, Lasso. The Ridge / Lasso penalty is chosen with
               GroupKFold(5) over channels, using the training rows only.
  linear-only  publish hour / weekday / month are cyclical (23:00 is next to 00:00), so here they
               enter as sin/cos pairs. The shared dataset file is not changed for this.
  saves        models/linear_regression.joblib       every fitted model (the interface loads it)
               reports/results.csv                   one row per model / target / feature set
               reports/linear_regression/            coefficients.csv + diagnostic plots

A saved model is reused automatically while dataset_model.csv is unchanged, so nothing is
retrained or re-tested by accident.

reports/results.csv is shared by all models: this script only replaces its own rows
(mean_baseline, linear_regression, ridge, lasso). Columns: model, target, feature_set, n_train,
n_test, n_features, mae, rmse, r2, alpha, cv_rmse, nonzero, trained_at. All scores are on the
held-out test channels.
"""
import argparse
import hashlib
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import Lasso, LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

VERSION = 1  # bump when the training logic changes, so old saved models are retrained
TARGETS = ["engagement_rate", "log_views", "rel_log_views"]
PRIMARY = "engagement_rate"
ID_COLS = ["video_id", "channel_id", "split", "split_random"]
MODELS = ["linear_regression", "ridge", "lasso"]
FEATURE_SETS = {"all": "All features", "video_only": "Video-only (no channel features)"}
CYCLES = {"publish_hour": (24, 0), "publish_weekday": (7, 0), "publish_month": (12, 1)}  # (period, first value)
CHANNEL_FEATURES = ["log_channel_subscribers", "log_channel_video_count", "log_channel_avg_views",
                    "channel_shorts_share"]
RIDGE_ALPHAS = np.logspace(-2, 5, 15)
LASSO_ALPHA_FACTORS = np.logspace(-4, 0, 13)  # multiplied by the std of the target (Lasso alpha scales with y)

TARGET_LABELS = {
    "engagement_rate": "Engagement rate [primary]",
    "log_views": "log(1 + views) [secondary]",
    "rel_log_views": "Views vs. channel median [secondary]",
}
TARGET_HELP = {
    "engagement_rate": "(likes + comments) / views",
    "log_views": "Natural log of 1 + views. Mostly driven by how big the channel is.",
    "rel_log_views": "log(1 + views) minus the channel's median: is this video better or worse than the channel's usual?",
}
MODEL_LABELS = {"linear_regression": "Linear regression (OLS)", "ridge": "Ridge", "lasso": "Lasso"}
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]


# ---------------------------------------------------------------------------------------------
# paths and small helpers
# ---------------------------------------------------------------------------------------------
class Paths:
    def __init__(self, root):
        self.root = Path(root)
        self.data = self.root / "data" / "processed" / "dataset_model.csv"
        self.bundle = self.root / "models" / "linear_regression.joblib"
        self.results = self.root / "reports" / "results.csv"
        self.out = self.root / "reports" / "linear_regression"


def default_root():
    env = os.environ.get("DM_ROOT")
    return Path(env) if env else Path(__file__).resolve().parents[2]


def feature_columns(df):
    return [c for c in df.columns if c not in ID_COLS + TARGETS]


def select_features(cols, fset):
    return list(cols) if fset == "all" else [c for c in cols if "channel" not in c]


def add_cyclical(X):
    """Replace hour / weekday / month by sin and cos, because a straight line cannot wrap around."""
    X = X.copy()
    for col, (period, first) in CYCLES.items():
        if col in X.columns:
            angle = 2 * np.pi * (X[col].astype(float) - first) / period
            X[col + "_sin"] = np.sin(angle)
            X[col + "_cos"] = np.cos(angle)
            X = X.drop(columns=col)
    return X


def file_md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scores(y, pred):
    return {"mae": float(mean_absolute_error(y, pred)),
            "rmse": float(np.sqrt(mean_squared_error(y, pred))),
            "r2": float(r2_score(y, pred))}


def make_pipeline(estimator):
    return Pipeline([("scaler", StandardScaler()), ("model", estimator)])


def tuned(estimator, alphas, X, y, groups):
    """Pick the penalty with GroupKFold over channels (no channel is in two folds at once)."""
    search = GridSearchCV(make_pipeline(estimator), {"model__alpha": list(alphas)},
                          cv=GroupKFold(n_splits=5), scoring="neg_root_mean_squared_error", n_jobs=-1)
    search.fit(X, y, groups=groups)
    return search.best_estimator_, float(search.best_params_["model__alpha"]), float(-search.best_score_)


def coef_table(model_name, pipe, cols, target, fset):
    est = pipe.named_steps["model"]
    names = ["intercept"] + list(cols)
    values = np.concatenate([[float(est.intercept_)], np.ravel(est.coef_)])
    return pd.DataFrame({"model": model_name, "target": target, "feature_set": fset,
                         "feature": names, "coef_std": values})


def ols_inference(Z, y, cols, groups):
    """OLS with standard errors clustered by channel (rows of one channel are not independent)."""
    import statsmodels.api as sm
    codes = pd.factorize(groups)[0]
    fit = sm.OLS(y, sm.add_constant(Z, has_constant="add")).fit(cov_type="cluster", cov_kwds={"groups": codes})
    ci = np.asarray(fit.conf_int())
    return pd.DataFrame({"feature": ["intercept"] + list(cols), "coef_std": np.asarray(fit.params),
                         "se_cluster": np.asarray(fit.bse), "p_value": np.asarray(fit.pvalues),
                         "ci_low": ci[:, 0], "ci_high": ci[:, 1]})


# ---------------------------------------------------------------------------------------------
# plots
# ---------------------------------------------------------------------------------------------
def plot_diagnostics(path, y, pred, title):
    import matplotlib.pyplot as plt
    from scipy import stats

    resid = y - pred
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.3))
    lo, hi = float(min(y.min(), pred.min())), float(max(y.max(), pred.max()))
    ax[0].hexbin(pred, y, gridsize=45, mincnt=1, bins="log", cmap="viridis")
    ax[0].plot([lo, hi], [lo, hi], color="red", lw=1)
    ax[0].set(xlabel="predicted", ylabel="actual", title="Predicted vs. actual (red = perfect)")
    ax[1].hexbin(pred, resid, gridsize=45, mincnt=1, bins="log", cmap="viridis")
    ax[1].axhline(0, color="red", lw=1)
    ax[1].set(xlabel="predicted", ylabel="residual", title="Residuals vs. predicted")
    stats.probplot(resid, dist="norm", plot=ax[2])
    ax[2].set_title("Residual QQ-plot (straight line = normal)")
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def coefficient_figure(coefs, title, top=15):
    import matplotlib.pyplot as plt

    c = coefs[coefs["feature"] != "intercept"].copy()
    c = c.reindex(c["coef_std"].abs().sort_values(ascending=False).index).head(top).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5.2))
    ax.barh(c["feature"], c["coef_std"], color=np.where(c["coef_std"] >= 0, "#2a9d8f", "#e76f51"))
    ax.axvline(0, color="black", lw=0.8)
    ax.set(xlabel="effect of +1 standard deviation of the feature", title=title)
    fig.tight_layout()
    return fig


def plot_coefficients(path, coefs, title, top=15):
    import matplotlib.pyplot as plt

    fig = coefficient_figure(coefs, title, top)
    fig.savefig(path, dpi=110)
    plt.close(fig)


def r2_figure(res):
    """Grouped bars: R2 of every model, for both feature sets (one target)."""
    import matplotlib.pyplot as plt

    models = ["mean_baseline"] + MODELS
    labels = ["Mean baseline", "OLS", "Ridge", "Lasso"]
    x, width = np.arange(len(models)), 0.38
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for i, fs in enumerate(FEATURE_SETS):
        vals = [float(res[(res["model"] == m) & (res["feature_set"] == fs)]["r2"].iloc[0]) for m in models]
        bars = ax.bar(x + (i - 0.5) * width, vals, width, label=FEATURE_SETS[fs])
        ax.bar_label(bars, fmt="%.3f", fontsize=8, padding=2)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(x, labels)
    ax.set(ylabel="R² on unseen channels")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------------------------
# training
# ---------------------------------------------------------------------------------------------
def load_bundle(paths):
    if not paths.bundle.exists():
        return None
    try:
        return joblib.load(paths.bundle)
    except Exception as exc:  # corrupted / written by an incompatible library version
        print(f"Could not read {paths.bundle} ({exc}); it will be rebuilt.")
        return None


def channel_presets(df):
    cols = [c for c in CHANNEL_FEATURES if c in df.columns]
    if "log_channel_subscribers" not in cols:
        return {}
    ch = df.groupby("channel_id")[cols].first()
    subs = np.expm1(ch["log_channel_subscribers"])
    presets = {}
    for label, q in [("Small channel (10th percentile)", 0.10), ("Typical channel (median)", 0.50),
                     ("Large channel (90th percentile)", 0.90)]:
        row = ch.loc[(subs - subs.quantile(q)).abs().idxmin()]
        presets[label] = {
            "subscribers": int(round(np.expm1(row["log_channel_subscribers"]))),
            "video_count": int(round(np.expm1(row.get("log_channel_video_count", 0.0)))),
            "avg_views": int(round(np.expm1(row.get("log_channel_avg_views", 0.0)))),
            "shorts_share": float(row.get("channel_shorts_share", 0.1)),
        }
    return presets


def update_results_csv(path, rows, model_names):
    new = pd.DataFrame(rows)
    if path.exists():
        old = pd.read_csv(path)
        new = pd.concat([old[~old["model"].isin(model_names)], new], ignore_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    new.to_csv(path, index=False)


def train(paths, force=False):
    if not paths.data.exists():
        sys.exit(f"Missing {paths.data}\nRun first:  python -m data.preprocess")
    md5 = file_md5(paths.data)
    old = load_bundle(paths)
    if old is not None and not force:
        if old.get("version") == VERSION and old.get("data_md5") == md5:
            print("A model trained on this exact dataset is already saved: nothing was retrained or re-tested.")
            print("(use --force to retrain anyway)")
            print_report(old, paths)
            return old
        print("The saved model is outdated (the dataset or this script changed) -> retraining.")

    started = time.time()
    df = pd.read_csv(paths.data)
    feature_cols = feature_columns(df)
    tr, te = df[df["split"] == "train"], df[df["split"] == "test"]
    groups = tr["channel_id"].to_numpy()
    print(f"{len(df)} videos | train {len(tr)} rows / {tr['channel_id'].nunique()} channels | "
          f"test {len(te)} rows / {te['channel_id'].nunique()} unseen channels | {len(feature_cols)} features")
    paths.out.mkdir(parents=True, exist_ok=True)

    models, results, coef_parts, columns, feats_of = {}, [], [], {}, {}
    stamp = datetime.now().isoformat(timespec="seconds")
    for target in TARGETS:
        ytr, yte = tr[target].to_numpy(), te[target].to_numpy()
        for fset in FEATURE_SETS:
            feats = select_features(feature_cols, fset)
            Xtr, Xte = add_cyclical(tr[feats]), add_cyclical(te[feats])
            cols = list(Xtr.columns)
            columns[fset], feats_of[fset] = cols, feats
            base = {"target": target, "feature_set": fset, "n_train": len(Xtr), "n_test": len(Xte),
                    "n_features": len(cols), "trained_at": stamp}

            fitted = {"linear_regression": (make_pipeline(LinearRegression()).fit(Xtr, ytr), {})}
            ridge, alpha, cv = tuned(Ridge(), RIDGE_ALPHAS, Xtr, ytr, groups)
            fitted["ridge"] = (ridge, {"alpha": alpha, "cv_rmse": cv})
            lasso, alpha, cv = tuned(Lasso(max_iter=20000), LASSO_ALPHA_FACTORS * ytr.std(), Xtr, ytr, groups)
            fitted["lasso"] = (lasso, {"alpha": alpha, "cv_rmse": cv})

            baseline = DummyRegressor(strategy="mean").fit(Xtr, ytr)
            results.append({**base, "model": "mean_baseline", **scores(yte, baseline.predict(Xte))})
            line = [f"mean {results[-1]['r2']:.3f}"]
            for name, (pipe, extra) in fitted.items():
                pred = pipe.predict(Xte)
                coefs = coef_table(name, pipe, cols, target, fset)
                nonzero = int((coefs.loc[coefs["feature"] != "intercept", "coef_std"].abs() > 1e-12).sum())
                results.append({**base, "model": name, **scores(yte, pred), **extra, "nonzero": nonzero})
                if name == "linear_regression":
                    inf = ols_inference(pipe.named_steps["scaler"].transform(Xtr), ytr, cols, groups)
                    if not np.allclose(inf["coef_std"].to_numpy(), coefs["coef_std"].to_numpy(), atol=1e-6):
                        print("  warning: statsmodels and sklearn OLS coefficients differ (collinearity?)")
                    coefs = coefs.drop(columns="coef_std").merge(inf, on="feature", how="left")
                coef_parts.append(coefs)
                if name == "ridge":
                    ridge_coefs = coefs
                models[f"{target}|{fset}|{name}"] = pipe
                line.append(f"{name} {results[-1]['r2']:.3f}")

            plot_diagnostics(paths.out / f"diagnostics_{target}_{fset}.png", yte, ridge.predict(Xte),
                             f"Ridge on unseen channels | {target} | {FEATURE_SETS[fset]}")
            plot_coefficients(paths.out / f"coefficients_{target}_{fset}.png", ridge_coefs,
                              f"Ridge coefficients | {target} | {FEATURE_SETS[fset]}")
            print(f"[{target} | {fset}] test R2: " + " | ".join(line))

    coefs_all = pd.concat(coef_parts, ignore_index=True)
    coefs_all.to_csv(paths.out / "coefficients.csv", index=False)
    update_results_csv(paths.results, results, ["mean_baseline"] + MODELS)

    ch_df = df[[c for c in ["channel_id"] + CHANNEL_FEATURES if c in df.columns]]
    bundle = {
        "version": VERSION, "trained_at": stamp, "data_md5": md5,
        "feature_cols": feature_cols, "feats": feats_of, "columns": columns,
        "category_features": [c for c in feature_cols if c.startswith("cat_")],
        "topic_features": [c for c in feature_cols if c.startswith("topic_")],
        "train_means": {t: float(tr[t].mean()) for t in TARGETS},
        "channel_presets": channel_presets(ch_df),
        "models": models, "results": results, "coefs": coefs_all,
    }
    paths.bundle.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, paths.bundle, compress=3)
    print(f"\nDone in {time.time() - started:.0f}s. Saved:\n  {paths.bundle}\n  {paths.results}\n  {paths.out}/")
    print_report(bundle, paths)
    return bundle


def print_report(bundle, paths=None):
    res = pd.DataFrame(bundle["results"])
    order = {m: i for i, m in enumerate(["mean_baseline"] + MODELS)}
    print(f"\nTest scores on unseen channels (trained {bundle['trained_at']}). Higher R2 is better, lower MAE/RMSE.")
    for target in TARGETS:
        sub = res[res["target"] == target].copy()
        sub["_o"] = sub["model"].map(order)
        sub = sub.sort_values(["feature_set", "_o"])
        print(f"\n{target}" + ("  (primary)" if target == PRIMARY else ""))
        cols = [c for c in ["feature_set", "model", "r2", "mae", "rmse", "alpha", "nonzero"] if c in sub.columns]
        print(sub[cols].round(4).to_string(index=False))
    if paths is not None:
        print(f"\nCoefficients: {paths.out / 'coefficients.csv'}\nPlots:        {paths.out}/")


# ---------------------------------------------------------------------------------------------
# interface: turning the form into the same features the model was trained on
# ---------------------------------------------------------------------------------------------
def title_features(title):
    """Title features computed with the same code as preprocess.py (single source of truth)."""
    src = str(Path(__file__).resolve().parents[2])  # repo root, so "data.preprocess" is importable
    if src not in sys.path:
        sys.path.insert(0, src)
    from data.preprocess import add_title_features

    return add_title_features(pd.DataFrame({"title": [title]})).iloc[0].to_dict()


def build_feature_row(feature_cols, v):
    """One-row DataFrame with every dataset_model feature, from the values typed in the form.

    v keys: title, age_days, hour, weekday (0 = Monday), month, duration_sec, tags_count, has_captions,
    description_length, has_link, hashtags_in_description, comments_disabled, subscribers, video_count,
    avg_views, shorts_share, category (suffix of a cat_ column, or "other"), topics (suffixes of topic_ columns).
    """
    row = dict.fromkeys(feature_cols, 0.0)

    def put(name, value):
        if name in row:
            row[name] = float(value)

    for name, value in title_features(v["title"]).items():
        put(name, value)
    put("age_days", v["age_days"])
    put("publish_hour", v["hour"])
    put("publish_weekday", v["weekday"])
    put("publish_month", v["month"])
    put("is_weekend", int(v["weekday"] >= 5))
    put("log_duration", np.log1p(v["duration_sec"]))
    put("tags_count", v["tags_count"])
    put("has_captions", int(v["has_captions"]))
    put("log_description_length", np.log1p(v["description_length"]))
    put("has_link", int(v["has_link"]))
    put("hashtags_in_description", v["hashtags_in_description"])
    put("comments_disabled", int(v["comments_disabled"]))
    put("log_channel_subscribers", np.log1p(v["subscribers"]))
    put("log_channel_video_count", np.log1p(v["video_count"]))
    put("log_channel_avg_views", np.log1p(v["avg_views"]))
    put("channel_shorts_share", v["shorts_share"])
    put("n_topics", len(v["topics"]))
    for topic in v["topics"]:
        put("topic_" + topic, 1)
    put("cat_" + v["category"], 1)
    return pd.DataFrame([row])[list(feature_cols)]


def contributions(pipe, X):
    """How much each feature moves this prediction away from the model's intercept (standardized units)."""
    z = pipe.named_steps["scaler"].transform(X)[0]
    parts = pd.Series(np.ravel(pipe.named_steps["model"].coef_) * z, index=X.columns)
    base = parts.index.to_series().str.replace(r"_(sin|cos)$", "", regex=True)
    return parts.groupby(base.to_numpy()).sum()


def describe_prediction(target, pred, mae, mean):
    if target == "engagement_rate":
        return (f"{max(pred, 0.0) * 100:.2f}%", f"The average training video has {mean * 100:.2f}%.",
                f"Typical error on unseen channels: ±{mae * 100:.2f} percentage points.")
    if target == "log_views":
        return (f"{np.expm1(pred):,.0f} views", f"A typical training video has about {np.expm1(mean):,.0f} views.",
                f"Typical error on unseen channels: a factor of about ×{np.exp(mae):.1f}.")
    return (f"{np.exp(pred):.2f}× the channel's typical video", "1.00× means an average video of that channel.",
            f"Typical error on unseen channels: a factor of about ×{np.exp(mae):.1f}.")


def pretty(suffix):
    return suffix.replace("_", " ").strip().title()


def run_app():
    import matplotlib.pyplot as plt
    import streamlit as st

    st.set_page_config(page_title="YouTube engagement: linear baseline", layout="wide")
    paths = Paths(default_root())
    if not paths.bundle.exists():
        st.error("No trained model found yet. Train it once, then reload this page:")
        st.code("python src/models/linear_regression.py train")
        st.stop()

    @st.cache_resource(show_spinner=False)
    def load(path, stamp):
        return joblib.load(path)

    bundle = load(str(paths.bundle), paths.bundle.stat().st_mtime)
    results = pd.DataFrame(bundle["results"])
    coefs = bundle["coefs"]

    st.title("YouTube engagement: linear regression baseline")
    st.caption(f"Model trained {bundle['trained_at']} · scores are measured on channels the model never saw.")

    with st.sidebar:
        st.header("Model")
        target = st.selectbox("Target", TARGETS, format_func=lambda t: TARGET_LABELS[t])
        st.caption(TARGET_HELP[target])
        fset = st.radio("Features", list(FEATURE_SETS), format_func=lambda k: FEATURE_SETS[k])
        model_name = st.radio("Model", MODELS, index=1, format_func=lambda m: MODEL_LABELS[m])

    pipe = bundle["models"][f"{target}|{fset}|{model_name}"]
    row_score = results[(results["target"] == target) & (results["feature_set"] == fset)
                        & (results["model"] == model_name)].iloc[0]
    tab_pred, tab_res, tab_about = st.tabs(["Predict a video", "Model results", "About"])

    # ------------------------------------------------------------------ predict
    with tab_pred:
        left, right = st.columns([1, 1])
        with left:
            st.subheader("Video")
            title = st.text_input("Title", "I tried the new phone for 30 days")
            c1, c2 = st.columns(2)
            duration_min = c1.number_input("Duration (minutes)", min_value=1.0, max_value=600.0, value=15.0, step=1.0)
            age_days = c2.slider("Days since publication", 30, 1094, 180,
                                 help="The model predicts the value measured this many days after publishing.")
            c1, c2, c3 = st.columns(3)
            weekday = c1.selectbox("Weekday", range(7), index=1, format_func=lambda i: WEEKDAYS[i])
            hour = c2.slider("Hour (UTC)", 0, 23, 15)
            month = c3.selectbox("Month", range(1, 13), index=datetime.now().month - 1,
                                 format_func=lambda i: MONTHS[i - 1])
            cats = [c[4:] for c in bundle["category_features"]] + ["other"]
            category = st.selectbox("Category", cats, index=cats.index("entertainment") if "entertainment" in cats else 0,
                                    format_func=pretty)
            topic_options = [t[6:] for t in bundle["topic_features"]]
            topics = st.multiselect("YouTube topics", topic_options, format_func=pretty,
                                    default=["entertainment"] if "entertainment" in topic_options else [])
            c1, c2, c3 = st.columns(3)
            tags_count = c1.number_input("Number of tags", min_value=0, max_value=100, value=15, step=1)
            description_length = c2.number_input("Description length (chars)", min_value=0, max_value=5000,
                                                 value=1000, step=100)
            hashtags_desc = c3.number_input("Hashtags in description", min_value=0, max_value=100, value=3, step=1)
            c1, c2, c3 = st.columns(3)
            has_link = c1.checkbox("Description has a link", value=True)
            has_captions = c2.checkbox("Has captions", value=False)
            comments_disabled = c3.checkbox("Comments disabled", value=False)

            st.subheader("Channel")
            presets = bundle["channel_presets"]
            choice = st.selectbox("Start from", list(presets) + ["Custom"], index=min(1, len(presets)))
            base = presets.get(choice, {"subscribers": 1_000_000, "video_count": 1000, "avg_views": 500_000,
                                        "shorts_share": 0.1})
            if fset == "video_only":
                st.info("The selected feature set ignores channel information.")
            c1, c2, c3 = st.columns(3)
            subscribers = c1.number_input("Subscribers", min_value=100, max_value=1_000_000_000, step=10_000,
                                          value=int(base["subscribers"]), key=f"subs_{choice}")
            video_count = c2.number_input("Videos on the channel", min_value=1, max_value=1_000_000, step=100,
                                          value=int(base["video_count"]), key=f"vc_{choice}")
            avg_views = c3.number_input("Average views per video", min_value=1, max_value=1_000_000_000, step=10_000,
                                        value=int(base["avg_views"]), key=f"av_{choice}")
            shorts_share = st.slider("Share of Shorts on the channel", 0.0, 0.5, float(min(base["shorts_share"], 0.5)),
                                     key=f"ss_{choice}")

        values = {"title": title, "age_days": age_days, "hour": hour, "weekday": weekday, "month": month,
                  "duration_sec": duration_min * 60, "tags_count": tags_count, "has_captions": has_captions,
                  "description_length": description_length, "has_link": has_link,
                  "hashtags_in_description": hashtags_desc, "comments_disabled": comments_disabled,
                  "subscribers": subscribers, "video_count": video_count, "avg_views": avg_views,
                  "shorts_share": shorts_share, "category": category, "topics": topics}
        feats, cols = bundle["feats"][fset], bundle["columns"][fset]
        X = add_cyclical(build_feature_row(bundle["feature_cols"], values)[feats])[cols]
        pred = float(pipe.predict(X)[0])
        headline, context, error = describe_prediction(target, pred, float(row_score["mae"]),
                                                       bundle["train_means"][target])
        with right:
            st.subheader("Prediction")
            st.metric(MODEL_LABELS[model_name], headline)
            st.write(context)
            st.write(error)
            contrib = contributions(pipe, X)
            contrib = contrib.reindex(contrib.abs().sort_values(ascending=False).index).head(12).iloc[::-1]
            fig, ax = plt.subplots(figsize=(6.5, 4.6))
            ax.barh(contrib.index, contrib.values, color=np.where(contrib.values >= 0, "#2a9d8f", "#e76f51"))
            ax.axvline(0, color="black", lw=0.8)
            ax.set(title="What moves this prediction (vs. the model's average video)",
                   xlabel=f"effect on {target}")
            fig.tight_layout()
            st.pyplot(fig)
            plt.close(fig)
            st.caption("Linear models add up independent effects, so these bars sum to the whole prediction.")

    # ------------------------------------------------------------------ results
    with tab_res:
        st.subheader(f"Scores on unseen channels: {target}")
        sub = results[results["target"] == target].copy()
        fig = r2_figure(sub)
        sub["model"] = sub["model"].map(lambda m: MODEL_LABELS.get(m, "Mean baseline (predict the average)"))
        sub["feature_set"] = sub["feature_set"].map(FEATURE_SETS)
        show = [c for c in ["feature_set", "model", "r2", "mae", "rmse", "alpha", "nonzero"] if c in sub.columns]
        table = sub[show].copy()
        for col in ("alpha", "nonzero"):
            if col in table.columns:
                table[col] = table[col].map(lambda v: "–" if pd.isna(v) else f"{v:g}")
        st.dataframe(table.round(4), hide_index=True, width="stretch")
        st.pyplot(fig)
        plt.close(fig)
        st.caption("R² = share of the variation explained (0 = no better than the average, 1 = perfect). "
                   "MAE = average absolute error, in the units of the target.")

        st.subheader(f"Coefficients: {MODEL_LABELS[model_name]} · {FEATURE_SETS[fset]}")
        cs = coefs[(coefs["target"] == target) & (coefs["feature_set"] == fset) & (coefs["model"] == model_name)]
        fig = coefficient_figure(cs, f"{MODEL_LABELS[model_name]} coefficients")
        st.pyplot(fig)
        plt.close(fig)
        cs = cs[cs["feature"] != "intercept"]
        cs = cs.reindex(cs["coef_std"].abs().sort_values(ascending=False).index).head(15)
        if model_name == "linear_regression":
            st.caption("95% confidence intervals use standard errors clustered by channel.")
            st.dataframe(cs[["feature", "coef_std", "se_cluster", "p_value", "ci_low", "ci_high"]].round(5),
                         hide_index=True, width="stretch")
        st.caption("Coefficients are per +1 standard deviation of each feature, so they are comparable. "
                   "Correlated features (e.g. a category and its topic) share their effect.")
        diag = paths.out / f"diagnostics_{target}_{fset}.png"
        if diag.exists():
            st.subheader("Diagnostics (Ridge)")
            st.image(str(diag))

    # ------------------------------------------------------------------ about
    with tab_about:
        st.markdown(
            """
**What this is.** The simplest model family for our problem: a weighted sum of the features. It is the
baseline every other model has to beat, and it is the easiest one to interpret.

**How it was evaluated.** Videos of 80% of the channels were used to fit the models; the scores are measured on
the other 20% of channels, which the model never saw. Ridge and Lasso penalties were chosen with cross-validation
that also keeps channels apart.

**Limits to keep in mind**
- Channels come from YouTube's "most popular" charts, so they are mostly established channels
  (median ≈ 1M subscribers). Results do not describe small channels.
- Subscribers and average views are measured when the data was collected, not on the day of publication.
- `Days since publication` partly reflects how often a channel posts, so do not over-read its effect.
- Hour is in UTC, not in the audience's time zone.
- A linear model cannot capture interactions or thresholds; that is what the tree-based models are for.
"""
        )


# ---------------------------------------------------------------------------------------------
# entry points
# ---------------------------------------------------------------------------------------------
def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", help="repository root (default: two levels above this file)")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    p_train = sub.add_parser("train", parents=[common], help="fit, test and save the models")
    p_train.add_argument("--force", action="store_true", help="retrain even if a saved model exists")
    sub.add_parser("report", parents=[common], help="print the saved results")
    sub.add_parser("app", parents=[common], help="open the interface in the browser")
    args = ap.parse_args()
    if args.cmd is None:
        ap.print_help()
        return
    root = Path(args.root) if args.root else default_root()
    paths = Paths(root)

    if args.cmd == "train":
        train(paths, force=args.force)
    elif args.cmd == "report":
        bundle = load_bundle(paths)
        if bundle is None:
            sys.exit("No saved model yet. Run:  python src/models/linear_regression.py train")
        print_report(bundle, paths)
    elif args.cmd == "app":
        try:
            import streamlit  # noqa: F401
        except ImportError:
            sys.exit("Streamlit is not installed. Run:  pip install streamlit")
        if not paths.bundle.exists():
            sys.exit("No saved model yet. Run first:  python src/models/linear_regression.py train")
        env = dict(os.environ, DM_ROOT=str(root))
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(Path(__file__).resolve())], env=env)


def _running_in_streamlit():
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx

        try:
            return get_script_run_ctx(suppress_warning=True) is not None
        except TypeError:
            return get_script_run_ctx() is not None
    except Exception:
        return False


if __name__ == "__main__":
    if _running_in_streamlit():
        run_app()
    else:
        main()
