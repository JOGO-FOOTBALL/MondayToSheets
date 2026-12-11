"""Copy the monday Deal Tracker board into monday.deal_tracker (run by Airflow, like the meta-analytics scripts).

Upserts one row per monday item (by item_id) and removes rows of items that are no longer on the board.
Read-only on monday. Run from the repository root:

    python -m src.Monday_Deal_Tracker              # fetch and write
    python -m src.Monday_Deal_Tracker --dry_run    # fetch and convert only, no database writes
    python -m src.Monday_Deal_Tracker --dry_run --excel_path deal_tracker.xlsx   # ... and save the rows to check
"""

import argparse
import logging
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd

from sqlalchemy import Date, DateTime, Numeric
from sqlalchemy.orm import Session

from src.models import DealTracker
from src.monday_client import board_info, cell_value, fetch_items

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("azure").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

# ===== Config =====
BOARD_ID = "4676673163"  # Deal Tracker
COLUMNS = [c for c in DealTracker.__table__.columns if "monday" in c.info]  # info["monday"] = monday column id


# ===== Fetch =====


def _convert(text, column_type):
    """monday's display text to the column's type; empty or unreadable becomes None."""
    text = (text or "").strip()
    if text in ("", "null"):
        return None
    try:
        if isinstance(column_type, DateTime):
            return datetime.fromisoformat(text.removesuffix(" UTC"))  # e.g. 2026-12-08 12:46:45 UTC
        if isinstance(column_type, Date):
            return date.fromisoformat(text[:10])
        if isinstance(column_type, Numeric):
            return Decimal(text.replace(",", ""))
    except (ValueError, InvalidOperation):
        logger.warning("Could not read %r as %s, stored as NULL", text, column_type)
        return None
    return text


def get_deal_tracker_entries() -> list[DealTracker]:
    board = board_info(BOARD_ID)
    on_board = {c["id"] for c in board["columns"]}
    missing = [c.name for c in COLUMNS if c.info["monday"] not in on_board]
    if missing:
        logger.warning("Columns no longer on the board, left empty: %s", ", ".join(missing))
    new = [f'{c["title"]} ({c["id"]})' for c in board["columns"] if c["id"] not in {c.info["monday"] for c in COLUMNS}]
    if new:
        logger.warning("Board columns not in the table yet (add them in models.py + a migration): %s", ", ".join(new))

    items = fetch_items(board, [c.info["monday"] for c in COLUMNS if c.info["monday"] in on_board])
    fetched_at = datetime.now(timezone.utc).replace(tzinfo=None)

    entries = []
    for item in items:
        values = {c.name: _convert(cell_value(item, c.info["monday"]), c.type) for c in COLUMNS}
        entries.append(DealTracker(item_id=int(item["id"]), fetched_at=fetched_at, **values))
    logger.info("Fetched %d items from board '%s'", len(entries), board["name"])
    return entries


# ===== Database =====


def upsert_deal_tracker_entries(entries: list[DealTracker], session: Session) -> None:
    try:
        existing = {e.item_id: e for e in session.query(DealTracker).all()}
        added = updated = 0
        for entry in entries:
            existing_entry = existing.pop(entry.item_id, None)
            if existing_entry:
                for c in COLUMNS:
                    setattr(existing_entry, c.name, getattr(entry, c.name))
                existing_entry.fetched_at = entry.fetched_at
                updated += 1
            else:
                session.add(entry)
                added += 1

        # Items deleted from the board (or moved to another board)
        for removed in existing.values():
            session.delete(removed)
        logger.info("Added %d, updated %d, removed %d deal entries", added, updated, len(existing))
    except Exception as e:
        logger.error(f"Error during batch upsert: {e}")
        raise


def save_excel(entries: list[DealTracker], excel_path: Path) -> None:
    """The rows as they go into the table, for checking."""
    columns = ["item_id", *(c.name for c in COLUMNS), "fetched_at"]
    df = pd.DataFrame([{name: getattr(e, name) for name in columns} for e in entries], columns=columns)
    excel_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(excel_path, sheet_name="deal_tracker", index=False)
    logger.info(f"Saved Deal Tracker export to {excel_path.resolve()}")


def main(dry_run: bool = False, excel_path: Path | None = None):
    entries = get_deal_tracker_entries()
    if not entries:
        # Never empty the table because monday returned nothing.
        raise RuntimeError("No items fetched from the Deal Tracker board, nothing written")
    if excel_path:
        save_excel(entries, excel_path)
    if dry_run:
        logger.info("Dry run: nothing written")
        return

    from src.db_conn import SessionLocal

    with SessionLocal() as session:
        try:
            upsert_deal_tracker_entries(entries, session)
            session.commit()
        except:
            session.rollback()
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Copy the monday Deal Tracker board into monday.deal_tracker")
    parser.add_argument("--dry_run", action="store_true", help="Fetch and convert only, no database writes")
    parser.add_argument("--excel_path", type=Path, help="Also save the rows to this Excel file, for checking")
    args = parser.parse_args()
    main(dry_run=args.dry_run, excel_path=args.excel_path)
