"""Person 4: XGBoost with grouped tuning, saved reports and a Streamlit demo.

Run from the repository root:
    python src/models/gradient_boosting.py train
    python src/models/gradient_boosting.py report
    python src/models/gradient_boosting.py app

Only models/gradient_boosting.joblib and reports/gradient_boosting/ are written.
The existing dataset, models, source files and reports/results.csv are preserved.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone
import time

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
import xgboost
from sklearn.model_selection import GridSearchCV, GroupKFold
from xgboost import XGBRegressor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from linear_regression import (TARGETS, FEATURE_SETS, WEEKDAYS, MONTHS, TARGET_LABELS,
                               build_feature_row, default_root, describe_prediction,
                               scores, select_features, pretty, _running_in_streamlit)
from random_forest import dataset_fingerprint, load_data, markdown_table

MODEL = "gradient_boosting"
VERSION = 1
# Four small, predefined candidates; the test set never influences their selection.
GRID = [dict(n_estimators=[n], max_depth=[d], learning_rate=[lr])
        for n, d, lr in [(100, 2, .05), (200, 2, .1), (100, 4, .1), (200, 4, .05)]]


class Paths:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.data = self.root / "data/processed/dataset_model.csv"
        self.bundle = self.root / "models/gradient_boosting.joblib"
        self.out = self.root / "reports/gradient_boosting"


def load_bundle(paths):
    bundle = joblib.load(paths.bundle)
    if bundle.get("version") != VERSION or bundle.get("data_fingerprint") != dataset_fingerprint(paths.data):
        raise ValueError("The saved XGBoost bundle does not match this code/dataset. Review before using train --force.")
    return bundle


def train(paths, force=False, jobs=2):
    if paths.bundle.exists() and not force:
        bundle = load_bundle(paths)
        print("Saved XGBoost models already exist: no models were retrained.")
        print_report(bundle)
        return bundle
    if jobs < 1:
        raise ValueError("--jobs must be positive.")
    start = time.monotonic()
    df, features = load_data(paths)
    tr, te = df[df.split == "train"], df[df.split == "test"]
    groups = tr.channel_id.to_numpy()
    folds = list(GroupKFold(n_splits=5, shuffle=True, random_state=42).split(tr, groups=groups))
    paths.out.mkdir(parents=True, exist_ok=True)
    models, results, searches, importances, parameters = {}, [], [], [], {}
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    feats = {fs: select_features(features, fs) for fs in FEATURE_SETS}
    for target in TARGETS:
        for fs, cols in feats.items():
            print(f"[{target} | {fs}] tuning 4 candidates x 5 grouped folds", flush=True)
            estimator = XGBRegressor(objective="reg:squarederror", tree_method="hist",
                                     device="cpu", min_child_weight=200, reg_lambda=10,
                                     subsample=.8, colsample_bytree=.8, random_state=42,
                                     n_jobs=jobs, importance_type="gain")
            search = GridSearchCV(estimator, GRID, cv=folds, n_jobs=1, error_score="raise",
                                  scoring={"rmse": "neg_root_mean_squared_error", "r2": "r2"},
                                  refit="rmse")
            search.fit(tr[cols], tr[target])
            model = search.best_estimator_
            key = f"{target}|{fs}|{MODEL}"
            models[key] = model
            parameters[f"{target}|{fs}"] = search.best_params_
            prediction = model.predict(te[cols])
            row = dict(model=MODEL, target=target, feature_set=fs,
                       n_train=len(tr), n_test=len(te), n_features=len(cols), trained_at=stamp,
                       **scores(te[target], prediction),
                       train_r2=scores(tr[target], model.predict(tr[cols]))["r2"],
                       cv_rmse=-float(search.best_score_),
                       cv_r2=float(search.cv_results_["mean_test_r2"][search.best_index_]),
                       **search.best_params_)
            results.append(row)
            table = pd.DataFrame(search.cv_results_)
            keep = ["params", "mean_test_rmse", "std_test_rmse", "mean_test_r2", "rank_test_rmse"]
            searches.append(table[keep].assign(target=target, feature_set=fs))
            imp = pd.DataFrame({"feature": cols, "importance_gain": model.feature_importances_,
                                "target": target, "feature_set": fs})
            importances.append(imp)
            fig, ax = plt.subplots(1, 2, figsize=(13, 5))
            ax[0].hexbin(prediction, te[target], gridsize=40, mincnt=1, bins="log")
            low = min(float(prediction.min()), float(te[target].min()))
            high = max(float(prediction.max()), float(te[target].max()))
            ax[0].plot([low, high], [low, high], "r--")
            ax[0].set(xlabel="Predicted", ylabel="Actual", title=f"Test R2 = {row['r2']:.3f}")
            top = imp.nlargest(12, "importance_gain").iloc[::-1]
            ax[1].barh(top.feature, top.importance_gain, color="#2a9d8f")
            ax[1].set_title("Feature importance (normalized gain)")
            fig.suptitle(f"XGBoost: {target} / {fs}")
            fig.tight_layout()
            fig.savefig(paths.out / f"analysis_{target}_{fs}.png", dpi=110)
            plt.close(fig)
            print(f"  Selected {search.best_params_}; test R2={row['r2']:.4f}", flush=True)
    bundle = dict(version=VERSION, data_fingerprint=dataset_fingerprint(paths.data),
                  trained_at=stamp, feature_cols=features, feats=feats, models=models,
                  results=results, selected_params=parameters,
                  train_means={t: float(tr[t].mean()) for t in TARGETS},
                  versions={"xgboost": xgboost.__version__, "sklearn": sklearn.__version__,
                            "numpy": np.__version__, "pandas": pd.__version__},
                  elapsed_seconds=time.monotonic() - start)
    paths.bundle.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, paths.bundle, compress=3)
    pd.DataFrame(results).to_csv(paths.out / "results.csv", index=False)
    pd.concat(searches, ignore_index=True).to_csv(paths.out / "tuning.csv", index=False)
    pd.concat(importances, ignore_index=True).to_csv(paths.out / "feature_importance.csv", index=False)
    summary = {k: v for k, v in bundle.items() if k != "models"}
    (paths.out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    text = ("# Gradient Boosting (XGBoost)\n\n"
            "Six models: three targets, two feature sets. Same channel train/test split as the team.\n\n"
            "Four predefined candidates, five-fold cross-validation grouped by channel on training data only. "
            "Selection minimizes mean fold RMSE; CV R2 is a mean of fold R2 values. "
            "The selected model is refitted on all training rows, then evaluated on test. "
            "No early stopping or test-based tuning is used.\n\n" +
            markdown_table(pd.DataFrame(results)[["target", "feature_set", "train_r2", "cv_r2", "r2", "mae", "rmse"]]) +
            "\n\nGain importance describes training reliance, not causal effects. "
            "The inherited limitations of the shared dataset apply: snapshot channel statistics, "
            "popular-channel selection, and shared preprocessing. CV scores are used for selection, "
            "not an independent final evaluation. Results are per video.\n")
    (paths.out / "report.md").write_text(text, encoding="utf-8")
    print(f"Completed in {bundle['elapsed_seconds']:.0f}s", flush=True)
    print_report(bundle)
    return bundle


def print_report(bundle):
    columns = ["target", "feature_set", "train_r2", "cv_r2", "r2", "mae", "rmse"]
    print(pd.DataFrame(bundle["results"])[columns].round(6).to_string(index=False))


def run_app():
    import streamlit as st
    st.set_page_config(page_title="YouTube: XGBoost", layout="wide")
    paths = Paths(default_root())
    if not paths.bundle.exists():
        st.error("Run python src/models/gradient_boosting.py train first.")
        st.stop()

    @st.cache_resource
    def cached(root, modified):
        return load_bundle(Paths(root))
    bundle = cached(str(paths.root), paths.bundle.stat().st_mtime_ns)
    results = pd.DataFrame(bundle["results"])
    st.title("YouTube performance: Gradient Boosting (XGBoost)")
    target = st.sidebar.selectbox("Target", TARGETS, format_func=lambda t: TARGET_LABELS[t])
    fs = st.sidebar.radio("Features", list(FEATURE_SETS), format_func=lambda f: FEATURE_SETS[f])
    pred_tab, results_tab = st.tabs(["Predict a video", "Results and importance"])
    with pred_tab:
        left, right = st.columns(2)
        with left:
            title = st.text_input("Title", "I tried the new phone for 30 days")
            duration = st.number_input("Duration (minutes)", min_value=1., max_value=600., value=15.)
            age = st.slider("Days since publication", 30, 1094, 180)
            day = st.selectbox("Weekday", list(range(7)), format_func=lambda i: WEEKDAYS[i])
            hour = st.slider("Hour (UTC)", 0, 23, 15)
            month = st.selectbox("Month", list(range(1, 13)), format_func=lambda i: MONTHS[i-1])
            cats = [c[4:] for c in bundle["feature_cols"] if c.startswith("cat_")] + ["other"]
            category = st.selectbox("Category", cats, format_func=pretty)
            topics = st.multiselect("Topics", [c[6:] for c in bundle["feature_cols"] if c.startswith("topic_")], format_func=pretty)
            tags = st.number_input("Number of tags", min_value=0, max_value=100, value=15)
            desc = st.number_input("Description length", min_value=0, max_value=5000, value=1000)
            hashtags = st.number_input("Hashtags in description", min_value=0, max_value=100, value=3)
            captions = st.checkbox("Has captions")
            link = st.checkbox("Description has a link", value=True)
            disabled = st.checkbox("Comments disabled")
            st.write("Channel")
            subs = st.number_input("Subscribers", min_value=0, value=1000000)
            count = st.number_input("Videos on channel", min_value=1, value=1000)
            avg = st.number_input("Average views per video", min_value=0, value=500000)
            shorts = st.slider("Share of Shorts", 0., .5, .1)
        values = dict(title=title, duration_sec=duration*60, age_days=age, weekday=day,
                      hour=hour, month=month, category=category, topics=topics, tags_count=tags,
                      description_length=desc, hashtags_in_description=hashtags, has_captions=captions,
                      has_link=link, comments_disabled=disabled, subscribers=subs, video_count=count,
                      avg_views=avg, shorts_share=shorts)
        X = build_feature_row(bundle["feature_cols"], values)[bundle["feats"][fs]]
        prediction = float(bundle["models"][f"{target}|{fs}|{MODEL}"].predict(X)[0])
        row = results[(results.target == target) & (results.feature_set == fs)].iloc[0]
        headline, context, error = describe_prediction(target, prediction, row.mae, bundle["train_means"][target])
        with right:
            st.metric("XGBoost", headline)
            st.write(context)
            st.write(error)
            st.caption("MAE is an empirical error summary, not a prediction interval. Inputs follow the team's shared form conventions.")
            st.json(bundle["selected_params"][f"{target}|{fs}"])
    with results_tab:
        st.dataframe(results[["target", "feature_set", "r2", "mae", "rmse", "train_r2", "cv_rmse"]].round(5), hide_index=True)
        image = paths.out / f"analysis_{target}_{fs}.png"
        if image.exists():
            st.image(str(image))
        st.caption("Feature importance describes association. Channel statistics are collection-time snapshots.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["train", "report", "app"])
    parser.add_argument("--root", type=Path, default=default_root())
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    paths = Paths(args.root)
    if args.command == "train":
        train(paths, args.force, args.jobs)
    elif args.command == "report":
        print_report(load_bundle(paths))
    else:
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(Path(__file__).resolve())],
                       env=dict(os.environ, DM_ROOT=str(paths.root)), check=True)


if __name__ == "__main__":
    if _running_in_streamlit():
        run_app()
    else:
        main()
