"""Build data/channels.csv by sampling YouTube's "most popular" charts across regions and categories,
then dropping channels that mostly post Shorts.

Usage:  python -m data.discover_channels [--target 400] [--pages 3] [--regions US GB ...]
                                        [--min-long-videos 5] [--min-video-ratio 1.35] [--no-filter]
Cost: ~1 quota unit per chart page + 1 unit per 25 candidate channels for the Shorts filter.
"""
import argparse
import csv
import random

from data.yt_api import ROOT, ApiError, QuotaExceeded, api_get, units_used

CATEGORIES = {
    "1": "Film & Animation", "2": "Autos & Vehicles", "10": "Music", "15": "Pets & Animals",
    "17": "Sports", "19": "Travel & Events", "20": "Gaming", "22": "People & Blogs",
    "23": "Comedy", "24": "Entertainment", "25": "News & Politics", "26": "Howto & Style",
    "27": "Education", "28": "Science & Technology",
}
# English-speaking regions by default, so title features are comparable across videos.
DEFAULT_REGIONS = ["US", "GB", "CA", "AU", "IE", "NZ", "IN", "ZA"]


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def video_type_counts(channel_ids):
    """channel_id -> [long_form_count, shorts_count], read from the auto-generated playlists
    UULF<id> (long-form videos) and UUSH<id> (Shorts). A missing playlist counts as 0."""
    stats = {c: [0, 0] for c in channel_ids}
    for batch in chunks([c for c in channel_ids if c.startswith("UC")], 25):
        pl_ids = ",".join(["UULF" + c[2:] for c in batch] + ["UUSH" + c[2:] for c in batch])
        try:
            data = api_get("playlists", part="contentDetails", id=pl_ids, maxResults=50)
        except ApiError:
            data = api_get("playlists", part="contentDetails", id=pl_ids)
        for it in data.get("items", []):
            pid, n = it["id"], int(it["contentDetails"]["itemCount"])
            cid = "UC" + pid[4:]
            if cid in stats:
                stats[cid][0 if pid.startswith("UULF") else 1] = n
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=400, help="how many channels to keep")
    ap.add_argument("--pages", type=int, default=3, help="pages (50 videos each) per region/category")
    ap.add_argument("--regions", nargs="+", default=DEFAULT_REGIONS)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--min-long-videos", type=int, default=5,
                    help="drop channels with fewer long-form videos than this")
    ap.add_argument("--min-video-ratio", type=float, default=1.35,
                    help="keep channels with at least this many times more long-form videos than "
                         "Shorts (1.35 = 35%% more)")
    ap.add_argument("--no-filter", action="store_true", help="skip the Shorts filter")
    ap.add_argument("--out", default=str(ROOT / "data" / "channels.csv"))
    args = ap.parse_args()

    found = {cat: {} for cat in CATEGORIES}  # category -> {channel_id: (title, region)}
    try:
        for region in args.regions:
            for cat in CATEGORIES:
                token = None
                for _ in range(args.pages):
                    params = dict(part="snippet", chart="mostPopular", regionCode=region,
                                  videoCategoryId=cat, maxResults=50)
                    if token:
                        params["pageToken"] = token
                    try:
                        data = api_get("videos", **params)
                    except ApiError:
                        break  # this chart does not exist for this region/category
                    for item in data.get("items", []):
                        sn = item["snippet"]
                        found[cat].setdefault(sn["channelId"], (sn["channelTitle"], region))
                    token = data.get("nextPageToken")
                    if not token:
                        break
            print(f"{region}: {sum(len(v) for v in found.values())} candidate channels so far")
    except QuotaExceeded:
        print("Quota exhausted - continuing with what was found so far.")

    # Shorts filter: keep channels with enough long-form videos and not mostly Shorts.
    all_ids = sorted({c for chans in found.values() for c in chans})
    stats = {c: [None, None] for c in all_ids}
    if not args.no_filter and all_ids:
        stats = video_type_counts(all_ids)
        with_data = sum(1 for lf, sh in stats.values() if lf + sh > 0)
        if with_data < 0.1 * len(all_ids):
            raise SystemExit(f"Only {with_data}/{len(all_ids)} channels returned playlist counts, so the "
                             "Shorts filter cannot be trusted. Re-run with --no-filter.")
        before = len(all_ids)
        keep = {c for c, (lf, sh) in stats.items()
                if lf >= args.min_long_videos and lf >= args.min_video_ratio * sh}
        for cat in found:
            found[cat] = {c: v for c, v in found[cat].items() if c in keep}
        print(f"Shorts filter: kept {len(keep)} of {before} candidate channels "
              f"(>= {args.min_long_videos} long-form videos, long-form >= {args.min_video_ratio}x Shorts)")

    # Round-robin across categories so no niche dominates.
    rng = random.Random(args.seed)
    pools = {}
    for cat, chans in found.items():
        items = list(chans.items())
        rng.shuffle(items)
        pools[cat] = items
    chosen, seen = [], set()
    while len(chosen) < args.target and any(pools.values()):
        for cat in CATEGORIES:
            if pools[cat]:
                cid, (title, region) = pools[cat].pop()
                if cid not in seen:
                    seen.add(cid)
                    chosen.append((cid, title, CATEGORIES[cat], region, *stats[cid]))
            if len(chosen) >= args.target:
                break
    if len(chosen) < args.target:
        print(f"Only {len(chosen)} channels passed the filter (target was {args.target}). "
              "Add regions, raise --pages, or loosen --min-long-videos / --min-video-ratio.")

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["channel_id", "channel_title", "found_category", "found_region",
                    "long_form_count", "shorts_count"])
        w.writerows(chosen)
    print(f"Wrote {len(chosen)} channels to {args.out} (quota units used: {units_used()})")


if __name__ == "__main__":
    main()