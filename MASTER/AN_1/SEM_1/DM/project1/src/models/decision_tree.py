"""Decision Tree regression: model 2, the first non-linear model for predicting YouTube video performance.

Everything for this model lives in this one file (feature building for the interface is shared with
linear_regression.py, so both models see exactly the same inputs).

  python src/models/decision_tree.py train            tune, test on unseen channels, save everything
  python src/models/decision_tree.py train --force    retrain even if a saved model already exists
  python src/models/decision_tree.py report           print the saved results (no training)
  python src/models/decision_tree.py app              open the interface in the browser
  (the interface can also be started with:  streamlit run src/models/decision_tree.py)

What "train" does
  data         data/processed/dataset_model.csv. Fit on split == "train", test on split == "test".
               The split is by CHANNEL, so the test channels were never seen during training.
  targets      engagement_rate (primary), log_views and rel_log_views (secondary)
  features     "all" and "video_only" (the second one drops every channel_* feature)
  models       decision_tree_default   sklearn defaults: grown until every leaf is pure (shows overfitting)
               decision_tree           max_depth, min_samples_leaf and channel weighting chosen with
                                       3 x GroupKFold(5) over channels, using the training rows only
               decision_tree_shallow   depth 3, only for reading the rules (a picture fits on a slide)
  tree-only    no scaling and no sin/cos: a split is a threshold, so the raw columns work as they are.
  saves        models/decision_tree.joblib           every fitted model (the interface loads it)
               reports/results.csv                   one row per model / target / feature set
               reports/decision_tree/                tuning table, importances, plots

A saved model is reused automatically while dataset_model.csv is unchanged, so nothing is
retrained or re-tested by accident.

reports/results.csv is shared by all models: this script only replaces its own rows
(decision_tree_default, decision_tree, decision_tree_shallow). The mean baseline rows belong to
linear_regression.py and are left alone. Extra columns: max_depth, min_samples_leaf, channel_weight,
n_leaves, train_r2.
"""
import argparse
import itertools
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
from joblib import Parallel, delayed
from sklearn.inspection import permutation_importance
from sklearn.model_selection import GroupKFold
from sklearn.tree import DecisionTreeRegressor, export_text

sys.path.insert(0, str(Path(__file__).resolve().parent))
from linear_regression import (CHANNEL_FEATURES, FEATURE_SETS, MONTHS, PRIMARY, TARGET_HELP,  # noqa: E402
                               TARGET_LABELS, TARGETS, WEEKDAYS, build_feature_row, channel_presets,
                               default_root, describe_prediction, feature_columns, file_md5, pretty,
                               scores, select_features, update_results_csv)

VERSION = 2  # bump when the training logic changes, so old saved models are retrained
SEED = 42
MODELS = ["decision_tree_default", "decision_tree", "decision_tree_shallow"]
MODEL_LABELS = {"decision_tree_default": "Unpruned tree (sklearn defaults)",
                "decision_tree": "Tuned tree (cross-validated)",
                "decision_tree_shallow": "Shallow tree (depth 3, for reading)"}
# A channel has at most 250 videos, so a leaf of >= 1000 videos always mixes several channels: large leaves stop
# the tree from memorizing single channels (their channel_* columns are identical), which is what kills it on
# unseen channels. "channel_weight" = every channel counts the same in the fit, instead of every video.
GRID = {"max_depth": [3, 4, 5, 6, 7, 8, 10, 14, None],
        "min_samples_leaf": [50, 100, 200, 300, 500, 1000, 1500, 2500, 4000, 6000, 8000],
        "channel_weight": [False, True]}
CV_SPLITS, CV_REPEATS = 5, 3
DEPTH_CURVE = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 25, None]


# ---------------------------------------------------------------------------------------------
# paths and small helpers
# ---------------------------------------------------------------------------------------------
class Paths:
    def __init__(self, root):
        self.root = Path(root)
        self.data = self.root / "data" / "processed" / "dataset_model.csv"
        self.bundle = self.root / "models" / "decision_tree.joblib"
        self.results = self.root / "reports" / "results.csv"
        self.out = self.root / "reports" / "decision_tree"


