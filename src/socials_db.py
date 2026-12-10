"""Instagram post metrics from the data science database (socials_analytics), looked up by post link."""

import logging
import re
from datetime import datetime

import psycopg2
import psycopg2.extras
import requests

from src import config

log = logging.getLogger(__name__)

# The shortcode in instagram.com/p/<code>/, /reel/<code>/, /tv/<code>/ (optionally with a username first).
_SHORTCODE = re.compile(r"instagram\.com/(?:[^/?#]+/)?(?:p|reels?|tv)/([A-Za-z0-9_-]+)", re.I)
_SQL_SHORTCODE = r"substring(permalink from '/(?:p|reels?|tv)/([A-Za-z0-9_-]+)')"

# Our own posts, plus posts by other accounts where ours is a collaborator (those have no reach).
_QUERY = f"""
    SELECT {_SQL_SHORTCODE} AS shortcode, likes, comments, saved, shares, reposts, reach, views,
           thumbnail_url_abs, fetched_at
    FROM socials_analytics.instagram_posts
    WHERE {_SQL_SHORTCODE} = ANY(%(codes)s)
    UNION ALL
    SELECT {_SQL_SHORTCODE}, likes, comments, saved, shares, reposts, NULL, views,
           thumbnail_url_abs, fetched_at
    FROM socials_analytics.instagram_collab_posts
    WHERE {_SQL_SHORTCODE} = ANY(%(codes)s)
"""


# Share links (instagram.com/share/<id>) hold no shortcode; Instagram redirects them to the post.
_SHARE_LINK = re.compile(r"instagram\.com/share/(?:[a-z]+/)?[A-Za-z0-9_-]+", re.I)
_resolved_share_links = {}


def _resolve_share_link(link):
    """Follow the redirect of a share link to the post URL (remembered, so each link is looked up once)."""
    if link not in _resolved_share_links:
        try:
            # A plain user agent gets the redirect; a browser one gets a login page instead.
            res = requests.get(link, allow_redirects=False, timeout=15, headers={"User-Agent": "curl/8.0"})
            _resolved_share_links[link] = res.headers.get("Location", "")
        except requests.RequestException:
            log.warning("Could not resolve Instagram share link %s", link)
            return ""
        if not _resolved_share_links[link]:
            log.warning("Instagram share link %s did not redirect to a post", link)
    return _resolved_share_links[link]


def shortcode(link):
    link = (link or "").strip()
    if _SHARE_LINK.search(link):
        link = _resolve_share_link(link)
    match = _SHORTCODE.search(link)
    return match.group(1) if match else None


def _run(query, params):
    conn = psycopg2.connect(**config.dsdb_login(), sslmode="require", connect_timeout=15)
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params)
            return cur.fetchall()
    finally:
        conn.close()


def fetch_post_metrics(links):
    """{shortcode: {views, reach, likes, ..., interactions, engagement_rate}} for the given post links."""
    codes = sorted({code for code in map(shortcode, links) if code})
    if not codes:
        return {}

    rows = _run(_QUERY, {"codes": codes})
    metrics = {}
    for row in sorted(rows, key=lambda r: r["fetched_at"] or datetime.min):  # newest wins
        counts = [row[k] for k in ("likes", "comments", "saved", "shares") if row[k] is not None]
        row["interactions"] = sum(counts) if counts else None
        row["engagement_rate"] = round(row["interactions"] / row["reach"], 4) if counts and row["reach"] else None
        metrics[row["shortcode"]] = row

    log.info("Database: found %d of %d posts", len(metrics), len(codes))
    return metrics


# --- Stories ---
# A story link is instagram.com/stories/<account>/<number>; the stories table stores that same link as permalink.
_STORY_NUMBER = re.compile(r"instagram\.com/stories/[^/?#\s]+/(\d+)", re.I)
_SQL_STORY_NUMBER = r"substring(permalink from '/stories/[^/]+/([0-9]+)')"
_STORY_QUERY = f"""
    SELECT {_SQL_STORY_NUMBER} AS story_number, views, reach, interactions, link_clicks,
           thumbnail_url_abs, timestamp_utc, fetched_at
    FROM socials_analytics.instagram_stories
    WHERE {_SQL_STORY_NUMBER} = ANY(%(numbers)s)
"""


def story_numbers(cell):
    """The story numbers in a cell, in order (a cell can hold several story links, one per line)."""
    return _STORY_NUMBER.findall(cell or "")


def fetch_story_metrics(numbers):
    """{story number: {views, reach, interactions, link_clicks, thumbnail_url_abs, timestamp_utc}}."""
    numbers = sorted(set(numbers))
    if not numbers:
        return {}
    metrics = {}
    for row in sorted(_run(_STORY_QUERY, {"numbers": numbers}), key=lambda r: r["fetched_at"] or datetime.min):
        metrics[row["story_number"]] = row  # newest wins
    log.info("Database: found %d of %d stories", len(metrics), len(numbers))
    return metrics
