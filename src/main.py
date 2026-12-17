"""Copy monday.com boards into Google Sheet tabs, optionally with Instagram metrics from our database.

Each sync reads the board and rewrites its tab, so new items appear, changes come through and deleted
items disappear. In loop mode a tab is only written when something changed. The boards are listed in
config.SYNCS.
"""

import hashlib
import json
import logging
import time
from datetime import datetime

from src import config
from src.monday_client import cell_value, fetch_board, updates_text
from src.sheets_writer import write_tab
from src.socials_db import fetch_post_metrics, fetch_story_metrics, shortcode, story_numbers

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("azure").setLevel(logging.WARNING)
log = logging.getLogger("monday-to-sheets")


def build_table(sync, board):
    """Header and rows: the sync's monday columns, then the Instagram metrics if it has a post_link_column."""
    column_ids = board["column_ids"]
    header = list(sync["columns"])
    rows = [[cell_value(item, cid) if cid else "" for cid in column_ids] for item in board["items"]]

    if sync.get("post_link_column"):
        add_instagram_metrics(rows, sync["columns"].index(sync["post_link_column"]))
        header += list(config.INSTAGRAM_METRICS)

    if sync.get("story_link_column"):
        add_story_metrics(rows, header, sync["columns"].index(sync["story_link_column"]))

    for title, link_column in sync.get("story_views_columns", {}).items():
        add_story_views(rows, header, title, sync["columns"].index(link_column))

    if sync.get("updates_column"):
        header.append(sync["updates_column"])
        for row, item in zip(rows, board["items"]):
            row.append(updates_text(item))

    if sync.get("sort_by"):
        sort_rows(rows, sync["columns"].index(sync["sort_by"]))

    # Never write a table whose values are shifted against the header.
    if any(len(row) != len(header) for row in rows):
        raise RuntimeError(f"{sync['name']}: rows do not match the {len(header)} columns, not writing")
    return header, rows


def add_story_metrics(rows, header, link_index):
    """Add the STORY_METRICS, summed over all story links in a row's cell. Empty when the database fails.

    A column already in the header (Views, Reach) gets the story total added to its value; other columns
    are appended to the header and the rows.
    """
    numbers_per_row = [story_numbers(row[link_index]) for row in rows]
    try:
        metrics = fetch_story_metrics([n for numbers in numbers_per_row for n in numbers])
    except Exception:
        log.exception("Could not read the database; story metrics stay empty this round")
        metrics = {}

    new_columns = [title for title in config.STORY_METRICS if title not in header]
    positions = {title: header.index(title) for title in config.STORY_METRICS if title in header}
    header += new_columns

    for row, numbers in zip(rows, numbers_per_row):
        stories = [metrics.get(n) for n in numbers]
        row += [""] * len(new_columns)
        for title, field in config.STORY_METRICS.items():
            values = [s[field] for s in stories if s and s[field] is not None]
            if not values:
                continue
            i = positions.get(title, header.index(title))
            row[i] = (row[i] or 0) + sum(values)

        # Thumbnail: the first story by time that has one.
        if config.STORY_THUMBNAIL_COLUMN in header and not row[header.index(config.STORY_THUMBNAIL_COLUMN)]:
            found = sorted((s for s in stories if s and s["thumbnail_url_abs"]), key=lambda s: s["timestamp_utc"] or datetime.max)
            if found:
                row[header.index(config.STORY_THUMBNAIL_COLUMN)] = found[0]["thumbnail_url_abs"]


def add_story_views(rows, header, title, link_index):
    """Append a column with the total views of the story links in this row's cell. Empty when the database fails."""
    numbers_per_row = [story_numbers(row[link_index]) for row in rows]
    try:
        metrics = fetch_story_metrics([n for numbers in numbers_per_row for n in numbers])
    except Exception:
        log.exception("Could not read the database; %s stays empty this round", title)
        metrics = {}

    header.append(title)
    for row, numbers in zip(rows, numbers_per_row):
        views = [metrics[n]["views"] for n in numbers if n in metrics and metrics[n]["views"] is not None]
        row.append(sum(views) if views else "")


def sort_rows(rows, index):
    """Newest first by the date in this column, rows without a date last.

    monday gives dates as text in ISO form (2026-11-28, or 2026-11-28 14:00 with a time), so sorting the
    text sorts by date. Rows with the same date keep their board order.
    """
    rows.sort(key=lambda row: row[index], reverse=True)
    rows.sort(key=lambda row: row[index] == "")


def add_instagram_metrics(rows, link_index):
    """Append the INSTAGRAM_METRICS to each row, looked up by the post link. Empty when the database fails."""
    try:
        metrics = fetch_post_metrics([row[link_index] for row in rows if row[link_index]])
    except Exception:
        log.exception("Could not read the database; metric columns stay empty this round")
        metrics = {}

    for row in rows:
        post = metrics.get(shortcode(row[link_index]), {})
        row += ["" if post.get(field) is None else post[field] for field in config.INSTAGRAM_METRICS.values()]


def sync_one(sync, previous_hash=None):
    board = fetch_board(sync["board_id"], sync["columns"], with_updates=bool(sync.get("updates_column")))
    header, rows = build_table(sync, board)

    table_hash = hashlib.sha256(json.dumps([header, rows], default=str).encode()).hexdigest()
    if table_hash == previous_hash:
        log.info("%s: no changes", sync["name"])
        return table_hash

    write_tab(sync["spreadsheet_id"], sync["tab"], header, rows, sync.get("wrap_columns", []))
    log.info("%s: synced %d items from '%s' to tab '%s'", sync["name"], len(rows), board["name"], sync["tab"])
    return table_hash


def is_due(sync, last_run, now):
    """Whether a sync should run now, given its every_minutes.

    In loop mode the program remembers when each sync last ran. A scheduled job (RUN_ONCE) remembers
    nothing between runs, so there a sync runs in the first job of each slot on the clock: with
    every_minutes=180 and a job every 10 minutes, that is the job between 00:00 and 00:10 UTC, 03:00, etc.
    """
    every = sync.get("every_minutes", config.SYNC_INTERVAL_SECONDS // 60) * 60
    if config.FORCE or every <= config.SYNC_INTERVAL_SECONDS:
        return True
    if config.RUN_ONCE:
        return now % every < config.SYNC_INTERVAL_SECONDS
    return last_run is None or now - last_run >= every - 60


def sync_all(state):
    """Run every sync that is due; one failing board does not stop the others."""
    now = time.time()
    for sync in config.SYNCS:
        name = sync["name"]
        if config.ONLY and name not in config.ONLY:
            continue
        if not is_due(sync, state.get(name, {}).get("last_run"), now):
            continue
        try:
            table_hash = sync_one(sync, state.get(name, {}).get("hash"))
            state[name] = {"hash": table_hash, "last_run": now}
        except Exception:
            log.exception("%s: sync failed", name)


def main():
    state = {}
    while True:
        sync_all(state)
        if config.RUN_ONCE:
            return
        time.sleep(config.SYNC_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
