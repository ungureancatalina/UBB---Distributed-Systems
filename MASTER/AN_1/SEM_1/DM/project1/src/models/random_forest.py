"""Random Forest regression (model 3): grouped tuning, six models, reports and Streamlit.

Run from the repository root:
  python src/models/random_forest.py train --jobs 2
  python src/models/random_forest.py train --force
  python src/models/random_forest.py report
  python src/models/random_forest.py app
  python src/models/random_forest.py migrate   upgrade legacy dataset metadata without fitting

The official experiment keeps the existing channel split unchanged. Screening uses
training channels only; finalists use repeated five-fold grouped validation on ALL
training rows. Test predictions are made only after selection. --smoke writes to
separate paths and never changes the shared results or the official artifact.
"""
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.model_selection import GroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
from linear_regression import (CHANNEL_FEATURES, FEATURE_SETS, MONTHS, PRIMARY, TARGET_HELP,
                               TARGET_LABELS, TARGETS, WEEKDAYS, build_feature_row,
                               channel_presets, default_root, describe_prediction,
                               feature_columns, file_md5, pretty, scores, select_features,
                               update_results_csv)

VERSION = 1
SEED = 42
MODEL = "random_forest"
PROTOCOL = "whole-channel-screen12-refine3-5foldx2-trees96-192-v1"
DATA_FINGERPRINT_ALGORITHM = "sha256-lf-v1"
PARAM_NAMES = ["n_estimators", "max_depth", "min_samples_leaf", "min_samples_split",
               "max_features", "max_samples", "bootstrap", "channel_weight"]


class Paths:
    def __init__(self, root, smoke=False):
        self.root = Path(root)
        self.smoke = smoke
        name = "random_forest_smoke" if smoke else MODEL
        self.data = self.root / "data" / "processed" / "dataset_model.csv"
        self.bundle = self.root / "models" / f"{name}.joblib"
        self.results = self.root / "reports" / "results.csv"
        self.out = self.root / "reports" / name


def dataset_fingerprint(path):
    """SHA-256 of CSV bytes with CRLF normalized to LF, without changing the file.

    Binary line iteration keeps CRLF pairs together, including across internal
    read buffers. Every other byte stays significant: bare CR, whitespace, BOM,
    row/column order, values, and the presence of a final newline are preserved.
    The algorithm tag versions this rule independently from the training protocol.
    """
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        for line in source:
            digest.update(line.replace(b"\r\n", b"\n"))
    return {"algorithm": DATA_FINGERPRINT_ALGORITHM, "hexdigest": digest.hexdigest()}


def _legacy_dataset_matches(path, legacy_md5):
    """Accept only the current bytes or their uniform LF/CRLF representations."""
    if file_md5(path) == legacy_md5:
        return True
    lf, crlf = hashlib.md5(), hashlib.md5()
    with open(path, "rb") as source:
        for line in source:
            normalized = line.replace(b"\r\n", b"\n")
            lf.update(normalized)
            crlf.update(normalized.replace(b"\n", b"\r\n"))
    return legacy_md5 in {lf.hexdigest(), crlf.hexdigest()}


def load_data(paths):
    """Validate the shared table without changing it or manufacturing a new split."""
    if not paths.data.exists():
        raise ValueError(f"Missing {paths.data}. Restore the team's processed dataset; do not recollect it.")
    df = pd.read_csv(paths.data)
    required = {"video_id", "channel_id", "split", "split_random", *TARGETS}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {sorted(missing)}")
    if df[list(required)].isna().any().any() or df["video_id"].duplicated().any():
        raise ValueError("Dataset contains missing identifiers/targets or duplicate video IDs.")
    if set(df["split"].unique()) != {"train", "test"}:
        raise ValueError("split must contain exactly train and test.")
    tr, te = df[df["split"] == "train"], df[df["split"] == "test"]
    if set(tr["channel_id"]) & set(te["channel_id"]):
        raise ValueError("Channel overlap between training and test partitions.")
    if tr["channel_id"].nunique() < 5:
        raise ValueError("At least five training channels are required for grouped validation.")
    cols = feature_columns(df)
    outcomes = {"likes", "comments", "views", "like_count", "comment_count", "view_count"}
    if outcomes & set(cols):
        raise ValueError("Raw outcomes must never be predictors.")
    if not cols or not all(pd.api.types.is_numeric_dtype(df[c]) for c in cols + TARGETS):
        raise ValueError("Features and targets must be numeric.")
    if not np.isfinite(df[cols + TARGETS].to_numpy(dtype=float)).all():
        raise ValueError("Features and targets must be finite (no missing or infinite values).")
    return df, cols


def deterministic_channel_subset(df, max_rows, seed=SEED):
    """Fixed random channel ordering; retain complete channels, never resplit rows."""
    if len(df) <= max_rows:
        return df.copy()
    counts = df.groupby("channel_id", sort=True).size()
    channels = np.random.RandomState(seed).permutation(counts.index.to_numpy())
    chosen, total = [], 0
    for channel in channels:
        count = int(counts[channel])
        if total + count <= max_rows or not chosen:
            chosen.append(channel)
            total += count
    return df[df["channel_id"].isin(chosen)].copy()


def cv_folds(groups, n_splits=5, repeats=2):
    """Repeated channel shuffles, exactly one OOF prediction per row per repeat."""
    return [list(GroupKFold(n_splits=n_splits, shuffle=True, random_state=SEED + r)
                 .split(groups, groups=groups)) for r in range(repeats)]


def channel_weights(groups):
    """Equal total channel mass, normalized to N to preserve sklearn 1.9 bootstrap size.

    In sklearn 1.9 weighted bootstrap draws use these as probabilities: channel
    mass is equal in expectation, not exactly equal in every realized tree. With
    bootstrap disabled, the weights apply directly to fitting squared error.
    """
    counts = pd.Series(groups).map(pd.Series(groups).value_counts()).to_numpy()
    weights = 1.0 / counts
    return weights / weights.mean()


def fit_forest(X, y, groups, params, jobs=1):
    """Only trees run in parallel; candidates, folds and permutations are sequential."""
    settings = dict(params)
    weighted = settings.pop("channel_weight", False)
    model = RandomForestRegressor(**settings, random_state=SEED, n_jobs=jobs)
    return model.fit(X, y, sample_weight=channel_weights(groups) if weighted else None)