def channel_weights(groups):
    """1 / (videos of that channel): every channel gets the same total weight in the fit."""
    counts = pd.Series(groups).map(pd.Series(groups).value_counts()).to_numpy()
    return 1.0 / counts


def cv_folds(groups):
    """CV_REPEATS x GroupKFold(CV_SPLITS) with shuffled channels: no channel is in two folds of one repeat."""
    return [list(GroupKFold(n_splits=CV_SPLITS, shuffle=True, random_state=SEED + r).split(groups, groups=groups))
            for r in range(CV_REPEATS)]


def fit_tree(X, y, groups, max_depth, min_samples_leaf, channel_weight):
    tree = DecisionTreeRegressor(max_depth=max_depth, min_samples_leaf=min_samples_leaf, random_state=SEED)
    return tree.fit(X, y, sample_weight=channel_weights(groups) if channel_weight else None)


def cv_score(X, y, groups, folds, params):
    """Out-of-fold R2 / RMSE on held-out channels, pooled over all folds and averaged over the repeats.

    Pooling the out-of-fold predictions is steadier than averaging 5 per-fold scores, because single folds of
    ~115 channels can be very easy or very hard.
    """
    X = X.to_numpy()
    r2, rmse, train_r2 = [], [], []
    for repeat in folds:
        pred = np.empty_like(y)
        for fit_idx, val_idx in repeat:
            t = fit_tree(X[fit_idx], y[fit_idx], groups[fit_idx], **params)
            pred[val_idx] = t.predict(X[val_idx])
            train_r2.append(scores(y[fit_idx], t.predict(X[fit_idx]))["r2"])
        s = scores(y, pred)
        r2.append(s["r2"])
        rmse.append(s["rmse"])
    return {**params, "cv_r2": float(np.mean(r2)), "cv_r2_std": float(np.std(r2)), "cv_rmse": float(np.mean(rmse)),
            "train_r2": float(np.mean(train_r2))}


def tuned(X, y, groups):
    """Grid search over the tree size and channel weighting, scored on held-out channels only."""
    folds = cv_folds(groups)
    grid = [dict(zip(GRID, combo)) for combo in itertools.product(*GRID.values())]
    rows = Parallel(n_jobs=-1)(delayed(cv_score)(X, y, groups, folds, p) for p in grid)
    table = pd.DataFrame(rows).sort_values("cv_r2", ascending=False).reset_index(drop=True)
    table["rank"] = np.arange(1, len(table) + 1)
    best = {k: table.loc[0, k] for k in GRID}
    best["max_depth"] = None if pd.isna(best["max_depth"]) else int(best["max_depth"])
    best["min_samples_leaf"] = int(best["min_samples_leaf"])
    best["channel_weight"] = bool(best["channel_weight"])
    table["max_depth"] = table["max_depth"].astype(object).where(table["max_depth"].notna(), "None")
    return fit_tree(X, y, groups, **best), best, float(table.loc[0, "cv_rmse"]), table


def depth_curve(X, y, groups, Xte, yte, params):
    """Train / cross-validation / test R2 as the tree is allowed to grow deeper (the overfitting picture).

    The leaf size and weighting stay at the tuned values; only max_depth changes. The test column is shown for
    the picture only: the depth was chosen on cross-validation.
    """
    folds = cv_folds(groups)
    grid = [{**params, "max_depth": d} for d in DEPTH_CURVE]
    cv = Parallel(n_jobs=-1)(delayed(cv_score)(X, y, groups, folds, p) for p in grid)
    rows = []
    for p, c in zip(grid, cv):
        t = fit_tree(X, y, groups, **p)
        rows.append({"max_depth": "None" if p["max_depth"] is None else p["max_depth"],
                     "min_samples_leaf": p["min_samples_leaf"], "channel_weight": p["channel_weight"],
                     "train_r2": scores(y, t.predict(X))["r2"], "cv_r2": c["cv_r2"],
                     "test_r2": scores(yte, t.predict(Xte))["r2"], "n_leaves": int(t.get_n_leaves())})
    return pd.DataFrame(rows)


