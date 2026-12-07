"""Utilities for cleaning and searching a small fresher-focused job feed."""
import base64
import gzip
import json
import re
from datetime import date, datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "gurgaon": "Gurugram",
    "delhi": "New Delhi",
    "navi mumbai": "Mumbai",
}
TRACKING_PARAMS = {"fbclid", "gclid", "mc_cid", "mc_eid"}


def load(path="data/jobs.json"):
    """Load JSON data; also accept the text-safe compressed dataset bundle."""
    path = Path(path)
    if path.suffix == ".b64":
        encoded = path.read_text(encoding="ascii")
        raw = gzip.decompress(base64.b64decode(encoded))
        return json.loads(raw)
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def normalize_city(city):
    """Normalize city spelling, whitespace, and known aliases."""
    if city is None:
        return ""
    cleaned = " ".join(str(city).split())
    if not cleaned:
        return ""
    return CITY_ALIASES.get(cleaned.casefold(), cleaned.title())


def min_years(experience):
    """Return the lowest stated experience requirement; fresher/intern = 0."""
    if experience is None:
        return None
    text = str(experience).casefold()
    if "fresher" in text or "intern" in text:
        return 0
    numbers = re.findall(r"\d+", text)
    return int(numbers[0]) if numbers else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    years = min_years(job.get("experience"))
    return years is not None and years <= 1


def _canonical_url(url):
    """Remove common tracking parameters when a URL is used as a fallback key."""
    if not url:
        return ""
    parts = urlsplit(str(url).strip())
    query = [
        (key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not key.casefold().startswith("utm_") and key.casefold() not in TRACKING_PARAMS
    ]
    return urlunsplit((parts.scheme.casefold(), parts.netloc.casefold(), parts.path.rstrip("/"), urlencode(query), ""))


def _dedupe_value(value):
    return " ".join(str(value or "").split()).casefold()


def dedupe(jobs):
    """Remove duplicate posts by case-insensitive company, title, and city."""
    seen, output = set(), []
    for job in jobs:
        key = (
            _dedupe_value(job.get("company")),
            _dedupe_value(job.get("title")),
            _dedupe_value(normalize_city(job.get("city"))),
        )
        if not all(key):
            key = ("url", _canonical_url(job.get("url")))
        if key not in seen:
            seen.add(key)
            output.append(job)
    return output


def _posted_sort_value(job):
    """Parse the dataset's posted_on field, with sensible fallbacks."""
    raw = job.get("posted_on") or job.get("posted_at") or job.get("posted_date") or job.get("date")
    if not raw:
        return datetime.min
    if isinstance(raw, (int, float)):
        return datetime.fromtimestamp(raw)
    try:
        return datetime.combine(date.fromisoformat(str(raw)[:10]), datetime.min.time())
    except (TypeError, ValueError):
        try:
            return datetime.fromisoformat(str(raw).replace("Z", "+00:00")).replace(tzinfo=None)
        except (TypeError, ValueError):
            return datetime.min


def _clean_feed(jobs):
    return [dict(job, city=normalize_city(job.get("city"))) for job in dedupe(jobs)]


def fresher_feed(jobs):
    """Return deduplicated, city-normalized jobs suitable for freshers."""
    return [job for job in _clean_feed(jobs) if is_fresher(job)]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter jobs by city and title text, returning newest posts first."""
    results = _clean_feed(jobs)
    if fresher_only:
        results = [job for job in results if is_fresher(job)]
    if city:
        target_city = normalize_city(city).casefold()
        results = [job for job in results if job.get("city", "").casefold() == target_city]
    if role_contains:
        query = str(role_contains).strip().casefold()
        results = [job for job in results if query in str(job.get("title", "")).casefold()]
    return sorted(results, key=_posted_sort_value, reverse=True)