def cv_score(X, y, groups, folds, params, jobs=1):
    """Pool OOF predictions, compute row-weighted metrics, then average repeats.

    The SD describes repeat-to-repeat variability, not a confidence interval.
    Per-fold and per-repeat metrics remain in the tuning CSV for auditing.
    """
    X = np.asarray(X, dtype=np.float32)
    y, groups = np.asarray(y, dtype=float), np.asarray(groups)
    repeats, fit_scores, fold_scores = [], [], []
    for repeat in folds:
        pred = np.empty_like(y)
        seen = np.zeros(len(y), dtype=int)
        for fit_idx, val_idx in repeat:
            if set(groups[fit_idx]) & set(groups[val_idx]):
                raise ValueError("A CV fold contains overlapping channels.")
            model = fit_forest(X[fit_idx], y[fit_idx], groups[fit_idx], params, jobs)
            pred[val_idx] = model.predict(X[val_idx])
            seen[val_idx] += 1
            fit_scores.append(scores(y[fit_idx], model.predict(X[fit_idx]))["r2"])
            fold_scores.append(scores(y[val_idx], pred[val_idx])["r2"])
        if not np.all(seen == 1):
            raise ValueError("Each row must have exactly one validation prediction per repeat.")
        repeats.append(scores(y, pred))
    return {**params, **{f"cv_{k}": float(np.mean([s[k] for s in repeats]))
                         for k in ("r2", "mae", "rmse")},
            "cv_r2_std": float(np.std([s["r2"] for s in repeats])),
            "train_r2": float(np.mean(fit_scores)),
            "repeat_r2": json.dumps([s["r2"] for s in repeats]),
            "fold_r2": json.dumps(fold_scores), "cv_splits": len(folds[0]), "cv_repeats": len(folds)}


def candidates(smoke=False):
    """A designed, bounded search, including intentionally flexible and regularized forests.

    Fractional leaf sizes preserve similar regularization when moving from the
    screening subset to full training. This is not an exhaustive factorial grid.
    """
    settings = [
        (None, .001, 2, 1.0, .8, True, False),
        (12, .003, 2, .7, .7, True, False),
        (8, .005, .02, 1.0, .7, True, True),
        (6, .01, .04, .7, .7, True, True),
        (5, .02, .04, 1.0, .8, True, False),
        (4, .03, .06, .7, .6, True, True),
        (8, .01, .02, .5, .5, True, False),
        (6, .005, .02, 1.0, None, False, True),
        (4, .06, .12, 1.0, .8, True, False),
        (10, .003, .01, "sqrt", .7, True, True),
        (6, .02, .04, .5, None, False, False),
        (5, .01, .04, 1.0, .5, True, True),
    ]
    keys = PARAM_NAMES[1:]
    return [{"n_estimators": 4 if smoke else 32, **dict(zip(keys, values))}
            for values in (settings[:2] if smoke else settings)]


def tuned(tr, feats, target, jobs=2, smoke=False):
    screen = deterministic_channel_subset(tr, 1500 if smoke else 30000)
    stages = []

    def evaluate(frame, configs, stage, splits, repeats):
        X = frame[feats].to_numpy(dtype=np.float32)
        y, groups = frame[target].to_numpy(), frame["channel_id"].to_numpy()
        folds = cv_folds(groups, splits, repeats)
        rows = []
        for i, params in enumerate(configs):
            start = time.monotonic()
            result = cv_score(X, y, groups, folds, params, jobs)
            row = {**result, "stage": stage, "n_rows": len(frame),
                   "n_channels": frame["channel_id"].nunique(), "seconds": time.monotonic() - start}
            stages.append(row)
            rows.append((params, result))
            print(f"    {stage} {i + 1}/{len(configs)}: OOF R2={result['cv_r2']:.4f} "
                  f"({row['seconds']:.1f}s)", flush=True)
        return sorted(rows, key=lambda item: (-item[1]["cv_r2"], json.dumps(item[0], sort_keys=True)))

    screened = evaluate(screen, candidates(smoke), "screen", 3, 1)
    finalists = [{**p, "n_estimators": 8 if smoke else 96} for p, _ in screened[:1 if smoke else 3]]
    refined = evaluate(tr, finalists, "refine", 5, 1 if smoke else 2)
    structure, _ = refined[0]
    tree_options = [{**structure, "n_estimators": n} for n in ([8, 12] if smoke else [96, 192])]
    # Reuse the score already measured at the identical tree count and identical folds.
    tree_rows = []
    for params in tree_options:
        if params == structure:
            result = refined[0][1]
            stages.append({**result, "stage": "tree_count", "n_rows": len(tr),
                           "n_channels": tr["channel_id"].nunique(), "seconds": 0.0})
        else:
            result = evaluate(tr, [params], "tree_count", 5, 1 if smoke else 2)[0][1]
        tree_rows.append((params, result))
    # Prefer fewer trees only for numerically tied OOF scores; never consult test data.
    best, validation = sorted(tree_rows, key=lambda item: (-item[1]["cv_r2"], item[0]["n_estimators"]))[0]
    return best, validation, pd.DataFrame(stages)


def sensitivity_analysis(X, y, groups, selected, jobs=2, smoke=False):
    """One-factor grouped training-only analysis after selection; does not change the winner."""
    baseline = {**selected, "n_estimators": 4 if smoke else 32}
    settings = [("reference (32 trees)" if not smoke else "reference (4 trees)", baseline)]
    if not smoke:
        changes = {"n_estimators": [32, 192], "max_depth": [3, None],
                   "min_samples_leaf": [.001, .06], "max_features": [.5, 1.0],
                   "max_samples": [.5, 1.0], "bootstrap": [not selected["bootstrap"]],
                   "channel_weight": [not selected["channel_weight"]]}
        for name, values in changes.items():
            for value in values:
                params = {**baseline, name: value}
                if not params["bootstrap"]:
                    params["max_samples"] = None
                elif name == "bootstrap":
                    params["max_samples"] = .8
                if params == baseline:
                    continue
                settings.append((f"{name}={value}", params))
    rows, folds = [], cv_folds(groups, 3, 1)
    for name, params in settings:
        result = cv_score(X, y, groups, folds, params, jobs)
        rows.append({**result, "setting": name, "analysis": "post-selection; training only"})
    return pd.DataFrame(rows)


def permutation_sample(df, max_rows=4000):
    """Proportional fixed sample retaining every test channel; full test scores are separate."""
    if len(df) <= max_rows:
        return df.copy()
    counts = df.groupby("channel_id", sort=True).size()
    if max_rows < len(counts):
        raise ValueError("Permutation sample must include at least one row per test channel.")
    allocation = (counts / counts.sum() * (max_rows - len(counts))).apply(np.floor).astype(int) + 1
    allocation = np.minimum(allocation, counts)
    while int(allocation.sum()) < max_rows:
        available = counts - allocation
        channel = (counts / (allocation + 1)).where(available > 0, -1).idxmax()
        allocation[channel] += 1
    return pd.concat([part.sample(n=int(allocation[channel]), random_state=SEED)
                      for channel, part in df.groupby("channel_id", sort=True)]).sort_index()


def feature_group(name):
    if "channel" in name:
        return "Channel statistics"
    if name.startswith("publish_") or name == "is_weekend":
        return "Publishing time"
    if name.startswith("title_") or name == "hashtags_in_title":
        return "Title characteristics"
    if name.startswith(("cat_", "topic_")) or name == "n_topics":
        return "Category/topics"
    return "Video characteristics"