def importance_table(tree, Xte, yte, target, fset):
    """Impurity importance (from training) and permutation importance (drop in test R2 when a column is shuffled)."""
    perm = permutation_importance(tree, Xte, yte, n_repeats=5, random_state=SEED, n_jobs=-1, scoring="r2")
    return pd.DataFrame({"target": target, "feature_set": fset, "feature": Xte.columns,
                         "impurity_importance": tree.feature_importances_,
                         "permutation_importance": perm.importances_mean,
                         "permutation_std": perm.importances_std}
                        ).sort_values("permutation_importance", ascending=False)


def tree_info(tree, Xtr, ytr, channel_weight=False):
    p = tree.get_params()
    return {"max_depth": tree.get_depth() if p["max_depth"] is None else p["max_depth"],
            "min_samples_leaf": p["min_samples_leaf"], "channel_weight": channel_weight,
            "n_leaves": int(tree.get_n_leaves()), "train_r2": scores(ytr, tree.predict(Xtr))["r2"]}


# ---------------------------------------------------------------------------------------------
# plots
# ---------------------------------------------------------------------------------------------
def plot_diagnostics(path, y, pred, title):
    import matplotlib.pyplot as plt

    resid = y - pred
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.3))
    lo, hi = float(min(y.min(), pred.min())), float(max(y.max(), pred.max()))
    ax[0].hexbin(pred, y, gridsize=45, mincnt=1, bins="log", cmap="viridis")
    ax[0].plot([lo, hi], [lo, hi], color="red", lw=1)
    ax[0].set(xlabel="predicted", ylabel="actual", title="Predicted vs. actual (red = perfect)")
    ax[1].hexbin(pred, resid, gridsize=45, mincnt=1, bins="log", cmap="viridis")
    ax[1].axhline(0, color="red", lw=1)
    ax[1].set(xlabel="predicted", ylabel="residual", title="Residuals vs. predicted")
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def depth_figure(curve, title):
    import matplotlib.pyplot as plt

    labels = curve["max_depth"].astype(str)
    x = np.arange(len(curve))
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(x, curve["train_r2"], "o-", label="train (seen channels)", color="#e76f51")
    ax.plot(x, curve["cv_r2"], "o-", label="cross-validation (held-out channels)", color="#2a9d8f")
    ax.plot(x, curve["test_r2"], "s--", label="test (unseen channels)", color="#264653")
    best = int(curve["cv_r2"].idxmax())
    ax.axvline(x[best], color="grey", ls=":", lw=1)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(x, labels)
    ax.set(xlabel="max_depth (None = grow until pure)", ylabel="R²", title=title,
           ylim=(min(-0.1, float(curve[["cv_r2", "test_r2"]].min().min()) - 0.05), 1.02))
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    return fig


def importance_figure(imp, title, top=15):
    import matplotlib.pyplot as plt

    c = imp.sort_values("permutation_importance", ascending=False).head(top).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5.2))
    ax.barh(c["feature"], c["permutation_importance"], xerr=c["permutation_std"], color="#2a9d8f")
    ax.axvline(0, color="black", lw=0.8)
    ax.set(xlabel="drop in test R² when the feature is shuffled", title=title)
    fig.tight_layout()
    return fig


def save(fig, path):
    import matplotlib.pyplot as plt

    fig.savefig(path, dpi=110)
    plt.close(fig)


