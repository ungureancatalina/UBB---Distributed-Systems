# data/: how the dataset was built

Everything in this folder is about **getting from YouTube to a clean table the models can use**.
Run all commands from the **repository root** (`DataMining/`), with the virtual environment active.

```
data/
├── yt_api.py             tiny YouTube Data API v3 client (retries, quota counter, reads the key from .env)
├── discover_channels.py  step 1: find channels                -> data/channels.csv
├── collect_data.py       step 2: download their videos        -> data/raw/videos_raw.csv
├── preprocess.py         step 3: clean + build features       -> data/processed/*.csv, reports/preprocessing_report.txt
├── channels.csv          the 800 channels we collected (committed)
├── raw/                  raw API output (NOT committed; large, only needed to rebuild)
└── processed/            dataset.csv + dataset_model.csv (committed: the shared dataset for all models)
```

## Step 1: choose channels (`discover_channels.py`)
```bash
python -m data.discover_channels --target 800
```
- Samples YouTube's **"most popular" charts** for 14 video categories in 8 English-speaking regions
  (US, GB, CA, AU, IE, NZ, IN, ZA) and collects the channels that appear.
- **Shorts filter:** for every candidate we read two auto-generated playlists, `UULF<id>` (long-form videos)
  and `UUSH<id>` (Shorts), and keep the channel only if it has **at least 1.35x more long-form videos than Shorts**.
- Channels are picked round-robin across categories so that no niche dominates.
- Output: `data/channels.csv` (id, title, category and region where it was found, long-form and Shorts counts).

## Step 2: download videos (`collect_data.py`)
```bash
python -m data.collect_data                # needs YOUTUBE_API_KEY in .env
```
- For each channel it lists the uploads from the `UULF` playlist (long-form only), keeps videos **between 30 days
  and ~3 years old** (so views have settled, and the data is still recent), at most **250 newest per channel**.
- `videos.list` (batches of 50) returns statistics, duration, category, tags, captions, description, topics.
- `channels.list` returns subscribers, video count and total views of the channel **at collection time**.
- **Resumable:** finished channels are written to `data/raw/done_channels.txt`; if the daily quota (10,000 units,
  resets at midnight Pacific) runs out, run it again the next day and it continues where it stopped.
- The API is free; this whole dataset costs a few days of the free quota.
- Output: `data/raw/videos_raw.csv` (141,166 rows).

## Step 3: clean and build features (`preprocess.py`)
```bash
python -m data.preprocess
```
Rows removed (see `reports/preprocessing_report.txt` for the exact counts):

| Rule | Why |
|---|---|
| default language not English (empty is kept) | title features only make sense in one language |
| title mostly non-Latin script | same |
| duration < 60 s | Shorts that slipped through |
| views < 1000 | engagement rate is too noisy on tiny denominators |
| likes hidden | engagement cannot be computed |

Result: **123,510 videos from 719 channels**, age 30–1094 days.

Two files are produced:
- `dataset.csv`: readable columns **plus** raw outcomes (views, likes, comments). For EDA only.
- `dataset_model.csv`: numeric and one-hot encoded, **no raw outcomes**. This is what every model must use.

### Targets (columns in `dataset_model.csv`)
| Column | Meaning |
|---|---|
| `engagement_rate` (primary) | (likes + comments) / views, capped at the 99.9th percentile |
| `log_views` | log(1 + views): mostly reflects channel size |
| `rel_log_views` | `log_views` minus the channel's average: "better or worse than usual for this channel" |

### Features (54)
- **Video:** `age_days`, `log_duration`, `tags_count`, `has_captions`, description (`log_description_length`, `has_link`, `hashtags_in_description`), `comments_disabled`
- **Timing (UTC):** `publish_hour`, `publish_weekday`, `publish_month`, `is_weekend`
- **Title:** length, word count, number / question / exclamation / emoji / brackets, uppercase ratio, hashtags
- **Topic & category:** one-hot YouTube category (`cat_*`), top Wikipedia topics (`topic_*`), `n_topics`
- **Channel:** `log_channel_subscribers`, `log_channel_video_count`, `log_channel_avg_views`, `channel_shorts_share`

Columns not used as inputs: `video_id`, `channel_id`, `split`, `split_random`, and the three targets.
`likes`, `comments` and `views` are never inputs (they are the outcomes: that would be data leakage).

### Train / test split: by channel
`split` assigns **whole channels** to train (575 channels, 98,340 rows) or test (144 channels, 25,170 rows), seed 42.
This matters: videos of the same channel resemble each other, so a random split lets the model "recognize" the channel
and inflates the scores. `split_random` (plain random 80/20) exists only to show that difference.
**All four models must use `split`, so the results are comparable.**

## Known limitations (say them in the presentation)
- Channel statistics (subscribers, video count, average views) are measured **when we collected**, not when each video
  was published, so they are partly "from the future" for old videos.
- Channels come from "most popular" charts: the sample is skewed toward **successful, large channels**
  (median ~1M subscribers). Results do not necessarily apply to small creators.
- Only the 250 newest eligible videos per channel; `age_days` partly reflects how often a channel posts.
- `publish_hour` is in UTC, not the viewer's local time.
- `default_language` is set by the creator and is sometimes empty, so a few non-English videos remain.