def importance_table(model, sample, feats, target, fset, repeats=5):
    # Sequential permutations avoid copying forests into multiple worker processes.
    perm = permutation_importance(model, sample[feats], sample[target], n_repeats=repeats,
                                  random_state=SEED, n_jobs=1, scoring="r2")
    return pd.DataFrame({"target": target, "feature_set": fset, "feature": feats,
                         "group": [feature_group(c) for c in feats],
                         "impurity_importance": model.feature_importances_,
                         "permutation_importance": perm.importances_mean,
                         "permutation_std": perm.importances_std,
                         "permutation_n_rows": len(sample),
                         "permutation_n_channels": sample["channel_id"].nunique(),
                         "permutation_repeats": repeats,
                         "permutation_baseline_r2": scores(sample[target], model.predict(sample[feats]))["r2"]})


def importance_figure(imp, title):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.6))
    for ax, metric, label in zip(axes, ["impurity_importance", "permutation_importance"],
                                ["Normalized impurity reduction", "Drop in sampled test R²"]):
        part = imp.nlargest(15, metric).iloc[::-1]
        ax.barh(part["feature"].map(lambda x: x.replace("_", " ")), part[metric],
                xerr=part["permutation_std"] if metric == "permutation_importance" else None,
                color="#2a9d8f")
        ax.axvline(0, color="black", lw=.6)
        ax.set(xlabel=label)
    fig.suptitle(title)
    fig.tight_layout()
    return fig


def overfitting_figure(curve, title):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(11, 5))
    x = np.arange(len(curve))
    ax.plot(x, curve["train_r2"], "o-", label="Mean fold training R²", color="#e76f51")
    ax.plot(x, curve["cv_r2"], "o-", label="Pooled grouped OOF R² (3 folds)", color="#2a9d8f")
    ax.set_xticks(x, curve["setting"], rotation=45, ha="right", fontsize=8)
    ax.axhline(0, color="black", lw=.6)
    ax.set(ylabel="R²", title=title)
    ax.legend(frameon=False)
    fig.tight_layout()
    return fig


def comparison_figure(res, target):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4))
    names = ["mean_baseline", "ridge", "decision_tree", MODEL]
    x, width = np.arange(len(names)), .38
    for i, fset in enumerate(FEATURE_SETS):
        values = []
        for name in names:
            part = res[(res["target"] == target) & (res["feature_set"] == fset) & (res["model"] == name)]
            values.append(float(part.iloc[0]["r2"]) if len(part) else np.nan)
        bars = ax.bar(x + (i - .5) * width, values, width, label=FEATURE_SETS[fset])
        ax.bar_label(bars, fmt="%.3f", fontsize=8, padding=2)
    ax.set_xticks(x, ["Mean", "Ridge", "Tuned tree", "Random Forest"])
    ax.axhline(0, color="black", lw=.6)
    ax.set(ylabel="Test R² on unseen channels", title=target)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    return fig


def save_figure(fig, path):
    import matplotlib.pyplot as plt

    fig.savefig(path, dpi=120)
    plt.close(fig)


def plot_diagnostics(path, y, pred, row, title):
    import matplotlib.pyplot as plt

    residual = y - pred
    fig, ax = plt.subplots(1, 4, figsize=(19, 4.4))
    lo, hi = float(min(y.min(), pred.min())), float(max(y.max(), pred.max()))
    ax[0].hexbin(pred, y, gridsize=45, mincnt=1, bins="log", cmap="viridis")
    ax[0].plot([lo, hi], [lo, hi], color="red", lw=1)
    ax[0].set(xlabel="Predicted", ylabel="Actual", title="Held-out predictions")
    ax[1].hexbin(pred, residual, gridsize=45, mincnt=1, bins="log", cmap="viridis")
    ax[1].axhline(0, color="red", lw=1)
    ax[1].set(xlabel="Predicted", ylabel="Actual − predicted", title="Residuals")
    ax[2].hist(residual, bins=60, color="#2a9d8f")
    ax[2].axvline(0, color="red", lw=1)
    ax[2].set(xlabel="Actual − predicted", ylabel="Videos", title="Error distribution")
    ax[3].bar(["Train", "Grouped CV", "Test"], [row["train_r2"], row["cv_r2"], row["r2"]],
              color=["#e76f51", "#2a9d8f", "#264653"])
    ax[3].axhline(0, color="black", lw=.6)
    ax[3].set(ylabel="R²", title="Final model generalization")
    fig.suptitle(title)
    fig.tight_layout()
    save_figure(fig, path)


def compatible_bundle(bundle, fingerprint, smoke=False):
    """Dataset, study protocol, code version and sklearn version must all agree."""
    compatible = (isinstance(fingerprint, dict)
            and fingerprint.get("algorithm") == DATA_FINGERPRINT_ALGORITHM
            and isinstance(bundle, dict) and bundle.get("version") == VERSION
            and bundle.get("data_fingerprint") == fingerprint and bundle.get("protocol") == PROTOCOL
            and bundle.get("smoke") == smoke and bundle.get("sklearn_version") == sklearn.__version__
            and len(bundle.get("models", {})) == 6)
    if not compatible:
        return False
    try:
        expected = {f"{t}|{fs}|{MODEL}" for t in TARGETS for fs in FEATURE_SETS}
        if set(bundle["models"]) != expected:
            return False
        results = pd.DataFrame(bundle["results"])
        if len(results) != 6 or results.duplicated(["target", "feature_set", "model"]).any():
            return False
        if {f"{r.target}|{r.feature_set}|{r.model}" for r in results.itertuples()} != expected:
            return False
        for key, model in bundle["models"].items():
            fset = key.split("|")[1]
            if list(model.feature_names_in_) != bundle["feats"][fset]:
                return False
        for field in ("importance", "overfitting", "tuning", "selected_params", "metadata",
                      "train_means", "feature_cols", "category_features", "topic_features", "channel_presets"):
            if field not in bundle:
                return False
        return True
    except (KeyError, AttributeError, TypeError, ValueError):
        return False


def load_bundle(paths):
    if not paths.bundle.exists():
        return None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", sklearn.exceptions.InconsistentVersionWarning)
            bundle = joblib.load(paths.bundle)
        if "data_fingerprint" not in bundle:
            print("Saved forest uses a legacy byte MD5. Upgrade without retraining: "
                  "python src/models/random_forest.py migrate")
            return None
        if bundle.get("sklearn_version") != sklearn.__version__:
            print(f"Saved forest requires scikit-learn=={bundle.get('sklearn_version')}; "
                  f"installed version is {sklearn.__version__}.")
            return None
        if not compatible_bundle(bundle, dataset_fingerprint(paths.data), paths.smoke):
            print("Saved forest is incompatible with this dataset/protocol/library version. Run train.")
            return None
        return bundle
    except Exception as exc:
        print(f"Could not read {paths.bundle}: {exc}. Run train to rebuild it.")
        return None


