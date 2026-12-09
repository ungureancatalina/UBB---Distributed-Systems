"""Re-evaluate the four model families and mean baseline, without fitting anything.

python src/evaluate.py
Writes only reports/final_evaluation/; reports/results.csv is never changed.
"""
import argparse
from pathlib import Path
import sys

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent / "models"))
from linear_regression import TARGETS, FEATURE_SETS, add_cyclical, default_root, scores
from random_forest import dataset_fingerprint, _legacy_dataset_matches, load_data, markdown_table
from gradient_boosting import Paths

METHODS = {
    "mean_baseline": "Mean baseline", "ridge": "Ridge",
    "decision_tree": "Decision Tree", "random_forest": "Random Forest",
    "gradient_boosting": "XGBoost",
}


def evaluate(root):
    paths = Paths(root)
    df, _ = load_data(paths)
    tr, te = df[df.split == "train"], df[df.split == "test"]
    signature = dataset_fingerprint(paths.data)
    bundles = {}
    for method, filename in [("ridge", "linear_regression"), ("decision_tree", "decision_tree"),
                             ("random_forest", "random_forest"), ("gradient_boosting", "gradient_boosting")]:
        path = paths.root / "models" / f"{filename}.joblib"
        bundle = joblib.load(path)
        if "data_fingerprint" in bundle:
            matches = bundle["data_fingerprint"] == signature
        else:
            matches = _legacy_dataset_matches(paths.data, bundle.get("data_md5"))
        if not matches:
            raise ValueError(f"Dataset mismatch for {path}. No model was retrained.")
        bundles[method] = bundle
    rows = []
    for target in TARGETS:
        for fs in FEATURE_SETS:
            y = te[target].to_numpy()
            common = dict(target=target, feature_set=fs, n_train=len(tr), n_test=len(te))
            rows.append(dict(**common, model="mean_baseline",
                             **scores(y, np.full(len(te), tr[target].mean()))))
            for method, bundle in bundles.items():
                X = te[bundle["feats"][fs]]
                if method == "ridge":
                    X = add_cyclical(X)[bundle["columns"][fs]]
                estimator = bundle["models"][f"{target}|{fs}|{method}"]
                rows.append(dict(**common, model=method, **scores(y, estimator.predict(X))))
    results = pd.DataFrame(rows)
    out = paths.root / "reports/final_evaluation"
    out.mkdir(parents=True, exist_ok=True)
    results.to_csv(out / "results.csv", index=False)
    # The existing shared CSV is a read-only cross-check for the three older families.
    previous = pd.read_csv(paths.root / "reports/results.csv")
    check = results.merge(previous, on=["model", "target", "feature_set"], suffixes=("_new", "_old"))
    max_difference = max(float((check[f"{m}_new"]-check[f"{m}_old"]).abs().max())
                         for m in ["mae", "rmse", "r2"])
    lines = ["# Final comparison\n",
             "Same channel-disjoint test partition, same targets and metrics. "
             "All values below were recomputed from saved models; this evaluator never fits models. "
             "Ridge represents the linear family, matching the existing team comparison. "
             "Unpruned/depth-3 trees and OLS/Lasso remain in the original reports.\n",
             markdown_table(results[["target", "feature_set", "model", "r2", "mae", "rmse"]]),
             f"\nMaximum metric difference versus matching existing shared CSV rows: {max_difference:.3g}.\n",
             "## Observed results\n"]
    for target in TARGETS:
        part = results[results.target == target]
        plot = part.pivot(index="model", columns="feature_set", values="r2").reindex(METHODS)
        plot.index = [METHODS[x] for x in plot.index]
        ax = plot.plot.bar(figsize=(9, 4.5), rot=15, color=["#264653", "#e9c46a"])
        ax.axhline(0, color="black", linewidth=.7)
        ax.set(title=target, ylabel="Test R2 on unseen channels", xlabel="")
        ax.figure.tight_layout()
        ax.figure.savefig(out / f"comparison_{target}.png", dpi=120)
        plt.close(ax.figure)
        for fs in FEATURE_SETS:
            subset = part[part.feature_set == fs]
            best = subset.loc[subset.r2.idxmax()]
            boosting = subset[subset.model == "gradient_boosting"].iloc[0]
            lines.append(f"- `{target}`, `{fs}`: highest observed test R2 is "
                         f"{best.r2:.4f} ({METHODS[best.model]}). "
                         f"XGBoost: R2 {boosting.r2:.4f}, MAE {boosting.mae:.6f}, RMSE {boosting.rmse:.6f}. ")
    primary = results[(results.target == "engagement_rate") & (results.feature_set == "all")]
    base = primary[primary.model == "mean_baseline"].iloc[0]
    boosting = primary[primary.model == "gradient_boosting"].iloc[0]
    views = results[(results.target == "log_views") & (results.model == "gradient_boosting")].set_index("feature_set")
    relative = results[results.target == "rel_log_views"].r2.max()
    lines.extend([
        "\n## Conclusions\n",
        f"- Engagement: XGBoost MAE is {boosting.mae*100:.2f} percentage points versus "
        f"{base.mae*100:.2f} for predicting the training mean. This is an observed MAE "
        f"reduction of {(1-boosting.mae/base.mae)*100:.1f}% on this test.\n",
        f"- Absolute views: XGBoost R2 is {views.loc['all','r2']:.3f} with all inputs and "
        f"{views.loc['video_only','r2']:.3f} without explicit channel statistics.\n",
        f"- Relative performance: the largest observed R2 across compared models is {relative:.3f}. "
        "Interpret this as the measured metadata signal, without claiming that other data could not improve it.\n",
        "- Greater model complexity does not guarantee the best score in every target/feature combination. "
        "The table reports the outcome even when XGBoost loses. Ranking test scores here is descriptive; "
        "no model is tuned again based on this table.\n",
        "## Limitations\n",
        "The inherited dataset/protocol is preserved. Channel statistics were collected after publication; "
        "video ages vary, and shared preprocessing inspected the full dataset. Channels were selected "
        "from popular charts. Relative views use the channel's observed median. These are observational "
        "results, not causal claims or a strictly prospective publication-time validation. R2 is not "
        "classification accuracy; MAE is not an individual prediction interval.\n",
    ])
    (out / "conclusions.md").write_text("\n".join(lines), encoding="utf-8")
    print(results[["target", "feature_set", "model", "r2", "mae", "rmse"]].round(6).to_string(index=False))
    print(f"\nSaved: {out}\nExisting model metric cross-check maximum difference: {max_difference:.3g}")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=default_root())
    args = parser.parse_args()
    evaluate(args.root)
