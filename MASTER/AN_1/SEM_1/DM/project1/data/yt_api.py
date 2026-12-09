"""Minimal YouTube Data API v3 client (standard library only) with quota counting."""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

BASE_URL = "https://www.googleapis.com/youtube/v3/"
QUOTA_REASONS = {"quotaExceeded", "dailyLimitExceeded"}


class QuotaExceeded(Exception):
    """The daily API quota is used up."""


class ApiError(Exception):
    def __init__(self, status, reason):
        super().__init__(f"HTTP {status}: {reason}")
        self.status = status
        self.reason = reason


_units_used = 0


def units_used():
    return _units_used


def api_get(endpoint, **params):
    global _units_used
    key = os.getenv("YOUTUBE_API_KEY")
    if not key:
        raise SystemExit("YOUTUBE_API_KEY not found. Put it in the .env file in the repo root.")
    url = BASE_URL + endpoint + "?" + urllib.parse.urlencode({**params, "key": key})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                _units_used += 1
                return json.load(resp)
        except urllib.error.HTTPError as e:
            try:
                reason = json.loads(e.read())["error"]["errors"][0]["reason"]
            except Exception:
                reason = "unknown"
            if reason in QUOTA_REASONS:
                raise QuotaExceeded(reason)
            if e.code >= 500 or reason == "rateLimitExceeded":
                time.sleep(2 ** attempt)
                continue
            raise ApiError(e.code, reason)
        except (urllib.error.URLError, TimeoutError):
            time.sleep(2 ** attempt)
    raise ApiError(0, "network failure after retries")