def _fingerprint_report_updates(bundle, paths, bundle_bytes):
    """Prepare and validate report metadata before changing any saved artifact."""
    updates = {}
    summary_path = paths.out / "summary.json"
    if summary_path.exists():
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        summary["data_fingerprint"] = bundle["data_fingerprint"]
        summary["bundle_bytes"] = bundle_bytes
        updates[summary_path] = json.dumps(summary, indent=2, default=json_default) + "\n"
    report_path = paths.out / "report.md"
    if report_path.exists():
        content = report_path.read_text(encoding="utf-8")
        legacy = f"Dataset MD5: `{bundle.get('data_md5')}`."
        signature = bundle["data_fingerprint"]
        replacement = (f"Dataset fingerprint ({signature['algorithm']}): `{signature['hexdigest']}`. "
                       f"Historical training-file MD5 (provenance only): `{bundle.get('data_md5')}`. "
                       f"Serialized models require scikit-learn=={bundle['sklearn_version']}.")
        if legacy in content:
            updates[report_path] = content.replace(legacy, replacement, 1)
    return updates


def refresh_fingerprint_reports(bundle, paths, updates=None):
    """Atomically refresh RF metadata text only; never rewrite scores, CSVs or plots."""
    if updates is None:
        updates = _fingerprint_report_updates(bundle, paths, paths.bundle.stat().st_size)
    for path, content in updates.items():
        if path.read_text(encoding="utf-8") == content:
            continue
        temporary = path.with_suffix(path.suffix + ".tmp")
        try:
            temporary.write_text(content, encoding="utf-8")
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def _model_state_digest(models):
    """Hash fitted state, excluding uninitialized padding in sklearn node structs.

    NumPy structured node arrays contain padding bytes that can change during a
    joblib round trip. Hash every named field in a contiguous array instead; no
    learned threshold, feature, value, sample count or other fitted state is omitted.
    """
    state = {}
    for key, forest in models.items():
        trees = []
        for tree in forest.estimators_:
            tree_state = tree.tree_.__getstate__().copy()
            nodes = tree_state.pop("nodes")
            tree_state["node_fields"] = {name: np.ascontiguousarray(nodes[name])
                                         for name in nodes.dtype.names}
            trees.append(({k: v for k, v in vars(tree).items() if k != "tree_"}, tree_state))
        state[key] = ({k: v for k, v in vars(forest).items() if k != "estimators_"}, trees)
    return joblib.hash(state)


def migrate_bundle_fingerprint(paths):
    """Explicit, verified metadata-only upgrade of an existing trusted local bundle.

    A legacy byte hash must match the current file or its exact LF/CRLF variant.
    No fitting, prediction, data/result rewriting, or implicit loader migration.
    """
    if not paths.bundle.exists():
        raise ValueError(f"No saved forest to migrate: {paths.bundle}")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", sklearn.exceptions.InconsistentVersionWarning)
            bundle = joblib.load(paths.bundle)
    except Exception as exc:
        raise ValueError(f"Cannot migrate saved forest: {exc}") from exc
    fingerprint = dataset_fingerprint(paths.data)
    if "data_fingerprint" in bundle:
        if not compatible_bundle(bundle, fingerprint, paths.smoke):
            raise ValueError("Saved fingerprint, model structure or scikit-learn version is incompatible; "
                             "no files were changed.")
        refresh_fingerprint_reports(bundle, paths)
        return bundle
    if not _legacy_dataset_matches(paths.data, bundle.get("data_md5")):
        raise ValueError("Dataset differs from the legacy training file beyond LF/CRLF line endings; "
                         "no files were changed.")
    upgraded = {**bundle, "data_fingerprint": fingerprint}
    if not compatible_bundle(upgraded, fingerprint, paths.smoke):
        raise ValueError(f"Legacy model/protocol is incompatible. Required scikit-learn: "
                         f"{bundle.get('sklearn_version')}; installed: {sklearn.__version__}. "
                         "No files were changed.")
    temporary = paths.bundle.with_suffix(".joblib.tmp")
    try:
        joblib.dump(upgraded, temporary, compress=3)
        verified = joblib.load(temporary)
        if (not compatible_bundle(verified, fingerprint, paths.smoke)
                or _model_state_digest(verified["models"]) != _model_state_digest(bundle["models"])
                or any(joblib.hash(verified[key]) != joblib.hash(bundle[key])
                       for key in bundle if key != "models")):
            raise ValueError("Migration failed preservation verification; original bundle retained.")
        updates = _fingerprint_report_updates(upgraded, paths, temporary.stat().st_size)
        temporary.replace(paths.bundle)
    finally:
        temporary.unlink(missing_ok=True)
    refresh_fingerprint_reports(upgraded, paths, updates)
    return upgraded


def json_default(value):
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(f"Cannot serialize {type(value)}")


def markdown_table(frame):
    # Avoid an optional tabulate dependency.
    values = frame.round(6).astype(object).where(frame.notna(), "").astype(str)
    return "\n".join(["| " + " | ".join(values.columns) + " |",
                      "| " + " | ".join(["---"] * len(values.columns)) + " |"]
                     + ["| " + " | ".join(row) + " |" for row in values.to_numpy()])


