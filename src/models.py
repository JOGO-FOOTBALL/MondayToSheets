"""Database tables (SQLAlchemy), set up the same way as in meta-analytics.

The tables are created by the Alembic migrations in alembic/versions (`alembic upgrade head`), never by the
scripts.

Which monday columns are fetched: exactly the columns below with info=monday("<column id>"), one line each,
with the monday title and column type as comment. Matched by id, so renaming a column in monday changes
nothing here. To stop fetching a column, delete its line; to add one, add a line (the id is in the warning
the script logs for new board columns, or in monday under column settings). Then create a migration and run it:

    alembic revision --autogenerate -m "deal_tracker: drop <column>"
    alembic upgrade head
"""

from sqlalchemy import BigInteger, Column, Date, DateTime, Integer, Numeric, Text
from sqlalchemy.orm import declarative_base

Base = declarative_base()

SCHEMA = "monday"


def monday(column_id):
    return {"monday": column_id}


class DealTracker(Base):
    """One row per item on the monday Deal Tracker board (4676673163): all its columns, filled by
    Monday_Deal_Tracker.py. Dates and numbers are typed; everything else is the text shown in monday."""

    __tablename__ = "deal_tracker"
    __table_args__ = {"schema": SCHEMA}

    id = Column(Integer, primary_key=True, autoincrement=True)
    item_id = Column(BigInteger, nullable=False, unique=True)
    name = Column(Text, info=monday("name"))  # Name [name]
    lc_date = Column(Date, info=monday("date0"))  # LC date [date]
    lc_time = Column(Text, info=monday("hour"))  # LC time [hour]
    project_no = Column(Text, info=monday("formula70"))  # Project no. [formula]
    sm_targets_import = Column(Text, info=monday("board_relation882"))  # *SM & targets *Import* [board_relation]
    my_companies = Column(Text, info=monday("connect_boards40"))  # My Companies [board_relation]
    my_contacts = Column(Text, info=monday("mirror47"))  # My contacts [mirror]
    agency = Column(Text, info=monday("board_relation75"))  # Agency [board_relation]
    pct_commision = Column(Numeric, info=monday("mirror6__1"))  # % Commision [mirror]
    industry = Column(Text, info=monday("mirror13"))  # Industry [mirror]
    category = Column(Text, info=monday("dropdown_mm092md9"))  # Category [dropdown]
    deal_value = Column(Numeric, info=monday("numbers"))  # Deal Value [numbers]
    y2027_revenue = Column(Numeric, info=monday("numbers0"))  # 2027 revenue [numbers]
    priority = Column(Text, info=monday("status9"))  # Priority [status]
    stage = Column(Text, info=monday("status"))  # Stage [status]
    lead_stage = Column(Text, info=monday("status4"))  # Lead stage [status]
    likelyhood = Column(Text, info=monday("dup__of_likelyhood"))  # Likelyhood [status]
    deal_creation_date = Column(Date, info=monday("date1"))  # Deal creation date* [date]
    sm = Column(Text, info=monday("people_13"))  # SM [people]
    pm = Column(Text, info=monday("people_1"))  # PM [people]
    creative = Column(Text, info=monday("multiple_person"))  # Creative [people]
    studio = Column(Text, info=monday("dup__of_creative"))  # Studio [people]
    close_date = Column(Date, info=monday("date9"))  # Close Date* [date]
    exp_live_date = Column(Date, info=monday("date5"))  # Exp. live date [date]
    ns_customer = Column(Text, info=monday("mirror7"))  # NS Customer [mirror]
    last_updated = Column(DateTime, info=monday("last_updated"))  # Last Updated [last_updated]
    agreement_io = Column(Text, info=monday("files"))  # Agreement/IO [file]
    additional_agreements = Column(Text, info=monday("long_text1"))  # Additional agreements [long_text]
    brand_assets = Column(Text, info=monday("files84"))  # Brand assets [file]
    fo_doc = Column(Text, info=monday("files4"))  # FO doc [file]
    fo_link = Column(Text, info=monday("link0"))  # FO LINK [link]
    po_link = Column(Text, info=monday("dup__of_fo_link"))  # PO LINK [link]
    client_creative_briefings_doc = Column(Text, info=monday("files46"))  # Client/Creative briefings doc [file]
    creative_briefing = Column(Text, info=monday("file8"))  # Creative briefing [file]
    def_concept_deck = Column(Text, info=monday("files3"))  # DEF concept deck [file]
    ppm_deck = Column(Text, info=monday("files95"))  # PPM Deck [file]
    reporting_deck = Column(Text, info=monday("files35"))  # Reporting deck [file]
    final_scripts = Column(Text, info=monday("files48"))  # Final scripts [file]
    other_docs = Column(Text, info=monday("files82"))  # Other docs [file]
    ns_invoice_status = Column(Text, info=monday("status18"))  # NS Invoice Status [status]
    ns_paid_status = Column(Text, info=monday("color"))  # NS Paid Status [status]
    finance_comments = Column(Text, info=monday("long_text_1"))  # Finance comments [long_text]
    invoices = Column(Text, info=monday("files5"))  # Invoices [file]
    finance_status = Column(Text, info=monday("status14"))  # Finance status [status]
    next_invoice = Column(Text, info=monday("color_mm1rfm0z"))  # Next Invoice [status]
    pm_status = Column(Text, info=monday("color3"))  # PM status [status]
    timeframe = Column(Text, info=monday("timeline"))  # Timeframe [timeline]
    shoot = Column(Text, info=monday("timeline4"))  # *Shoot [timeline]
    content_calender_link = Column(Text, info=monday("link2"))  # Content calender (link) [link]
    influencer_agreements = Column(Text, info=monday("files9"))  # Influencer agreements [file]
    ppm_date = Column(Date, info=monday("date8"))  # PPM Date [date]
    client_report_needed = Column(Text, info=monday("client_report_needed4__1"))  # Client Report needed [status]
    exp_reporting_date = Column(Date, info=monday("date3__1"))  # Exp. Reporting Date [date]
    pp_flights_booked = Column(Text, info=monday("status3"))  # PP - Flights booked [status]
    connect_cc_s = Column(Text, info=monday("board_relation888"))  # Connect CC's [board_relation]
    type_of_deal = Column(Text, info=monday("status47"))  # Type of deal [status]
    link_to_tr_projects = Column(Text, info=monday("board_relation076"))  # link to TR - Projects [board_relation]
    group_name = Column(Text, info=monday("formula96"))  # Group [formula]
    project_name = Column(Text, info=monday("formula11"))  # Project name [formula]
    creation_log = Column(DateTime, info=monday("creation_log"))  # Creation Log [creation_log]
    dont_change_2023_revenue_import = Column(Numeric, info=monday("numbers5"))  # DONT CHANGE - 2023 Revenue (import) [numbers]
    dont_change_2023_intake_pipeline_import = Column(Numeric, info=monday("numeric"))  # DONT CHANGE - 2023 Intake/Pipeline (import) [numbers]
    dont_change_2024_revenue_intake_2023_import = Column(Numeric, info=monday("numeric3"))  # DONT CHANGE - 2024 revenue intake 2023 (import) [numbers]
    event = Column(Text, info=monday("board_relation09"))  # Event [board_relation]
    type = Column(Text, info=monday("status_Mjj3iJuu"))  # Type [status]
    account = Column(Text, info=monday("dup__of_type_Mjj4GFGg"))  # Account [status]
    dont_change_2024_revenue_import = Column(Numeric, info=monday("numbers_mkm1kzx2"))  # DONT CHANGE - 2024 Revenue (import) [numbers]
    dont_change_2024_intake_import = Column(Numeric, info=monday("numbers_mkm1nsfg"))  # DONT CHANGE - 2024 intake (import) [numbers]
    dont_change_2025_revenue_import = Column(Numeric, info=monday("numeric_mm099v0k"))  # DONT CHANGE - 2025 Revenue (import) [numbers]
    dont_change_2025_intake_import = Column(Numeric, info=monday("numeric_mm09r68x"))  # DONT CHANGE - 2025 intake (import) [numbers]
    to_be_invoiced = Column(Numeric, info=monday("numeric_mknk35zp"))  # To be invoiced [numbers]
    out_of_pocket_exp_est = Column(Numeric, info=monday("numeric_mks6b5pa"))  # Out of pocket exp. (est) [numbers]
    link_to_to_do_commercial = Column(Text, info=monday("board_relation_mktqdsp5"))  # link to To-Do | Commercial [board_relation]
    fetched_at = Column(DateTime, nullable=True)  # UTC
