"""Collect video-level data for every channel in data/channels.csv.

Only long-form videos published between --min-age-days and --max-age-days ago are kept.
Resumable: finished channels are listed in data/raw/done_channels.txt and skipped on the next run.
Usage:  python -m data.collect_data [--max-per-channel 250] [--min-age-days 30] [--max-age-days 1095]
"""
import argparse
import csv
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from data.yt_api import ROOT, ApiError, QuotaExceeded, api_get, units_used

FIELDS = [
    "video_id", "channel_id", "channel_title", "title", "published_at", "category_id",
    "default_language", "duration_sec", "tags_count",
    "has_captions", "made_for_kids", "description_length", "has_link",
    "hashtags_in_description", "topic_categories",
    "views", "likes", "comments",
    "channel_subscribers", "channel_video_count", "channel_total_views", "collected_at",
]
DURATION_RE = re.compile(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$")
URL_RE = re.compile(r"https?://\S+", re.I)
LINK_RE = re.compile(r"https?://|www\.", re.I)
HASHTAG_RE = re.compile(r"(?<!\w)#\w+")


def parse_duration(s):
    m = DURATION_RE.match(s or "")
    if not m:
        return None
    d, h, mi, sec = (int(x) if x else 0 for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + sec


def parse_time(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def topic_names(video):
    """Wikipedia topic URLs -> 'Music|Pop_music' (empty when YouTube gives none)."""
    urls = video.get("topicDetails", {}).get("topicCategories", [])
    return "|".join(u.rstrip("/").rsplit("/", 1)[-1] for u in urls)


def description_features(desc):
    no_urls = URL_RE.sub("", desc)
    return {
        "description_length": len(desc),
        "has_link": int(bool(LINK_RE.search(desc))),
        "hashtags_in_description": len(HASHTAG_RE.findall(no_urls)),
    }


def fetch_channels(ids):
    out = {}
    for batch in chunks(ids, 50):
        data = api_get("channels", part="snippet,statistics,contentDetails",
                       id=",".join(batch), maxResults=50)
        for item in data.get("items", []):
            st = item.get("statistics", {})
            out[item["id"]] = {
                "title": item["snippet"]["title"],
                "uploads": item["contentDetails"]["relatedPlaylists"]["uploads"],
                "subs": "" if st.get("hiddenSubscriberCount") else st.get("subscriberCount", ""),
                "video_count": st.get("videoCount", ""),
                "total_views": st.get("viewCount", ""),
            }
    return out


def list_video_ids(playlist_id, newest, oldest, max_n):
    """Newest-first walk of a playlist, keeping videos published between `oldest` and `newest`."""
    ids, token, pages, finished = [], None, 0, False
    while len(ids) < max_n and pages < 20 and not finished:
        params = dict(part="contentDetails", playlistId=playlist_id, maxResults=50)
        if token:
            params["pageToken"] = token
        data = api_get("playlistItems", **params)
        pages += 1
        for it in data.get("items", []):
            pub = it["contentDetails"].get("videoPublishedAt")
            if not pub:
                continue
            t = parse_time(pub)
            if t > newest:
                continue          # too recent, keep walking
            if t < oldest:
                finished = True   # older than the window; the rest is older still
                break
            ids.append(it["contentDetails"]["videoId"])
        token = data.get("nextPageToken")
        if not token:
            break
    return ids[:max_n]


def fetch_videos(ids, channel_id, ch, collected_at):
    rows = []
    for batch in chunks(ids, 50):
        data = api_get("videos", part="snippet,contentDetails,statistics,status,topicDetails",
                       id=",".join(batch))
        for v in data.get("items", []):
            sn, st, cd = v["snippet"], v.get("statistics", {}), v["contentDetails"]
            dur = parse_duration(cd.get("duration"))
            if sn.get("liveBroadcastContent", "none") != "none" or not dur:
                continue  # skip live streams / premieres
            kids = v.get("status", {}).get("madeForKids")
            row = {
                "video_id": v["id"],
                "channel_id": channel_id,
                "channel_title": ch["title"],
                "title": sn.get("title", ""),
                "published_at": sn["publishedAt"],
                "category_id": sn.get("categoryId", ""),
                "default_language": sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "",
                "duration_sec": dur,
                "tags_count": len(sn.get("tags", [])),
                "has_captions": int(cd.get("caption") == "true"),
                "made_for_kids": "" if kids is None else int(bool(kids)),
                "topic_categories": topic_names(v),
                "views": st.get("viewCount", ""),
                "likes": st.get("likeCount", ""),        # empty = hidden
                "comments": st.get("commentCount", ""),  # empty = comments disabled
                "channel_subscribers": ch["subs"],
                "channel_video_count": ch["video_count"],
                "channel_total_views": ch["total_views"],
                "collected_at": collected_at,
            }
            row.update(description_features(sn.get("description", "")))
            rows.append(row)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channels", default=str(ROOT / "data" / "channels.csv"))
    ap.add_argument("--out", default=str(ROOT / "data" / "raw" / "videos_raw.csv"))
    ap.add_argument("--max-per-channel", type=int, default=250)
    ap.add_argument("--min-age-days", type=int, default=30)
    ap.add_argument("--max-age-days", type=int, default=1095, help="default ~3 years")
    ap.add_argument("--include-shorts", action="store_true",
                    help="use the full uploads playlist (Shorts included) instead of long-form only")
    ap.add_argument("--max-rows", type=int, default=0,
                    help="stop once the output file has this many rows (0 = no limit)")
    ap.add_argument("--quota-limit", type=int, default=9000, help="stop after this many units")
    args = ap.parse_args()

    out_path = Path(args.out)
    done_path = out_path.with_name("done_channels.txt")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not out_path.exists()

    # Never mix old and new column layouts, or resume with a stale "done" list.
    if new_file and done_path.exists():
        raise SystemExit(f"{done_path} exists but {out_path} does not. Delete done_channels.txt to start fresh.")
    if not new_file:
        with open(out_path, newline="", encoding="utf-8") as f:
            header = next(csv.reader(f), [])
        if header != FIELDS:
            raise SystemExit(f"{out_path} has different columns than this script produces. "
                             "Move it away (and delete done_channels.txt) before collecting again.")

    with open(args.channels, newline="", encoding="utf-8") as f:
        channel_ids = list(dict.fromkeys(r["channel_id"] for r in csv.DictReader(f)))
    done = set(done_path.read_text().split()) if done_path.exists() else set()
    pending = [c for c in channel_ids if c not in done]
    print(f"{len(channel_ids)} channels total, {len(done)} already done, {len(pending)} to go")
    total_rows = 0
    if not new_file:
        with open(out_path, newline="", encoding="utf-8") as f:
            total_rows = sum(1 for _ in csv.reader(f)) - 1

    now = datetime.now(timezone.utc)
    newest = now - timedelta(days=args.min_age_days)
    oldest = now - timedelta(days=args.max_age_days)
    print(f"Keeping videos published between {oldest:%Y-%m-%d} and {newest:%Y-%m-%d}")
    collected_at = now.isoformat(timespec="seconds")

    try:
        info = fetch_channels(pending)
    except QuotaExceeded:
        raise SystemExit("Quota already exhausted. Try again after it resets (midnight Pacific time).")

    stopped_early = False
    with open(out_path, "a", newline="", encoding="utf-8") as f, open(done_path, "a") as df:
        writer = csv.DictWriter(f, FIELDS)
        if new_file:
            writer.writeheader()
        for i, cid in enumerate(pending, 1):
            if args.max_rows and total_rows >= args.max_rows:
                print(f"Reached {total_rows} rows (--max-rows {args.max_rows}).")
                break
            if units_used() + 30 > args.quota_limit:
                print(f"Reached the quota limit ({args.quota_limit} units). Run again later to resume.")
                stopped_early = True
                break
            if cid not in info:
                df.write(cid + "\n")  # channel deleted / not found
                continue
            ch = info[cid]
            # "UULF<id>" = the channel's long-form videos only (no Shorts, no live streams).
            # Unofficial but widely used playlist id; "UU<id>" is the full uploads playlist.
            if args.include_shorts or not cid.startswith("UC"):
                playlist = ch["uploads"]
            else:
                playlist = "UULF" + cid[2:]
            try:
                ids = list_video_ids(playlist, newest, oldest, args.max_per_channel)
                rows = fetch_videos(ids, cid, ch, collected_at)
            except QuotaExceeded:
                print("Daily quota exhausted. Run again after it resets to resume.")
                stopped_early = True
                break
            except ApiError as e:
                if e.reason == "playlistNotFound":
                    # no long-form videos on this channel (its UULF playlist does not exist)
                    print(f"  {ch['title']}: no long-form videos, skipped for good")
                    df.write(cid + "\n")
                    df.flush()
                else:
                    print(f"  skipped {ch['title']}: {e}")
                continue
            writer.writerows(rows)
            total_rows += len(rows)
            f.flush()
            df.write(cid + "\n")
            df.flush()
            print(f"[{i}/{len(pending)}] {ch['title']}: {len(rows)} videos (units used: {units_used()})")

    with open(out_path, newline="", encoding="utf-8") as f:
        total = sum(1 for _ in csv.reader(f)) - 1
    print(f"Done{' (partial)' if stopped_early else ''}. {total} rows in {out_path}")


if __name__ == "__main__":
    main()