def write_reports(bundle, paths):
    """Regenerate analytical outputs from saved measurements, with no refitting."""
    paths.out.mkdir(parents=True, exist_ok=True)
    res = pd.DataFrame(bundle["results"])
    bundle["importance"].to_csv(paths.out / "feature_importance.csv", index=False)
    tuning = bundle["tuning"].copy()
    tuning["stage_rank"] = tuning.groupby(["target", "feature_set", "stage"])["cv_r2"].rank(
        method="min", ascending=False).astype(int)
    tuning["selected_final"] = tuning.apply(lambda row: row["stage"] == "tree_count" and all(
        (pd.isna(row[name]) and value is None) or row[name] == value
        for name, value in bundle["selected_params"][f"{row['target']}|{row['feature_set']}"].items()), axis=1)
    tuning.to_csv(paths.out / "tuning_grid.csv", index=False)
    bundle["overfitting"].to_csv(paths.out / "overfitting_analysis.csv", index=False)
    groups = bundle["importance"].groupby(["target", "feature_set", "group"], as_index=False)[
        ["impurity_importance", "permutation_importance"]].sum()
    groups.to_csv(paths.out / "feature_groups.csv", index=False)
    shared = pd.read_csv(paths.results) if paths.results.exists() else pd.DataFrame()
    if not shared.empty:
        shared = shared[shared["model"].isin(["mean_baseline", "ridge", "decision_tree"])]
    comparison = pd.concat([shared, res], ignore_index=True)
    keep = ["target", "feature_set", "model", "r2", "mae", "rmse"]
    comparison[keep].to_csv(paths.out / "comparison.csv", index=False)
    for target in TARGETS:
        save_figure(comparison_figure(comparison, target), paths.out / f"comparison_{target}.png")
    summary = {k: bundle[k] for k in ("version", "trained_at", "data_md5", "data_fingerprint", "protocol", "smoke",
                                      "sklearn_version", "metadata", "selected_params", "results")}
    summary["bundle_bytes"] = paths.bundle.stat().st_size
    (paths.out / "summary.json").write_text(json.dumps(summary, indent=2, default=json_default) + "\n", encoding="utf-8")
    text = ["# Random Forest experiment" + (" — SMOKE / PRELIMINARY" if paths.smoke else ""),
            f"\nTrained: {bundle['trained_at']}. Dataset fingerprint "
            f"({bundle['data_fingerprint']['algorithm']}): `{bundle['data_fingerprint']['hexdigest']}`. "
            f"Historical training-file MD5 (provenance only): `{bundle['data_md5']}`. "
            f"Serialized models require scikit-learn=={bundle['sklearn_version']}.",
            "\n## Final evaluation\n", markdown_table(res[["target", "feature_set", "train_r2", "cv_r2", "r2", "mae", "rmse"]]),
            "\nCV = pooled row-weighted out-of-fold scores averaged over shuffled channel repeats. "
            "CV is reused for selection, so it can be optimistic; it is not nested CV. "
            + ("Smoke scores use a reduced held-out channel subset and are preliminary."
             if paths.smoke else "The final test scores use every row in the original held-out partition."),
            "\nThe winner maximizes mean repeated pooled OOF R² on training channels. Fewer trees break "
            "numerical ties. No test metric influences the decision. Stage ranks and final selection flags "
            "are recorded in tuning_grid.csv; the complete design is in src/models/README.md.",
            "\n## Selected parameters\n"]
    for key, params in bundle["selected_params"].items():
        text.append(f"- `{key}`: `{json.dumps(params)}`")
    text += ["\n## Comparison\n", markdown_table(comparison[keep]), "\n## Feature reliance\n"]
    for target in TARGETS:
        for fset in FEATURE_SETS:
            imp = bundle["importance"]
            imp = imp[(imp["target"] == target) & (imp["feature_set"] == fset)]
            top = imp.nlargest(5, "permutation_importance")
            text.append(f"- `{target}|{fset}`: " + ", ".join(
                f"{r.feature} ({r.permutation_importance:.4f} R² drop)" for r in top.itertuples()))
    text += ["\n## Generalization and limitations\n",
             "Forest averaging reduces the variance of a single tree; correlated videos still let small leaves "
             "memorize channels. The sensitivity plot uses training channels only; its 3-fold baseline differs "
             "from repeated 5-fold selection. All one-factor comparisons use 32 trees except the tree-count "
             "experiment, so each non-tree-count change has a common reference. Interactions remain "
             "confounded in the bounded candidate search.",
             "\nImpurity importance favors continuous/high-cardinality predictors. Permutation importance uses "
             "a fixed proportional sample retaining every held-out channel (see CSV for counts), after selection. "
             "Its standard deviation is shuffle variability, not a confidence interval. Correlated predictors share "
             "reliance and shuffling can create unrealistic combinations; group totals are descriptive sums, "
             "not joint group permutation importance. R² drops are not a variance decomposition and can exceed "
             "the original R² if shuffling produces negative R². Feature reliance is not causal influence.",
             "\nOrdinary row-level OOB validation cannot guarantee independent channels and is not used for selection. "
             "Channel statistics were measured after some videos; preprocessing (cap, imputation, vocabulary and "
             "variance filters) used the original full dataset. These inherited limitations are documented rather "
             "than changing the team's shared experiment. rel_log_views subtracts the channel MEDIAN log views; "
             "near-zero R² indicates limited metadata signal. The sample favors popular English-language channels."]
    for row in res.itertuples():
        text.append(f"\n- `{row.target}|{row.feature_set}`: train–CV gap {row.train_r2 - row.cv_r2:.4f}; "
                    f"CV–test gap {row.cv_r2 - row.r2:.4f}. These describe channel generalization, "
                    "not a formal statistical significance test.")
    (paths.out / "report.md").write_text("\n".join(text) + "\n", encoding="utf-8")


