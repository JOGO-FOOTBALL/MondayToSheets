"""Write the table into one tab of the Google Sheet. Other tabs are never touched."""

from datetime import datetime

import gspread

from src import config


def write_tab(spreadsheet_id, tab_name, header, rows, wrap_columns=()):
    sheet = gspread.service_account_from_dict(config.google_service_account()).open_by_key(spreadsheet_id)
    try:
        tab = sheet.worksheet(tab_name)
    except gspread.WorksheetNotFound:
        tab = sheet.add_worksheet(title=tab_name, rows=len(rows) + 1, cols=len(header))

    data = [[_fit(cell) for cell in row] for row in [header] + rows]

    # Only grow the grid, never shrink it: deleting rows or columns would break formulas in
    # other tabs that point at this one.
    if tab.row_count < len(data) or tab.col_count < len(header):
        tab.resize(rows=max(tab.row_count, len(data)), cols=max(tab.col_count, len(header)))

    # Write first, then clear what is left of the previous sync (items deleted in monday, columns no
    # longer used). If the write fails, the tab keeps the previous data instead of ending up empty.
    tab.update(values=data, range_name="A1", value_input_option="RAW")  # RAW: never read as formulas
    leftovers = []
    if tab.row_count > len(data):
        leftovers.append(f"A{len(data) + 1}:{gspread.utils.rowcol_to_a1(tab.row_count, tab.col_count)}")
    if tab.col_count > len(header):
        first = gspread.utils.rowcol_to_a1(1, len(header) + 1)
        leftovers.append(f"{first}:{gspread.utils.rowcol_to_a1(len(data), tab.col_count)}")
    if leftovers:
        tab.batch_clear(leftovers)  # values only, formatting stays

    _format_db_columns(sheet, tab, header)
    _wrap_columns(sheet, tab, header, wrap_columns)
    tab.freeze(rows=1)
    tab.format("1:1", {"textFormat": {"bold": True}})
    tab.update_note("A1", f"Last sync: {datetime.now():%d-%m-%Y %H:%M}")


CELL_LIMIT = 50000  # Google Sheets' maximum per cell, counted in UTF-16 units (an emoji counts as 2)


def _fit(cell):
    """Cut text that is too long for one cell, so one long value can never make the whole write fail."""
    if not isinstance(cell, str) or len(cell.encode("utf-16-le")) // 2 <= CELL_LIMIT:
        return cell
    note = "\n\n... (cut off, see monday)"
    cut = cell[: CELL_LIMIT - 1000]
    while len((cut + note).encode("utf-16-le")) // 2 > CELL_LIMIT:
        cut = cut[:-1000]
    return cut + note


def _format_db_columns(sheet, tab, header):
    """Percent format for PERCENT_COLUMNS, plain format for the other Instagram metric columns.

    Resetting matters when the column order changes: otherwise a column that moves into the old
    Engagement rate position keeps the % format (345 would show as 34500%).
    """
    requests = []
    for title in config.INSTAGRAM_METRICS:
        if title not in header:
            continue
        col = header.index(title)
        number_format = {"numberFormat": {"type": "PERCENT", "pattern": "0.00%"}} if title in config.PERCENT_COLUMNS else {}
        requests.append({
            "repeatCell": {
                "range": {"sheetId": tab.id, "startRowIndex": 1, "startColumnIndex": col, "endColumnIndex": col + 1},
                "cell": {"userEnteredFormat": number_format},
                "fields": "userEnteredFormat.numberFormat",
            }
        })
    if requests:
        sheet.batch_update({"requests": requests})


def _wrap_columns(sheet, tab, header, titles):
    """Text wrapping on these columns, so a cell with several lines (e.g. several links) shows all of them."""
    requests = [
        {
            "repeatCell": {
                "range": {"sheetId": tab.id, "startRowIndex": 1, "startColumnIndex": i, "endColumnIndex": i + 1},
                "cell": {"userEnteredFormat": {"wrapStrategy": "WRAP"}},
                "fields": "userEnteredFormat.wrapStrategy",
            }
        }
        for i, title in enumerate(header)
        if title in titles
    ]
    if requests:
        sheet.batch_update({"requests": requests})