def plot_tree_picture(path, tree, cols, title):
    import matplotlib.pyplot as plt
    from sklearn.tree import plot_tree

    fig, ax = plt.subplots(figsize=(20, 8))
    plot_tree(tree, feature_names=list(cols), filled=True, rounded=True, impurity=False, precision=3,
              fontsize=9, ax=ax)
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def r2_figure(res):
    """Grouped bars: R2 of every model in reports/results.csv, for both feature sets (one target)."""
    import matplotlib.pyplot as plt

    order = ["mean_baseline", "ridge"] + MODELS
    labels = {"mean_baseline": "Mean", "ridge": "Ridge", "decision_tree_default": "Unpruned tree",
              "decision_tree": "Tuned tree", "decision_tree_shallow": "Depth-3 tree"}
    models = [m for m in order if m in set(res["model"])]
    x, width = np.arange(len(models)), 0.38
    fig, ax = plt.subplots(figsize=(8.5, 3.6))
    for i, fs in enumerate(FEATURE_SETS):
        vals = [float(res[(res["model"] == m) & (res["feature_set"] == fs)]["r2"].iloc[0]) for m in models]
        bars = ax.bar(x + (i - 0.5) * width, vals, width, label=FEATURE_SETS[fs])
        ax.bar_label(bars, fmt="%.3f", fontsize=8, padding=2)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(x, [labels[m] for m in models])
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

    models, results, imp_parts, cv_parts, curve_parts, feats_of, rules = {}, [], [], [], [], {}, {}
    stamp = datetime.now().isoformat(timespec="seconds")
    for target in TARGETS:
        ytr, yte = tr[target].to_numpy(), te[target].to_numpy()
        for fset in FEATURE_SETS:
            feats = select_features(feature_cols, fset)
            Xtr, Xte = tr[feats], te[feats]
            feats_of[fset] = feats
            base = {"target": target, "feature_set": fset, "n_train": len(Xtr), "n_test": len(Xte),
                    "n_features": len(feats), "trained_at": stamp}

            t0 = time.time()
            best, params, cv_rmse, table = tuned(Xtr, ytr, groups)
            cv_parts.append(table.assign(target=target, feature_set=fset))
            fitted = {
                "decision_tree_default": (DecisionTreeRegressor(random_state=SEED).fit(Xtr, ytr), {}),
                "decision_tree": (best, {"cv_rmse": cv_rmse, "cv_r2": float(table.loc[0, "cv_r2"])}),
                "decision_tree_shallow": (fit_tree(Xtr, ytr, groups, 3, 200, False), {}),
            }
            line = []
            for name, (tree, extra) in fitted.items():
                weighted = name == "decision_tree" and params["channel_weight"]
                results.append({**base, "model": name, **scores(yte, tree.predict(Xte)), **extra,
                                **tree_info(tree, Xtr, ytr, weighted)})
                if name != "decision_tree_default":  # ~98,000 leaves each (20 MB): only its scores are kept
                    models[f"{target}|{fset}|{name}"] = tree
                line.append(f"{name} {results[-1]['r2']:.3f}")

            label = f"{target} | {FEATURE_SETS[fset]}"
            imp = importance_table(best, Xte, yte, target, fset)
            imp_parts.append(imp)
            curve = depth_curve(Xtr, ytr, groups, Xte, yte, params)
            curve_parts.append(curve.assign(target=target, feature_set=fset))
            save(depth_figure(curve, f"Tree depth vs. R² | {label}"), paths.out / f"depth_curve_{target}_{fset}.png")
            save(importance_figure(imp, f"Permutation importance (tuned tree) | {label}"),
                 paths.out / f"importance_{target}_{fset}.png")
            plot_diagnostics(paths.out / f"diagnostics_{target}_{fset}.png", yte, best.predict(Xte),
                             f"Tuned tree on unseen channels | {label}")
            shallow = fitted["decision_tree_shallow"][0]
            plot_tree_picture(paths.out / f"tree_depth3_{target}_{fset}.png", shallow, feats,
                              f"Depth-3 tree (each box: split rule, number of videos, average {target}) | {label}")
            rules[f"{target}|{fset}"] = export_text(shallow, feature_names=list(feats), decimals=4)
            print(f"[{target} | {fset}] best {params} | test R2: " + " | ".join(line)
                  + f"  ({time.time() - t0:.0f}s)")

    pd.concat(imp_parts, ignore_index=True).to_csv(paths.out / "feature_importance.csv", index=False)
    pd.concat(cv_parts, ignore_index=True).sort_values(["target", "feature_set", "rank"]).to_csv(
        paths.out / "tuning_grid.csv", index=False)
    curves = pd.concat(curve_parts, ignore_index=True)
    curves.to_csv(paths.out / "depth_curve.csv", index=False)
    with open(paths.out / "rules_depth3.txt", "w", encoding="utf-8") as f:
        for key, text in rules.items():
            f.write(f"=== {key} ===\n{text}\n")
    update_results_csv(paths.results, results, MODELS)

    ch_df = df[[c for c in ["channel_id"] + CHANNEL_FEATURES if c in df.columns]]
    bundle = {
        "version": VERSION, "trained_at": stamp, "data_md5": md5,
        "feature_cols": feature_cols, "feats": feats_of,
        "category_features": [c for c in feature_cols if c.startswith("cat_")],
        "topic_features": [c for c in feature_cols if c.startswith("topic_")],
        "train_means": {t: float(tr[t].mean()) for t in TARGETS},
        "channel_presets": channel_presets(ch_df),
        "models": models, "results": results, "importance": pd.concat(imp_parts, ignore_index=True),
        "depth_curve": curves, "rules": rules,
    }
    paths.bundle.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, paths.bundle, compress=3)
    print(f"\nDone in {time.time() - started:.0f}s. Saved:\n  {paths.bundle}\n  {paths.results}\n  {paths.out}/")
    print_report(bundle, paths)
    return bundle