def train(paths, force=False, jobs=2):
    if jobs < 1:
        raise ValueError("--jobs must be a positive number of tree workers.")
    old = None if force else load_bundle(paths)
    if old is None and not force and paths.bundle.exists():
        raise ValueError("Existing forest could not be loaded. Use migrate for a legacy MD5 bundle, "
                         "or --force only for intentional retraining after reviewing the mismatch.")
    if old is not None:
        print("Compatible saved forest: nothing was retrained or re-tested. Use --force to retrain.")
        write_reports(old, paths)
        if not paths.smoke:
            update_results_csv(paths.results, old["results"], [MODEL])
        print_report(old, paths)
        return old
    started = time.monotonic()
    md5 = file_md5(paths.data) if paths.data.exists() else None
    fingerprint = dataset_fingerprint(paths.data) if paths.data.exists() else None
    df, feature_cols = load_data(paths)
    tr, te = df[df["split"] == "train"].copy(), df[df["split"] == "test"].copy()
    if paths.smoke:
        tr = deterministic_channel_subset(tr, 1500)
        # Keep enough complete channels even for very prolific channels.
        if tr["channel_id"].nunique() < 5:
            chosen = sorted(df.loc[df["split"] == "train", "channel_id"].unique())[:5]
            tr = df[(df["split"] == "train") & df["channel_id"].isin(chosen)].copy()
        te = deterministic_channel_subset(te, 700)
        print("SMOKE / PRELIMINARY: separate artifact and reports; shared results are untouched.")
    metadata = {"n_rows": len(df), "n_features": len(feature_cols), "n_train": len(tr), "n_test": len(te),
                "n_train_channels": tr["channel_id"].nunique(), "n_test_channels": te["channel_id"].nunique(),
                "seed": SEED, "jobs": jobs, "python_version": platform.python_version(),
                "numpy_version": np.__version__, "pandas_version": pd.__version__,
                "screen_max_rows": 1500 if paths.smoke else 30000,
                "selection_folds": 5, "selection_repeats": 1 if paths.smoke else 2,
                "selection_metric": "mean repeated pooled OOF R2; test excluded",
                "leaf_size": "fraction of rows in each fit; no feature scaling"}
    print(json.dumps(metadata, indent=2), flush=True)
    paths.out.mkdir(parents=True, exist_ok=True)
    models, results, importance, tuning, curves, selected, feats_of = {}, [], [], [], [], {}, {}
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    groups = tr["channel_id"].to_numpy()
    sample = permutation_sample(te, 300 if paths.smoke else 4000)
    # Audit the exact interpretation sample without storing extra video metadata.
    sample[["video_id", "channel_id"]].to_csv(paths.out / "permutation_sample.csv", index=False)
    for target in TARGETS:
        for fset in FEATURE_SETS:
            print(f"\n[{target} | {fset}] tuning", flush=True)
            feats = select_features(feature_cols, fset)
            feats_of[fset] = feats
            params, validation, table = tuned(tr, feats, target, jobs, paths.smoke)
            selected[f"{target}|{fset}"] = params
            tuning.append(table.assign(target=target, feature_set=fset))
            Xtr, Xte = tr[feats], te[feats]
            ytr, yte = tr[target].to_numpy(), te[target].to_numpy()
            forest = fit_forest(Xtr, ytr, groups, params, jobs)
            pred = forest.predict(Xte)
            row = {"target": target, "feature_set": fset, "n_train": len(tr), "n_test": len(te),
                   "n_features": len(feats), "trained_at": stamp, "model": MODEL,
                   **scores(yte, pred), **params, "train_r2": scores(ytr, forest.predict(Xtr))["r2"],
                   **{k: validation[k] for k in ("cv_r2", "cv_rmse", "cv_mae", "cv_r2_std")}}
            results.append(row)
            models[f"{target}|{fset}|{MODEL}"] = forest
            print(f"  Selected {params}; train R2={row['train_r2']:.4f}, "
                  f"CV R2={row['cv_r2']:.4f}, test R2={row['r2']:.4f}", flush=True)
            curve = sensitivity_analysis(Xtr, ytr, groups, params, jobs, paths.smoke)
            curves.append(curve.assign(target=target, feature_set=fset))
            imp = importance_table(forest, sample, feats, target, fset, 2 if paths.smoke else 5)
            importance.append(imp)
            label = f"Random Forest | {target} | {FEATURE_SETS[fset]}"
            save_figure(importance_figure(imp, label), paths.out / f"importance_{target}_{fset}.png")
            save_figure(overfitting_figure(curve, label), paths.out / f"overfitting_{target}_{fset}.png")
            plot_diagnostics(paths.out / f"diagnostics_{target}_{fset}.png", yte, pred, row, label)
    bundle = {"version": VERSION, "protocol": PROTOCOL, "smoke": paths.smoke,
              "sklearn_version": sklearn.__version__, "trained_at": stamp, "data_md5": md5,
              "data_fingerprint": fingerprint,
              "feature_cols": feature_cols, "feats": feats_of, "columns": feats_of,
              "category_features": [c for c in feature_cols if c.startswith("cat_")],
              "topic_features": [c for c in feature_cols if c.startswith("topic_")],
              "train_means": {t: float(tr[t].mean()) for t in TARGETS},
              "channel_presets": channel_presets(tr[[c for c in ["channel_id"] + CHANNEL_FEATURES if c in tr.columns]]),
              "models": models, "results": results, "selected_params": selected, "metadata": metadata,
              "importance": pd.concat(importance, ignore_index=True),
              "tuning": pd.concat(tuning, ignore_index=True),
              "overfitting": pd.concat(curves, ignore_index=True)}
    metadata["elapsed_seconds"] = time.monotonic() - started
    paths.bundle.parent.mkdir(parents=True, exist_ok=True)
    temporary = paths.bundle.with_suffix(".joblib.tmp")
    try:
        joblib.dump(bundle, temporary, compress=3)
        temporary.replace(paths.bundle)
    finally:
        temporary.unlink(missing_ok=True)
    if not paths.smoke:
        update_results_csv(paths.results, results, [MODEL])
    write_reports(bundle, paths)
    size = paths.bundle.stat().st_size
    print(f"\nSaved {paths.bundle} ({size / 1024**2:.2f} MiB); elapsed {time.monotonic() - started:.0f}s")
    if size >= 100_000_000:
        print("Artifact exceeds 100 MB: keep it local and reproduce with train; do not stage it in Git.")
    print_report(bundle, paths)
    return bundle


def print_report(bundle, paths=None):
    label = "SMOKE / PRELIMINARY" if bundle.get("smoke") else "Final held-out test"
    signature = bundle['data_fingerprint']
    print(f"\n{label}; trained {bundle['trained_at']}; dataset {signature['algorithm']} "
          f"{signature['hexdigest']}; requires scikit-learn=={bundle['sklearn_version']}")
    res = pd.DataFrame(bundle["results"])
    print(res[["target", "feature_set", "train_r2", "cv_r2", "r2", "mae", "rmse"]]
          .round(6).to_string(index=False))
    print("\nSelected parameters (training-only grouped CV):")
    for key, params in bundle["selected_params"].items():
        print(f"  {key}: {params}")
    if paths:
        print(f"\nAnalysis: {paths.out / 'report.md'}\nPlots and tables: {paths.out}")


def display_table(frame):
    """Arrow-compatible UI table: max_features can contain both fractions and 'sqrt'."""
    table = frame.round(5).copy()
    if "max_features" in table:
        table["max_features"] = table["max_features"].astype(str)
    return table


