"""Minimal EDA promised by the project README. No training or data rewriting.

python notebooks/eda.py
Plots use the training partition; split counts describe the full shared table.
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def main(root=None):
    root = Path(root) if root else Path(__file__).resolve().parents[1]
    df = pd.read_csv(root / "data/processed/dataset.csv")
    train = df[df.split == "train"].copy()
    out = root / "reports/eda"
    out.mkdir(parents=True, exist_ok=True)

    def save(name):
        plt.tight_layout()
        plt.savefig(out / name, dpi=110)
        plt.close()

    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, column in zip(axes, ["engagement_rate", "log_views", "rel_log_views"]):
        ax.hist(train[column], bins=60, color="#2a9d8f")
        ax.set(title=column, ylabel="Training videos")
    save("target_distributions.png")
    train.category.value_counts().sort_values().plot.barh(figsize=(9, 6), color="#264653")
    plt.xlabel("Training videos")
    save("categories.png")
    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    for ax, column in zip(axes, ["age_days", "log_duration", "log_channel_subscribers"]):
        ax.hexbin(train[column], train.engagement_rate, gridsize=35, mincnt=1, bins="log")
        ax.set(xlabel=column, ylabel="Engagement rate")
    save("engagement_relationships.png")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, column in zip(axes, ["publish_hour", "publish_weekday"]):
        (train.groupby(column).engagement_rate.mean()*100).plot.bar(ax=ax, color="#2a9d8f")
        ax.set(ylabel="Mean engagement (%)", title=column + " (UTC)")
    save("publishing_time.png")
    columns = ["engagement_rate", "log_views", "rel_log_views", "age_days", "log_duration",
               "title_length", "tags_count", "log_channel_subscribers", "log_channel_avg_views"]
    corr = train[columns].corr()
    fig, ax = plt.subplots(figsize=(9, 7))
    im = ax.imshow(corr, vmin=-1, vmax=1, cmap="coolwarm")
    ax.set_xticks(range(len(columns)), columns, rotation=60, ha="right")
    ax.set_yticks(range(len(columns)), columns)
    fig.colorbar(im, ax=ax, label="Pearson correlation (training rows)")
    save("correlations.png")
    counts = df.groupby("split").agg(videos=("video_id", "size"), channels=("channel_id", "nunique"))
    counts.to_csv(out / "split_counts.csv")
    (out / "category_counts.csv").write_text(train.category.value_counts().to_csv(), encoding="utf-8")
    text = ("# Exploratory data analysis\n\n"
            "Training rows are used for plots; this script does not alter the dataset or fit models.\n\n"
            f"- Full dataset: {len(df):,} videos, {df.channel_id.nunique()} channels.\n"
            f"- Training: {len(train):,} videos. Mean engagement: {train.engagement_rate.mean()*100:.2f}%.\n"
            f"- Largest training category: {train.category.value_counts().index[0]}. Category sizes differ substantially.\n"
            f"- Training video ages span {train.age_days.min()}–{train.age_days.max()} days.\n"
            "- Inspect target_distributions.png for target skew and the effect of the log-view scale.\n"
            "- engagement_relationships.png shows observational relationships with age, duration and channel size.\n"
            "- publishing_time.png describes UTC averages; differences are not causal effects.\n"
            "- correlations.png includes targets for description; targets are not model inputs.\n"
            "- The sample comes from popular-channel charts, so it does not represent all YouTube creators.\n")
    (out / "report.md").write_text(text, encoding="utf-8")
    print(counts.to_string())
    print(f"Saved EDA: {out}")


if __name__ == "__main__":
    main()