def print_report(bundle, paths=None):
    res = pd.DataFrame(bundle["results"])
    order = {m: i for i, m in enumerate(MODELS)}
    print(f"\nTest scores on unseen channels (trained {bundle['trained_at']}). Higher R2 is better, lower MAE/RMSE.")
    for target in TARGETS:
        sub = res[res["target"] == target].copy()
        sub["_o"] = sub["model"].map(order)
        sub = sub.sort_values(["feature_set", "_o"])
        print(f"\n{target}" + ("  (primary)" if target == PRIMARY else ""))
        cols = ["feature_set", "model", "r2", "mae", "rmse", "train_r2", "max_depth", "min_samples_leaf",
                "channel_weight", "n_leaves"]
        print(sub[[c for c in cols if c in sub.columns]].round(4).to_string(index=False))
    if paths is not None:
        print(f"\nImportances, tuning grid, depth curves, rules and plots: {paths.out}/")


# ---------------------------------------------------------------------------------------------
# interface
# ---------------------------------------------------------------------------------------------
def decision_path(tree, X):
    """The rules this one video follows from the root to its leaf, in plain words."""
    t = tree.tree_
    node, steps = 0, []
    x = X.iloc[0]
    while t.children_left[node] != -1:
        name, thr = X.columns[t.feature[node]], t.threshold[node]
        go_left = x[name] <= thr
        steps.append({"rule": f"{name} {'≤' if go_left else '>'} {thr:.4g}", "value": float(x[name]),
                      "videos": int(t.n_node_samples[node]), "mean_here": float(t.value[node].ravel()[0])})
        node = t.children_left[node] if go_left else t.children_right[node]
    leaf = {"videos": int(t.n_node_samples[node]), "mean_here": float(t.value[node].ravel()[0])}
    return pd.DataFrame(steps), leaf


FS_RO = {"all": "Toate informațiile", "video_only": "Fără date despre canal"}
TARGET_RO = {"engagement_rate": "Engagement (ținta principală)", "log_views": "Vizualizări",
             "rel_log_views": "Vizualizări față de media canalului"}
TARGET_DESC_RO = {"engagement_rate": "Din cei care se uită, câți dau like sau comentează.",
                  "log_views": "Câte vizualizări are videoclipul.",
                  "rel_log_views": "Videoclipul e mai bun sau mai slab decât media canalului lui?"}
MODEL_RO = {"decision_tree_default": "Arbore nelimitat (doar pentru comparație)",
            "decision_tree": "Arbore reglat (cel din rezultate)",
            "decision_tree_shallow": "Arbore simplu, 3 niveluri (pentru desen)"}
PRESET_RO = {"Small channel (10th percentile)": "Canal mic", "Typical channel (median)": "Canal obișnuit",
             "Large channel (90th percentile)": "Canal mare", "Custom": "Personalizat"}