def run_app():
    """Read saved forest artifacts; hypothetical inputs never trigger training."""
    import matplotlib.pyplot as plt
    import streamlit as st

    st.set_page_config(page_title="YouTube engagement: random forest", layout="wide")
    paths = Paths(default_root())
    train_command = "python src/models/random_forest.py train"
    if not paths.bundle.exists():
        st.error("No trained Random Forest bundle found. Train the six models once, then reload:")
        st.code(train_command)
        st.stop()
    if not paths.data.exists():
        st.error("The shared dataset is missing. Restore data/processed/dataset_model.csv from the repository.")
        st.stop()

    @st.cache_resource(show_spinner=False)
    def load_saved(root, modified_ns, size):
        return load_bundle(Paths(root))

    @st.cache_data(show_spinner=False)
    def dataset_checksum(path, modified_ns, size):
        return dataset_fingerprint(path)

    artifact_stat = paths.bundle.stat()
    bundle = load_saved(str(paths.root), artifact_stat.st_mtime_ns, artifact_stat.st_size)
    if bundle is None or bundle.get("version") != VERSION:
        st.error("The saved bundle is corrupt or incompatible with this implementation. Rebuild it:")
        st.code(train_command + " --force")
        st.stop()
    data_stat = paths.data.stat()
    checksum = dataset_checksum(str(paths.data), data_stat.st_mtime_ns, data_stat.st_size)
    if bundle.get("data_fingerprint") != checksum:
        st.error("The saved forest was trained on a different dataset. Rebuild it before predicting:")
        st.code(train_command + " --force")
        st.stop()

    results = pd.DataFrame(bundle["results"])
    try:
        all_results = pd.read_csv(paths.results) if paths.results.exists() else results.copy()
    except (OSError, ValueError) as exc:
        st.warning(f"Could not read the shared comparison table: {exc}")
        all_results = results.copy()
    # The loaded artifact is the source of truth for the forest's displayed scores.
    all_results = pd.concat([
        all_results.loc[all_results["model"] != "random_forest"], results
    ], ignore_index=True)

    st.title("YouTube engagement: random forest")
    st.caption(f"Trained {bundle['trained_at']} · final scores use channels never seen during fitting.")
    with st.sidebar:
        st.header("Model")
        target = st.selectbox("Target", TARGETS, format_func=lambda t: TARGET_LABELS[t])
        st.caption(TARGET_HELP[target])
        fset = st.radio("Features", list(FEATURE_SETS), format_func=lambda key: FEATURE_SETS[key])
        st.caption("Six separately tuned models; the application only loads saved models.")

    key = f"{target}|{fset}"
    forest = bundle["models"][key + "|random_forest"]
    row_score = results.loc[(results["target"] == target) & (results["feature_set"] == fset)].iloc[0]
    importance = bundle["importance"]
    importance = importance.loc[(importance["target"] == target) & (importance["feature_set"] == fset)]
    curve = bundle["overfitting"]
    curve = curve.loc[(curve["target"] == target) & (curve["feature_set"] == fset)].reset_index(drop=True)
    tab_pred, tab_res, tab_imp, tab_analysis, tab_about = st.tabs([
        "Predict a video", "Model results", "Feature importance", "Overfitting and analysis", "About"
    ])

    with tab_pred:
        left, right = st.columns([1, 1])
        with left:
            st.subheader("Video")
            title = st.text_input("Title", "I tried the new phone for 30 days")
            c1, c2 = st.columns(2)
            duration_min = c1.number_input("Duration (minutes)", min_value=1.0, max_value=600.0,
                                           value=15.0, step=1.0)
            age_days = c2.slider("Days since publication", 30, 1094, 180,
                                 help="Predict performance measured this many days after publication.")
            c1, c2, c3 = st.columns(3)
            weekday = c1.selectbox("Weekday", range(7), index=1, format_func=lambda i: WEEKDAYS[i])
            hour = c2.slider("Hour (UTC)", 0, 23, 15)
            month = c3.selectbox("Month", range(1, 13), index=10,
                                 format_func=lambda i: MONTHS[i - 1])
            cats = [c[4:] for c in bundle["category_features"]] + ["other"]
            category = st.selectbox("Category", cats,
                                    index=cats.index("entertainment") if "entertainment" in cats else 0,
                                    format_func=pretty)
            topic_options = [t[6:] for t in bundle["topic_features"]]
            topics = st.multiselect("YouTube topics", topic_options, format_func=pretty,
                                    default=["entertainment"] if "entertainment" in topic_options else [])
            c1, c2, c3 = st.columns(3)
            tags_count = c1.number_input("Number of tags", min_value=0, max_value=100, value=15, step=1)
            description_length = c2.number_input("Description length (chars)", min_value=0,
                                                 max_value=5000, value=1000, step=100)
            hashtags_desc = c3.number_input("Hashtags in description", min_value=0,
                                            max_value=100, value=3, step=1)
            c1, c2, c3 = st.columns(3)
            has_link = c1.checkbox("Description has a link", value=True)
            has_captions = c2.checkbox("Has captions", value=False)
            comments_disabled = c3.checkbox("Comments disabled", value=False)

            st.subheader("Channel")
            presets = bundle["channel_presets"]
            choices = list(presets) + ["Custom"]
            choice = st.selectbox("Start from", choices, index=min(1, len(choices) - 1))
            base = presets.get(choice, {"subscribers": 1_000_000, "video_count": 1000,
                                        "avg_views": 500_000, "shorts_share": 0.1})
            if fset == "video_only":
                st.info("The selected model ignores channel statistics.")
            c1, c2, c3 = st.columns(3)
            subscribers = c1.number_input("Subscribers", min_value=0, max_value=1_000_000_000,
                                          value=int(np.clip(base["subscribers"], 0, 1_000_000_000)),
                                          step=10_000, key=f"rf_subs_{choice}")
            video_count = c2.number_input("Videos on the channel", min_value=1, max_value=1_000_000,
                                          value=int(np.clip(base["video_count"], 1, 1_000_000)),
                                          step=100, key=f"rf_videos_{choice}")
            avg_views = c3.number_input("Average views per video", min_value=0, max_value=1_000_000_000,
                                        value=int(np.clip(base["avg_views"], 0, 1_000_000_000)),
                                        step=10_000, key=f"rf_views_{choice}")
            shorts_share = st.slider("Share of Shorts on the channel", 0.0, 0.5,
                                     float(np.clip(base["shorts_share"], 0.0, 0.5)),
                                     key=f"rf_shorts_{choice}")

        values = {"title": title, "age_days": age_days, "hour": hour, "weekday": weekday, "month": month,
                  "duration_sec": duration_min * 60, "tags_count": tags_count, "has_captions": has_captions,
                  "description_length": description_length, "has_link": has_link,
                  "hashtags_in_description": hashtags_desc, "comments_disabled": comments_disabled,
                  "subscribers": subscribers, "video_count": video_count, "avg_views": avg_views,
                  "shorts_share": shorts_share, "category": category, "topics": topics}
        X = build_feature_row(bundle["feature_cols"], values).loc[:, bundle["feats"][fset]]
        prediction = float(forest.predict(X)[0])
        headline, context, error = describe_prediction(target, prediction, float(row_score["mae"]),
                                                        bundle["train_means"][target])
        with right:
            st.subheader("Prediction")
            st.metric("Random Forest", headline)
            st.write(context)
            st.write(error)
            st.caption(f"Training mean baseline: {bundle['train_means'][target]:.4f} in {target} units.")
            st.caption("The error above summarizes held-out MAE; it is not a confidence interval for this video.")
            st.write("The forest averages predictions from many trees trained with different samples and "
                     "feature choices. Each tree can represent thresholds and interactions.")
            if target == "log_views":
                st.caption("Exponentiating a prediction in log space gives a typical count; it does not "
                           "estimate the arithmetic mean of views without a retransformation correction.")
            elif target == "rel_log_views":
                st.caption("Relative performance is measured against the channel's median log(1 + views). "
                           "A ratio of 1 means typical performance for that channel.")
            st.info("These are observational predictions for channels resembling the dataset. Editing a title "
                    "or publishing hour does not guarantee a causal improvement.")
            st.subheader("Selected configuration")
            st.json(bundle["selected_params"][key])

    with tab_res:
        st.subheader(f"Performance on unseen channels: {target}")
        fig = comparison_figure(all_results, target)
        st.pyplot(fig)
        plt.close(fig)
        comparison = all_results.loc[
            (all_results["target"] == target)
            & all_results["model"].isin(["mean_baseline", "ridge", "decision_tree", "random_forest"])
        ]
        show = ["feature_set", "model", "r2", "mae", "rmse", "train_r2", "cv_r2", "cv_rmse"]
        st.dataframe(comparison[[c for c in show if c in comparison.columns]].round(5),
                     hide_index=True, width="stretch")
        st.caption("R² measures explained variation; higher is better. MAE and RMSE use the target's units; "
                   "lower is better. A held-out R² can be negative. All models use the same test channels.")
        st.subheader("Selected hyperparameters")
        st.json(bundle["selected_params"][key])
        diagnostic = paths.out / f"diagnostics_{target}_{fset}.png"
        if diagnostic.exists():
            st.image(str(diagnostic), caption="Held-out prediction and error diagnostics")

    with tab_imp:
        st.subheader(f"Feature reliance: {TARGET_LABELS[target]} · {FEATURE_SETS[fset]}")
        fig = importance_figure(importance, "Impurity and permutation importance (top 15)")
        st.pyplot(fig)
        plt.close(fig)
        show = ["feature", "group", "impurity_importance", "permutation_importance", "permutation_std"]
        st.dataframe(importance[[c for c in show if c in importance.columns]].round(6),
                     hide_index=True, width="stretch")
        st.caption("Impurity importance sums the reduction in training squared error across trees. It can "
                   "favor continuous variables and variables with many possible splits. Permutation "
                   "importance measures the drop in evaluation R² after shuffling a feature. Correlated "
                   "predictors can substitute for one another, and shuffling can create unrealistic combinations. "
                   "The repetition standard deviation describes permutation variability, not a confidence interval. "
                   "Both measures describe predictive reliance, not causal effects.")
        sampling_cols = [c for c in ["permutation_n_rows", "permutation_n_channels", "permutation_repeats"]
                         if c in importance.columns]
        if sampling_cols and not importance.empty:
            st.write("Permutation evaluation settings:")
            st.dataframe(importance[sampling_cols].head(1), hide_index=True, width="stretch")

    with tab_analysis:
        st.subheader("Training, grouped validation, and final test")
        c1, c2, c3 = st.columns(3)
        c1.metric("Training R²", f"{row_score['train_r2']:.4f}")
        c2.metric("Grouped CV R²", f"{row_score['cv_r2']:.4f}")
        c3.metric("Held-out test R²", f"{row_score['r2']:.4f}")
        if not curve.empty:
            fig = overfitting_figure(curve, f"Complexity and generalization | {target} | {fset}")
            st.pyplot(fig)
            plt.close(fig)
            st.dataframe(display_table(curve), hide_index=True, width="stretch")
        st.caption("Complexity experiments use training channels and grouped validation only. The test "
                   "partition is reserved for the final selected model. Compare experiments within the "
                   "same stage and data budget. Larger train-versus-validation gaps suggest memorization "
                   "of channel-specific patterns. More trees stabilize an average; they do not remove "
                   "correlation between videos of the same channel.")
        st.subheader("Search audit trail")
        tuning = bundle["tuning"]
        tuning = tuning.loc[(tuning["target"] == target) & (tuning["feature_set"] == fset)]
        st.dataframe(display_table(tuning), hide_index=True, width="stretch")
        st.caption("Parameters were selected using pooled out-of-fold predictions within each repeat, "
                   "then averaged across repeats. Row-level out-of-bag scores cannot replace channel-grouped "
                   "validation because other videos from the same channel can remain in a tree's training data.")

    with tab_about:
        st.markdown("""
**Random Forest regression.** Each regression tree splits observations into groups and predicts their
average outcome. A forest averages many such trees. Bootstrap sampling and random feature subsets make
trees less correlated, usually reducing the variance of a single tree. Depth and leaf-size constraints
still matter: bagging cannot guarantee generalization to unfamiliar channels.

**Our experiment.** Six models separately predict engagement rate, log(1 + views), and views relative to
the channel median, using either all features or video features alone. Raw numeric features are used
without standardization. The shared dataset and its existing channel split remain unchanged.

**Evaluation.** Training and test channels are disjoint. Hyperparameters are chosen through repeated,
channel-grouped cross-validation on training rows only; final R², MAE, and RMSE are computed on held-out
channels. Final metrics count each video equally even when channel weighting is used during fitting.

**Limits.** The sample comes from popular charts and mostly represents established channels. Channel
statistics were measured at collection time, after some videos were published; they are not strict
publication-time covariates. Video age and post-publication engagement settings also limit a prospective
interpretation. The relative target uses the channel's observed median and is not an absolute view-count
forecast. Correlated predictors complicate feature importance, and predictive association is not causation.
Near-zero R² for relative performance would indicate weak available signal, not necessarily a defective model.

""")
        st.subheader("Training metadata")
        st.json(bundle["metadata"])



