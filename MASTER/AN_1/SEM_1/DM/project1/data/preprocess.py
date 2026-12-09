"""Clean the raw YouTube data and build the modeling datasets.

Reads   data/raw/videos_raw.csv        (and data/channels.csv for each channel's Shorts share)
Writes  data/processed/dataset.csv        readable columns + raw outcomes (views/likes/comments), for EDA
        data/processed/dataset_model.csv  numeric, one-hot encoded, NO raw outcomes: ready for the models
        reports/preprocessing_report.txt  how many rows every cleaning step removed

dataset_model.csv layout
  id columns : video_id, channel_id, split, split_random   (values "train" / "test")
  targets    : engagement_rate, log_views, rel_log_views
  features   : every other column  ->  X = df.drop(columns=ID_COLS + TARGET_COLS)

Everybody must use the SAME dataset_model.csv (share the file once collection is finished), so the
four models are compared on exactly the same train/test rows.
  split         : by CHANNEL. A channel is entirely in train or entirely in test, so models are tested
                  on channels they have never seen. Use this for all headline results, and
                  GroupKFold(groups=channel_id) for cross-validation on the training rows.
  split_random  : random videos. The same channel appears on both sides, so models can recognise the
                  channel and results look much better ("known channels"). Use it only to show how
                  much a careless split inflates the scores.

Usage:  python -m data.preprocess [--min-views 1000] [--min-duration 60] [--keep-all-languages]
                                 [--test-size 0.2] [--seed 42]
"""
import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

CATEGORY_NAMES = {
    1: "Film & Animation", 2: "Autos & Vehicles", 10: "Music", 15: "Pets & Animals", 17: "Sports",
    19: "Travel & Events", 20: "Gaming", 22: "People & Blogs", 23: "Comedy", 24: "Entertainment",
    25: "News & Politics", 26: "Howto & Style", 27: "Education", 28: "Science & Technology",
}
ID_COLS = ["video_id", "channel_id", "split", "split_random"]
TARGET_COLS = ["engagement_rate", "log_views", "rel_log_views"]

EMOJI_RE = "[\U0001F300-\U0001FAFF☀-➿]"
HASHTAG_RE = r"(?<!\w)#\w+"
LETTER_RE = r"[^\W\d_]"
LATIN_RE = "[A-Za-zÀ-ɏḀ-ỿ]"


def slug(text):
    return re.sub(r"[^0-9a-zA-Z]+", "_", str(text)).strip("_").lower()


def _count(series, pattern):
    """Matches per title, using Python's own `re`.

    Not pandas' `.str.count`: when pyarrow is installed pandas switches to a different regex engine
    whose \\w only knows ASCII, which silently changes these features (and breaks the non-Latin filter).
    """
    rx = re.compile(pattern)
    return series.map(lambda s: len(rx.findall(s)))


def _has(series, pattern):
    rx = re.compile(pattern)
    return series.map(lambda s: int(rx.search(s) is not None))


def add_title_features(df):
    t = df["title"].fillna("").astype(str)
    letters = _count(t, LETTER_RE).replace(0, np.nan)
    df["title_length"] = t.map(len)
    df["title_word_count"] = t.map(lambda s: len(s.split()))
    df["title_has_number"] = _has(t, r"\d")
    df["title_has_question"] = _has(t, r"\?")
    df["title_has_exclamation"] = _has(t, "!")
    df["title_uppercase_ratio"] = (_count(t, r"[A-Z]") / letters).fillna(0)
    df["title_has_emoji"] = _has(t, EMOJI_RE)
    df["title_has_brackets"] = _has(t, r"[\(\[\{]")
    df["hashtags_in_title"] = _count(t, HASHTAG_RE)
    df["title_nonlatin_ratio"] = ((letters - _count(t, LATIN_RE)) / letters).clip(lower=0).fillna(0)
    return df