def describe_ro(target, pred, mae, mean):
    if target == "engagement_rate":
        return (f"{max(pred, 0.0) * 100:.1f}%", f"Un videoclip obișnuit din setul nostru are {mean * 100:.1f}%.",
                f"Greșește în medie cu ±{mae * 100:.1f} puncte procentuale.")
    if target == "log_views":
        return (f"{np.expm1(pred):,.0f} vizualizări", f"Un videoclip obișnuit are cam {np.expm1(mean):,.0f} vizualizări.",
                f"Greșește în medie cu un factor de aproximativ {np.exp(mae):.1f}.")
    return (f"{np.exp(pred):.2f}× media canalului", "1,00× înseamnă un videoclip tipic pentru canalul respectiv.",
            f"Greșește în medie cu un factor de aproximativ {np.exp(mae):.1f}.")


def run_app():
    import matplotlib.pyplot as plt
    import streamlit as st

    st.set_page_config(page_title="YouTube engagement: decision tree", layout="wide")
    paths = Paths(default_root())
    if not paths.bundle.exists():
        st.error("No trained model found yet. Train it once, then reload this page:")
        st.code("python src/models/decision_tree.py train")
        st.stop()

    @st.cache_resource(show_spinner=False)
    def load(path, stamp):
        return joblib.load(path)

    bundle = load(str(paths.bundle), paths.bundle.stat().st_mtime)
    results = pd.DataFrame(bundle["results"])
    all_results = pd.read_csv(paths.results) if paths.results.exists() else results

    st.title("Ce face engagement-ul unui videoclip?")
    st.write("Arborele pune întrebări da/nu despre videoclip și canal, iar la final estimează engagement-ul "
             "din grupul în care ajunge videoclipul.")
    st.caption(f"Model antrenat la {bundle['trained_at']}. Scorurile sunt măsurate pe 144 de canale "
               "pe care modelul nu le-a văzut.")

    with st.sidebar:
        st.header("Setări")
        target = st.selectbox("Ce prezicem", TARGETS, format_func=lambda t: TARGET_RO[t])
        st.caption(TARGET_DESC_RO[target])
        fset = st.radio("Ce informații folosim", list(FS_RO), format_func=lambda k: FS_RO[k])
        model_name = st.radio("Ce arbore", MODELS[1:], format_func=lambda m: MODEL_RO[m])
        st.caption("Arborele nelimitat nu e salvat (ar fi prea mare), dar scorul lui apare în tab-ul Rezultate.")

    tree = bundle["models"][f"{target}|{fset}|{model_name}"]
    row_score = results[(results["target"] == target) & (results["feature_set"] == fset)
                        & (results["model"] == model_name)].iloc[0]
    tab_pred, tab_res, tab_tree, tab_about = st.tabs(["Încearcă un videoclip", "Rezultate", "Arborele", "Despre"])

    # ------------------------------------------------------------------ predict
    with tab_pred:
        left, right = st.columns([1, 1])
        with left:
            st.subheader("1. Descrie videoclipul")
            title = st.text_input("Titlu", "I tried the new phone for 30 days")
            c1, c2 = st.columns(2)
            duration_min = c1.number_input("Durată (minute)", min_value=1.0, max_value=600.0, value=15.0, step=1.0)
            age_days = c2.slider("Vârsta videoclipului (zile)", 30, 1094, 180,
                                 help="The model predicts the value measured this many days after publishing.")
            c1, c2, c3 = st.columns(3)
            weekday = c1.selectbox("Ziua", range(7), index=1, format_func=lambda i: WEEKDAYS[i])
            hour = c2.slider("Ora (UTC)", 0, 23, 15)
            month = c3.selectbox("Luna", range(1, 13), index=datetime.now().month - 1,
                                 format_func=lambda i: MONTHS[i - 1])
            cats = [c[4:] for c in bundle["category_features"]] + ["other"]
            category = st.selectbox("Categorie", cats, index=cats.index("entertainment") if "entertainment" in cats else 0,
                                    format_func=pretty)
            topic_options = [t[6:] for t in bundle["topic_features"]]
            topics = st.multiselect("Subiecte", topic_options, format_func=pretty,
                                    default=["entertainment"] if "entertainment" in topic_options else [])
            c1, c2, c3 = st.columns(3)
            tags_count = c1.number_input("Număr de tag-uri", min_value=0, max_value=100, value=15, step=1)
            description_length = c2.number_input("Lungimea descrierii (caractere)", min_value=0, max_value=5000,
                                                 value=1000, step=100)
            hashtags_desc = c3.number_input("Hashtag-uri în descriere", min_value=0, max_value=100, value=3, step=1)
            c1, c2, c3 = st.columns(3)
            has_link = c1.checkbox("Descrierea are un link", value=True)
            has_captions = c2.checkbox("Are subtitrări", value=False)
            comments_disabled = c3.checkbox("Comentariile sunt închise", value=False)

            st.subheader("2. Descrie canalul")
            presets = bundle["channel_presets"]
            choice = st.selectbox("Pornește de la", list(presets) + ["Custom"], index=min(1, len(presets)), format_func=lambda k: PRESET_RO.get(k, k))
            base = presets.get(choice, {"subscribers": 1_000_000, "video_count": 1000, "avg_views": 500_000,
                                        "shorts_share": 0.1})
            if fset == "video_only":
                st.info("Varianta aleasă ignoră datele despre canal.")
            c1, c2, c3 = st.columns(3)
            subscribers = c1.number_input("Abonați", min_value=100, max_value=1_000_000_000, step=10_000,
                                          value=int(base["subscribers"]), key=f"subs_{choice}")
            video_count = c2.number_input("Câte videoclipuri are canalul", min_value=1, max_value=1_000_000, step=100,
                                          value=int(base["video_count"]), key=f"vc_{choice}")
            avg_views = c3.number_input("Vizualizări medii per videoclip", min_value=1, max_value=1_000_000_000, step=10_000,
                                        value=int(base["avg_views"]), key=f"av_{choice}")
            shorts_share = st.slider("Procent de Shorts din canal", 0.0, 0.5, float(min(base["shorts_share"], 0.5)),
                                     key=f"ss_{choice}")

        values = {"title": title, "age_days": age_days, "hour": hour, "weekday": weekday, "month": month,
                  "duration_sec": duration_min * 60, "tags_count": tags_count, "has_captions": has_captions,
                  "description_length": description_length, "has_link": has_link,
                  "hashtags_in_description": hashtags_desc, "comments_disabled": comments_disabled,
                  "subscribers": subscribers, "video_count": video_count, "avg_views": avg_views,
                  "shorts_share": shorts_share, "category": category, "topics": topics}
        X = build_feature_row(bundle["feature_cols"], values)[bundle["feats"][fset]]
        pred = float(tree.predict(X)[0])
        headline, context, error = describe_ro(target, pred, float(row_score["mae"]),
                                                       bundle["train_means"][target])
        with right:
            st.subheader("Predicție")
            st.metric(MODEL_RO[model_name], headline)
            st.write(context)
            st.write(error)
            steps, leaf = decision_path(tree, X)
            st.subheader("De ce: drumul prin arbore")
            if len(steps) > 25:
                st.caption(f"Arborele e adânc: drumul are {len(steps)} pași, arătăm primii 25.")
            st.dataframe(steps.head(25).round(4), hide_index=True, width="stretch")
            st.caption(f"Videoclipul ajunge într-un grup cu {leaf['videos']} videoclipuri de antrenare; predicția e media lor.")

    # ------------------------------------------------------------------ rezultate
    with tab_res:
        st.subheader(f"Cât de bine prezice modelul: {TARGET_RO[target]}")
        st.write("Toate scorurile sunt pe cele 144 de canale pe care modelul nu le-a văzut niciodată. "
                 "Cu cât scorul e mai mare, cu atât modelul e mai bun.")
        sub = all_results[all_results["target"] == target].copy()
        fig = r2_figure(sub)
        st.pyplot(fig)
        plt.close(fig)
        mine = results[results["target"] == target].copy()
        table = pd.DataFrame({
            "Model": mine["model"].map(MODEL_RO),
            "Informații folosite": mine["feature_set"].map(FS_RO),
            "Scor (%)": (mine["r2"] * 100).round(1),
            "Eroare medie": ((mine["mae"] * 100).round(2) if target == "engagement_rate" else mine["mae"].round(3)),
        })
        st.dataframe(table, hide_index=True, width="stretch")
        st.caption("Scor (%): cât din diferențele dintre videoclipuri explică modelul. "
                   "0% înseamnă că nu e mai bun decât media. Eroarea medie: cu cât greșește modelul, în medie.")

        st.subheader("Ce se întâmplă dacă arborele devine mai mare")
        st.write("Fără limite, arborele învață canalele pe de rost: pe canalele cunoscute scorul crește, "
                 "dar pe canale noi scade după un anumit punct.")
        curve = bundle["depth_curve"]
        curve = curve[(curve["target"] == target) & (curve["feature_set"] == fset)]
        fig = depth_figure(curve.reset_index(drop=True), f"Scor în funcție de numărul de niveluri · {FS_RO[fset]}")
        st.pyplot(fig)
        plt.close(fig)

        st.subheader("Ce informații contează cel mai mult")
        imp = bundle["importance"]
        imp = imp[(imp["target"] == target) & (imp["feature_set"] == fset)]
        fig = importance_figure(imp, "Cât scade scorul când amestecăm o informație")
        st.pyplot(fig)
        plt.close(fig)
        st.caption("Amestecăm la întâmplare valorile unei informații pe canalele de test. "
                   "Dacă scorul scade mult, modelul se bazează pe ea.")
        diag = paths.out / f"diagnostics_{target}_{fset}.png"
        if diag.exists():
            st.subheader("Predicții vs. realitate")
            st.write("Cu cât punctele sunt mai aproape de linia roșie, cu atât predicțiile sunt mai apropiate de realitate.")
            st.image(str(diag))

    # ------------------------------------------------------------------ arborele
    with tab_tree:
        st.subheader("Un arbore simplu, cu 3 niveluri")
        st.write("Îl folosim ca să vedem logica. Fiecare căsuță are o întrebare, numărul de videoclipuri "
                 "care ajung acolo și media engagement-ului lor.")
        pic = paths.out / f"tree_depth3_{target}_{fset}.png"
        if pic.exists():
            st.image(str(pic))
        st.caption("Stânga = da (condiția e adevărată), dreapta = nu. Valoarea din căsuța de jos e media "
                   "engagement-ului videoclipurilor din grupul respectiv.")
        with st.expander("Același arbore, ca text"):
            st.code(bundle["rules"][f"{target}|{fset}"], language="text")

    # ------------------------------------------------------------------ despre
    with tab_about:
        st.subheader("Despre acest model")
        st.markdown("""
**Ce face.** Pune întrebări da/nu despre videoclip și canal, una după alta. Fiecare videoclip ajunge
într-un grup, iar predicția este media engagement-ului din grupul respectiv.

**Cum l-am testat.** Am antrenat pe 575 de canale și am testat pe 144 de canale pe care nu le-a văzut.
Setările (cât de adânc și câte videoclipuri minim per grup) le-am ales doar pe canalele de antrenare,
cu validare repetată de 3 ori. Testul nu a influențat alegerea.

**Limite.** Canalele vin din clasamentele populare, deci nu reprezintă toți creatorii.
Rezultatele arată legături între factori și engagement, nu cauze.
""")

# ---------------------------------------------------------------------------------------------
# entry points
# ---------------------------------------------------------------------------------------------
def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", help="repository root (default: two levels above this file)")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    p_train = sub.add_parser("train", parents=[common], help="tune, test and save the models")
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
            sys.exit("No saved model yet. Run:  python src/models/decision_tree.py train")
        print_report(bundle, paths)
    elif args.cmd == "app":
        try:
            import streamlit  # noqa: F401
        except ImportError:
            sys.exit("Streamlit is not installed. Run:  pip install streamlit")
        if not paths.bundle.exists():
            sys.exit("No saved model yet. Run first:  python src/models/decision_tree.py train")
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
