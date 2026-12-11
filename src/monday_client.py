"""Read the items of a monday.com board through the GraphQL API, only for the columns we need."""

import json
import logging
import time

import requests

from src import config

log = logging.getLogger(__name__)

API_URL = "https://api.monday.com/v2"
API_VERSION = "2025-04"
PAGE_SIZE = 100

FORMULAS_PER_QUERY = 10  # more in one query and monday returns some formula values empty

# For these column types `text` is empty; the visible value is in display_value.
_VALUE_FIELDS = """
    id
    column_values(ids: $columns) {
        id text
        ... on MirrorValue { display_value }
        ... on BoardRelationValue { display_value }
        ... on DependencyValue { display_value }
        ... on FormulaValue { display_value }
    }
"""
_ITEM_FIELDS = _VALUE_FIELDS + "name group { id }\n"
# Item updates (the comments under an item), with their replies.
_UPDATE_FIELDS = """
    updates(limit: 100) {
        created_at creator { name } text_body
        replies { created_at creator { name } text_body }
    }
"""


def _query(query, variables, attempts=6):
    headers = {"Authorization": config.monday_api_token(), "API-Version": API_VERSION}
    for attempt in range(1, attempts + 1):
        res = requests.post(API_URL, json={"query": query, "variables": variables}, headers=headers, timeout=60)
        body = res.json() if res.headers.get("Content-Type", "").startswith("application/json") else {}
        errors = body.get("errors") or []

        # Rate limits come back as HTTP 429, or as HTTP 200 with an error that says how long to wait.
        wait = max([e.get("extensions", {}).get("retry_in_seconds") or 0 for e in errors] + [0])
        limited = res.status_code == 429 or wait or any("limit" in json.dumps(e).lower() for e in errors)
        if (limited or res.status_code >= 500) and attempt < attempts:
            wait = (wait or 10 * attempt) + 1
            log.warning("monday API limit reached, waiting %ss", wait)
            time.sleep(wait)
            continue
        if res.status_code != 200 or errors:
            raise RuntimeError(f"monday API error (HTTP {res.status_code}): {json.dumps(errors) or res.text}"[:1000])
        return body["data"]


def fetch_board(board_id, titles, with_updates=False):
    """The board name, the column id for each of the given titles (same order), and all items in board order."""
    board = board_info(board_id)

    # One id per title, in the same order (a list, so a title listed twice still gets its own column).
    column_ids = []
    for title in titles:
        match = next((c["id"] for c in board["columns"] if c["title"] == title), None)
        if match is None:
            log.warning("Column '%s' is not on board '%s' (renamed?), it stays empty", title, board["name"])
        column_ids.append(match)

    items = fetch_items(board, [cid for cid in column_ids if cid], with_updates)
    return {"name": board["name"], "column_ids": column_ids, "items": items}


def board_info(board_id):
    """The board's name, columns (id, title, type) and groups."""
    board = _query(
        "query ($ids: [ID!]) { boards(ids: $ids) { name columns { id title type } groups { id position } } }",
        {"ids": [board_id]},
    )["boards"]
    if not board:
        raise RuntimeError(f"Board {board_id} not found, or the token has no access to it")
    return {"id": board_id, **board[0]}


def fetch_items(board, column_ids, with_updates=False):
    """All items of the board (from board_info) with the values of these column ids, in board order.

    With many formula columns in one query, monday silently returns some of them empty. So the formula
    columns are fetched in batches of FORMULAS_PER_QUERY and merged per item.
    """
    wanted = sorted({cid for cid in column_ids if cid != "name"})
    types = {c["id"]: c["type"] for c in board["columns"]}
    formulas = [cid for cid in wanted if types.get(cid) == "formula"]
    others = [cid for cid in wanted if types.get(cid) != "formula"]

    first = others + formulas[:FORMULAS_PER_QUERY]
    items = _fetch_pages(board["id"], first, _ITEM_FIELDS + (_UPDATE_FIELDS if with_updates else ""))
    by_id = {it["id"]: it for it in items}
    for i in range(FORMULAS_PER_QUERY, len(formulas), FORMULAS_PER_QUERY):
        for extra in _fetch_pages(board["id"], formulas[i : i + FORMULAS_PER_QUERY], _VALUE_FIELDS):
            if extra["id"] in by_id:  # an item added in the meantime is left out
                by_id[extra["id"]]["column_values"] += extra["column_values"]

    # Board order: by group position; the API keeps the order within a group.
    group_position = {g["id"]: float(g["position"]) for g in board["groups"]}
    items.sort(key=lambda it: group_position.get((it.get("group") or {}).get("id"), float("inf")))
    return items


def _fetch_pages(board_id, columns, fields):
    """All items of the board with these fields, page by page."""
    page = _query(
        f"""query ($ids: [ID!], $columns: [String!], $limit: Int!) {{
              boards(ids: $ids) {{ items_page(limit: $limit) {{ cursor items {{ {fields} }} }} }}
            }}""",
        {"ids": [board_id], "columns": columns, "limit": PAGE_SIZE},
    )["boards"][0]["items_page"]
    items = page["items"]
    while page["cursor"]:
        page = _query(
            f"""query ($cursor: String!, $columns: [String!], $limit: Int!) {{
                  next_items_page(cursor: $cursor, limit: $limit) {{ cursor items {{ {fields} }} }}
                }}""",
            {"cursor": page["cursor"], "columns": columns, "limit": PAGE_SIZE},
        )["next_items_page"]
        items += page["items"]
    return items


def cell_value(item, column_id):
    """The value as shown in monday."""
    if column_id == "name":
        return item["name"]
    for cv in item["column_values"]:
        if cv["id"] == column_id:
            return cv.get("display_value") or cv.get("text") or ""
    return ""


def updates_text(item):
    """All updates of an item in one text, newest first: 'dd-mm-yyyy Name:' then the text, replies indented."""

    def entry(update, indent=""):
        date = (update.get("created_at") or "")[:10]
        date = f"{date[8:10]}-{date[5:7]}-{date[:4]}" if date else ""
        author = (update.get("creator") or {}).get("name") or "?"
        body = (update.get("text_body") or "").strip().replace("\n", "\n" + indent)
        return f"{indent}{date} {author}:\n{indent}{body}"

    parts = []
    for update in item.get("updates") or []:  # monday returns them newest first
        parts.append(entry(update))
        parts += [entry(reply, "    ") for reply in update.get("replies") or []]
    return "\n\n".join(parts)  # cut to the cell limit when written (sheets_writer)