def assign_split(df, mode, test_size, seed):
    rng = np.random.RandomState(seed)
    if mode == "channel":
        channels = np.array(sorted(df["channel_id"].unique()))
        rng.shuffle(channels)
        test_channels = set(channels[:max(1, int(round(len(channels) * test_size)))])
        is_test = df["channel_id"].isin(test_channels).to_numpy()
    else:
        is_test = rng.rand(len(df)) < test_size
    return np.where(is_test, "test", "train")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(ROOT), help="repo root (default: parent of data/)")
    ap.add_argument("--min-views", type=int, default=1000,
                    help="drop videos with fewer views (engagement rate is too noisy)")
    ap.add_argument("--min-duration", type=int, default=60, help="drop videos shorter than this (seconds)")
    ap.add_argument("--keep-all-languages", action="store_true",
                    help="do not drop videos whose default_language is not English")
    ap.add_argument("--test-size", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--top-topics", type=int, default=15, help="how many topic dummy columns to create")
    args = ap.parse_args()

    root = Path(args.root)
    raw_path, channels_path = root / "data" / "raw" / "videos_raw.csv", root / "data" / "channels.csv"
    out_dir, report_path = root / "data" / "processed", root / "reports" / "preprocessing_report.txt"
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(raw_path)
    for c in ["views", "likes", "comments", "channel_subscribers", "channel_video_count",
              "channel_total_views", "duration_sec"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    funnel = [("raw rows", None, len(df))]

    def keep(label, mask):
        nonlocal df
        before = len(df)
        df = df[mask].copy()
        funnel.append((label, before - len(df), len(df)))

    # ---- features that the filters need -------------------------------------------------------
    df = add_title_features(df)

    # ---- cleaning ------------------------------------------------------------------------------
    keep("duplicate video_id", ~df["video_id"].duplicated())
    if not args.keep_all_languages:
        lang = df["default_language"].fillna("").astype(str).str.lower()
        keep("default_language is not English (empty language is kept)", (lang == "") | lang.str.startswith("en"))
    keep("title mostly in a non-Latin script (>50% of letters)", df["title_nonlatin_ratio"] <= 0.5)
    keep(f"duration < {args.min_duration}s", df["duration_sec"] >= args.min_duration)
    keep(f"views < {args.min_views}", df["views"] >= args.min_views)
    keep("likes hidden (engagement cannot be computed)", df["likes"].notna())
    keep("channel subscriber count hidden", df["channel_subscribers"].notna())
    keep("likes + comments > views (data anomaly)",
         (df["likes"] + df["comments"].fillna(0)) <= df["views"])
    if df.empty:
        raise SystemExit("No rows left after cleaning - check the thresholds.")

    # ---- time features ---------------------------------------------------------------------------
    published = pd.to_datetime(df["published_at"], utc=True, format="ISO8601")
    collected = pd.to_datetime(df["collected_at"], utc=True, format="ISO8601")
    df["age_days"] = (collected - published).dt.days
    df["publish_hour"] = published.dt.hour          # UTC, not the audience's local time
    df["publish_weekday"] = published.dt.weekday    # 0 = Monday
    df["publish_month"] = published.dt.month
    df["is_weekend"] = (df["publish_weekday"] >= 5).astype(int)

    # ---- video features --------------------------------------------------------------------------
    df["log_duration"] = np.log1p(df["duration_sec"])
    df["log_description_length"] = np.log1p(df["description_length"])
    df["made_for_kids"] = df["made_for_kids"].fillna(0).astype(int)
    df["comments_disabled"] = df["comments"].isna().astype(int)
    df["category"] = df["category_id"].map(lambda c: CATEGORY_NAMES.get(int(c), f"Category {int(c)}")
                                           if pd.notna(c) else "Unknown")
    df["topic_categories"] = df["topic_categories"].fillna("")

    # ---- channel features (known before a new video is published) -------------------------------
    df["log_channel_subscribers"] = np.log1p(df["channel_subscribers"])
    df["log_channel_video_count"] = np.log1p(df["channel_video_count"].fillna(df["channel_video_count"].median()))
    avg_views = (df["channel_total_views"] / df["channel_video_count"].clip(lower=1))
    df["log_channel_avg_views"] = np.log1p(avg_views.fillna(avg_views.median()))
    if channels_path.exists():
        ch = pd.read_csv(channels_path)
        if {"long_form_count", "shorts_count"} <= set(ch.columns):
            total = (ch["long_form_count"] + ch["shorts_count"]).replace(0, np.nan)
            ch["channel_shorts_share"] = ch["shorts_count"] / total
            df = df.merge(ch[["channel_id", "channel_shorts_share"]].drop_duplicates("channel_id"),
                          on="channel_id", how="left")
            if df["channel_shorts_share"].notna().any():
                df["channel_shorts_share"] = df["channel_shorts_share"].fillna(df["channel_shorts_share"].median())
            else:
                df = df.drop(columns="channel_shorts_share")

    # ---- targets -----------------------------------------------------------------------------------
    df["engagement_rate"] = (df["likes"] + df["comments"].fillna(0)) / df["views"]
    cap = float(df["engagement_rate"].quantile(0.999))
    n_capped = int((df["engagement_rate"] > cap).sum())
    df["engagement_rate"] = df["engagement_rate"].clip(upper=cap)
    df["log_views"] = np.log1p(df["views"])
    # performance relative to the channel's typical video (removes the "big channel" effect)
    df["rel_log_views"] = df["log_views"] - df.groupby("channel_id")["log_views"].transform("median")

    df["split"] = assign_split(df, "channel", args.test_size, args.seed)
    df["split_random"] = assign_split(df, "random", args.test_size, args.seed)

    # ---- model matrix ------------------------------------------------------------------------------
    numeric = ["age_days", "publish_hour", "publish_weekday", "publish_month", "is_weekend",
               "log_duration", "tags_count", "has_captions", "made_for_kids", "log_description_length",
               "has_link", "hashtags_in_description", "comments_disabled",
               "title_length", "title_word_count", "title_has_number", "title_has_question",
               "title_has_exclamation", "title_uppercase_ratio", "title_has_emoji", "title_has_brackets",
               "hashtags_in_title", "log_channel_subscribers", "log_channel_video_count",
               "log_channel_avg_views"]
    if "channel_shorts_share" in df.columns:
        numeric.append("channel_shorts_share")
    X = df[numeric].copy()

    topic_sets = df["topic_categories"].apply(lambda s: {x for x in s.split("|") if x})
    X["n_topics"] = topic_sets.apply(len)
    freq = pd.Series([t for s in topic_sets for t in s]).value_counts()
    for topic in freq[freq >= 0.01 * len(df)].head(args.top_topics).index:
        X["topic_" + slug(topic)] = topic_sets.apply(lambda s, t=topic: int(t in s))
    X = X.join(pd.get_dummies(df["category"], prefix="cat", dtype=int).rename(columns=lambda c: slug(c)))

    dropped = []
    for c in list(X.columns):
        counts = X[c].value_counts()
        if len(counts) == 1 or (set(X[c].unique()) <= {0, 1} and counts.min() < 0.005 * len(X)):
            dropped.append(c)
    X = X.drop(columns=dropped)

    model = pd.concat([df[ID_COLS + TARGET_COLS], X], axis=1)
    readable = df.drop(columns=["title_nonlatin_ratio"]).copy()
    readable.to_csv(out_dir / "dataset.csv", index=False)
    model.to_csv(out_dir / "dataset_model.csv", index=False)

    # ---- report ---------------------------------------------------------------------------------------
    train, test = df[df["split"] == "train"], df[df["split"] == "test"]
    lines = ["PREPROCESSING REPORT", "", "Cleaning steps (rows removed -> rows left)"]
    for label, removed, left in funnel:
        lines.append(f"  {label:<62}" + (f"-{removed:<7}" if removed is not None else " " * 8) + f"-> {left}")
    lines += [
        "",
        f"Final: {len(df)} videos from {df['channel_id'].nunique()} channels, "
        f"age {df['age_days'].min()}-{df['age_days'].max()} days",
        f"split (by channel, seed {args.seed}): train {len(train)} rows / {train['channel_id'].nunique()} channels, "
        f"test {len(test)} rows / {test['channel_id'].nunique()} channels ({len(test) / len(df):.1%} of rows)",
        f"split_random: train {(df['split_random'] == 'train').sum()} rows, test {(df['split_random'] == 'test').sum()} rows",
        f"engagement_rate capped at the 99.9th percentile ({cap:.4f}); {n_capped} rows affected",
        f"Features dropped for (almost) no variation: {', '.join(dropped) if dropped else 'none'}",
        f"Model features: {X.shape[1]}",
        "",
        "Targets (after cleaning)",
        df[TARGET_COLS].describe().round(4).to_string(),
        "",
        "Caveats: publish_hour is UTC; channels come from 'most popular' charts (skewed to successful channels);",
        "default_language is creator-set and sometimes empty, so a few non-English videos can remain.",
    ]
    text = "\n".join(lines)
    report_path.write_text(text + "\n", encoding="utf-8")
    print(text)
    print(f"\nWrote {out_dir / 'dataset.csv'}\n      {out_dir / 'dataset_model.csv'}\n      {report_path}")


if __name__ == "__main__":
    main()