def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", help="repository root (or DM_ROOT)")
    common.add_argument("--smoke", action="store_true", help="isolated preliminary experiment")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd")
    training = sub.add_parser("train", parents=[common], help="tune, evaluate, save and report")
    training.add_argument("--force", action="store_true", help="intentionally retrain")
    training.add_argument("--jobs", type=int, default=2, help="parallel tree workers (default: 2)")
    sub.add_parser("report", parents=[common], help="display saved measurements without training")
    sub.add_parser("migrate", parents=[common], help="upgrade legacy fingerprint metadata without fitting")
    sub.add_parser("app", parents=[common], help="start Streamlit without training")
    args = parser.parse_args()
    if args.cmd is None:
        parser.print_help()
        return
    root = (Path(args.root) if args.root else default_root()).resolve()
    paths = Paths(root, args.smoke)
    try:
        if args.cmd == "train":
            train(paths, args.force, args.jobs)
        elif args.cmd == "migrate":
            bundle = migrate_bundle_fingerprint(paths)
            print("Dataset fingerprint metadata is current; no models were retrained.")
            print_report(bundle, paths)
        elif args.cmd == "report":
            bundle = load_bundle(paths)
            if bundle is None:
                raise ValueError("No compatible saved model. Run: python src/models/random_forest.py train")
            print_report(bundle, paths)
        else:
            if args.smoke:
                raise ValueError("The app uses official models. Smoke artifacts are preliminary; use report --smoke.")
            if load_bundle(paths) is None:
                raise ValueError("No compatible saved model. Run: python src/models/random_forest.py train")
            env = dict(os.environ, DM_ROOT=str(root))
            result = subprocess.run([sys.executable, "-m", "streamlit", "run", str(Path(__file__).resolve())], env=env)
            if result.returncode:
                raise ValueError(f"Streamlit exited with status {result.returncode}.")
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(1, f"Random Forest: {exc}\n")


def _running_in_streamlit():
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return get_script_run_ctx(suppress_warning=True) is not None
    except ImportError:
        return False


if __name__ == "__main__":
    if _running_in_streamlit():
        run_app()
    else:
        main()
