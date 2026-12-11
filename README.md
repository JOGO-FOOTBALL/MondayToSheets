# MondayToSheets

Copies monday boards into Google Sheet tabs, so people without monday can see them. Configured in
`SYNCS` in `src/config.py`:

| Board | Sheet → tab | How often |
|---|---|---|
| [P8893 \| CC \| 433 Awards 2026](https://433-force.monday.com/boards/18437648212) | [433 Awards 2026 - Approach](https://docs.google.com/spreadsheets/d/1tjCpL-27djrMfVj4DTzosXvCWIn9e5VkfqonVEHE_-c/edit) → **Monday** | every 10 minutes |
| [Deal Tracker](https://433-force.monday.com/boards/4676673163) | [Outreach](https://docs.google.com/spreadsheets/d/1EOlohxDUypR1hBATPy3KgTdU5NaGWTVDafMAAImiB1k/edit) → **Deal Tracker** | every 3 hours |

The Deal Tracker tab also gets an **Updates** column with all updates (comments) of each item, newest first,
each starting with date and author (replies indented). Google caps a cell at 50,000 characters; longer
histories are cut off at the end.

For the Awards board, Instagram metrics from the data science database are added: post metrics (views, reach,
likes, ...) for each item with a **Post Link (My Del.)** (also `instagram.com/share/...` links), and story metrics
(views in the same **Views** column, the first story's thumbnail in **Thumbnail**, plus **Story link clicks**, summed over all
links) for each item with links in **Post Link Story (My Del.)** (`socials_analytics.instagram_stories`, matched on the permalink).

- Each sync reads the board and rewrites its tab: new items appear, changes come through, deleted items
  disappear. Only the values are replaced; formatting stays.
- Only the configured tabs are written. Other tabs are never read or changed.
- Read-only on monday and on `socials_analytics`. One board failing does not stop the others.

## Database table (Deal Tracker)

Separately from the sheets, `src/Monday_Deal_Tracker.py` copies the Deal Tracker board into the table
**`monday.deal_tracker`** in the data science database. It is set up like the meta-analytics scripts: its own
Airflow task, the table in `src/models.py`, `SessionLocal` from `src/db_conn.py`, and an ORM upsert.

- One row per item, upserted on `item_id` (the monday item ID). Rows of items that are no longer on the board
  are removed, so the table matches the board. If monday returns no items, nothing is changed.
- **Which columns are fetched:** exactly the columns in `src/models.py`, one line each, with the monday title
  and type as comment. Matched on the monday column id, so renaming a column in monday changes nothing. Dates,
  numbers and `last_updated` / `creation_log` (UTC) are typed; everything else is the text shown in monday.
  The updates (comments) are only in the sheet, not in the table.
- **To remove or add a column:** delete or add its line in `src/models.py`, then create and run a migration:

  ```bash
  alembic revision --autogenerate -m "deal_tracker: drop <column>"
  alembic upgrade head
  ```

  Each run logs the board columns that are not in the table, so new monday columns are easy to spot.
- The tables are only created and changed by the **Alembic** migrations in `alembic/versions`, never by the
  script. Alembic keeps its own version table in `monday.alembic_version`, separate from the meta-analytics
  migrations in `socials_analytics`.

## Code

| File | What it does |
|---|---|
| `src/main.py` | The sync: board → table → sheet, for each board that is due. Runs once (`RUN_ONCE=true`) or in a loop. |
| `src/config.py` | **All settings**: the boards (`SYNCS`) with their sheet, tab, columns and frequency; Key Vault secret names. |
| `src/monday_client.py` | Reads the items of a board, only for the configured columns (monday GraphQL API). |
| `src/socials_db.py` | Looks up Instagram posts by link in `socials_analytics.instagram_posts` / `instagram_collab_posts`. |
| `src/sheets_writer.py` | Writes the table into the tab. |
| `src/Monday_Deal_Tracker.py` | Copies the Deal Tracker board into `monday.deal_tracker` (separate Airflow task). |
| `src/models.py` | The database table: **which Deal Tracker columns are stored**. |
| `src/db_conn.py` | Database connection (`SessionLocal`), login from Key Vault. |
| `alembic/` | Migrations that create and change the database tables (`alembic upgrade head`). |

To add a board or change columns, edit `SYNCS` in `src/config.py` (and share a new sheet with the service account
`monday-to-sheets@instagram-491416.iam.gserviceaccount.com` as Editor). `every_minutes` sets how often a board
syncs (default every 10 minutes; 180 = at 00:00, 03:00, ... UTC). The Instagram metrics are in `INSTAGRAM_METRICS`:
interactions = likes + comments + saves + shares; engagement rate = interactions / reach.

## Deploy (Airflow)

1. **Image:** a push to `main` builds the image and pushes it to ACR as `monday-to-sheets` (`:latest` and
   `:<date>-<sha>`), see `.github/workflows/build-push-image.yml`. Needs the repository secrets `ACR_SERVER`,
   `ACR_USERNAME` and `ACR_PASSWORD`.
2. **Run it every 10 minutes** with the Airflow DAG `dag_monday_to_sheets` (airflow repo): a
   `KubernetesPodOperator` with image `datascienceby433acr.azurecr.io/monday-to-sheets:latest`, command
   `python -m src.main` and schedule `*/10 * * * *`. Each run takes about 30 seconds.
3. **Deal Tracker table: a second task** in the same DAG (or its own DAG), same image and environment
   variables, command `python -m src.Monday_Deal_Tracker`, every 3 hours (e.g. `0 */3 * * *`). A run takes about
   5 minutes because of monday's rate limits.
4. **Environment variables** (set by the DAG; no secrets in the DAG itself):

   | Name | Value |
   |---|---|
   | `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` | the Airflow service principal, used to read Key Vault |
   | `AZURE_VAULT_URL` | `https://ds433kv.vault.azure.net/` |
   | `RUN_ONCE` | `true`: sync once and exit, so the Airflow task finishes (only for `src.main`) |

5. **Key Vault secrets** in `ds433kv` (the service principal needs **Key Vault Secrets User** on it):

   | Secret | Value |
   |---|---|
   | `MondayApiToken` | monday personal API token (same as the Music_tool) |
   | `MondayToSheetsGoogleServiceAccount` | full JSON key of `monday-to-sheets@instagram-491416.iam.gserviceaccount.com`, pasted as is |
   | `DatasciencePsqlServer{Url,Port,Database,Username,Password}Prod` | data science database login (same as Player_relationship) |

6. **Create the database table, once** (and again after each new migration), before the Deal Tracker task
   runs, from the repository root or in the image, with the same `AZURE_*` variables:

   ```bash
   alembic upgrade head            # creates schema "monday" and table monday.deal_tracker
   alembic upgrade head --sql      # or: only print the SQL, to run it yourself
   ```

   The database user needs the right to create a schema and tables (the same user meta-analytics writes with).
   `DATABASE_URL` (e.g. `postgresql+psycopg2://user:pass@host:5432/db?sslmode=require`) overrides the Key Vault login.

7. **Network:** outgoing HTTPS to `api.monday.com`, the Google APIs and `ds433kv.vault.azure.net`, and port 5432
   to the dsdb Postgres server (`*.postgres.database.azure.com`). No incoming traffic, no storage.

**Check:** the log shows lines like `433 Awards 2026: synced 190 items from 'P8893 | CC | 433 Awards 2026' to tab 'Monday'`,
and every 3 hours one for `Deal Tracker` (about 3,300 items, takes a few minutes because of monday's rate limits).
If the database can't be reached, the sheets are still written and only the metric columns stay empty
(`Could not read the database`). The Deal Tracker task logs `Fetched 3311 items from board 'Deal Tracker'` and
`Added ..., updated ..., removed ... deal entries`; it fails (and changes nothing) if the table does not exist.

## Run locally

```bash
cp .env.example .env               # then fill in the AZURE_* values
pip install -r requirements.txt
RUN_ONCE=true FORCE=true python -m src.main   # all boards once, now
RUN_ONCE=true FORCE=true ONLY="433 Awards 2026" python -m src.main   # one board (name from SYNCS)
python -m src.main                            # keeps running, each board on its own schedule

python -m src.Monday_Deal_Tracker --dry_run --excel_path deal_tracker.xlsx   # Deal Tracker rows to Excel, no DB writes
python -m src.Monday_Deal_Tracker                                            # write to monday.deal_tracker
```

With only the `AZURE_*` values in `.env`, all secrets are read from Key Vault, exactly as in Airflow.
To skip Key Vault, set `MONDAY_API_TOKEN` / `GOOGLE_SERVICE_ACCOUNT_JSON` in `.env`, or put them in
`.streamlit/secrets.toml` (the Google key as a `[gcp_service_account]` table). The environment wins over
`secrets.toml`, which wins over Key Vault. `.env` and `.streamlit/` are in `.gitignore` and `.dockerignore`.
