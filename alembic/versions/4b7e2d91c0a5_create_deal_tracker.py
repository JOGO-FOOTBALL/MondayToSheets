"""create monday.deal_tracker

Revision ID: 4b7e2d91c0a5
Revises:
Create Date: 2026-12-11 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "4b7e2d91c0a5"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute('CREATE SCHEMA IF NOT EXISTS "monday"')
    op.create_table(
        "deal_tracker",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("item_id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.Text(), nullable=True),
        sa.Column("lc_date", sa.Date(), nullable=True),
        sa.Column("lc_time", sa.Text(), nullable=True),
        sa.Column("project_no", sa.Text(), nullable=True),
        sa.Column("sm_targets_import", sa.Text(), nullable=True),
        sa.Column("my_companies", sa.Text(), nullable=True),
        sa.Column("my_contacts", sa.Text(), nullable=True),
        sa.Column("agency", sa.Text(), nullable=True),
        sa.Column("pct_commision", sa.Numeric(), nullable=True),
        sa.Column("industry", sa.Text(), nullable=True),
        sa.Column("category", sa.Text(), nullable=True),
        sa.Column("deal_value", sa.Numeric(), nullable=True),
        sa.Column("y2027_revenue", sa.Numeric(), nullable=True),
        sa.Column("priority", sa.Text(), nullable=True),
        sa.Column("stage", sa.Text(), nullable=True),
        sa.Column("lead_stage", sa.Text(), nullable=True),
        sa.Column("likelyhood", sa.Text(), nullable=True),
        sa.Column("deal_creation_date", sa.Date(), nullable=True),
        sa.Column("sm", sa.Text(), nullable=True),
        sa.Column("pm", sa.Text(), nullable=True),
        sa.Column("creative", sa.Text(), nullable=True),
        sa.Column("studio", sa.Text(), nullable=True),
        sa.Column("close_date", sa.Date(), nullable=True),
        sa.Column("exp_live_date", sa.Date(), nullable=True),
        sa.Column("ns_customer", sa.Text(), nullable=True),
        sa.Column("last_updated", sa.DateTime(), nullable=True),
        sa.Column("agreement_io", sa.Text(), nullable=True),
        sa.Column("additional_agreements", sa.Text(), nullable=True),
        sa.Column("brand_assets", sa.Text(), nullable=True),
        sa.Column("fo_doc", sa.Text(), nullable=True),
        sa.Column("fo_link", sa.Text(), nullable=True),
        sa.Column("po_link", sa.Text(), nullable=True),
        sa.Column("client_creative_briefings_doc", sa.Text(), nullable=True),
        sa.Column("creative_briefing", sa.Text(), nullable=True),
        sa.Column("def_concept_deck", sa.Text(), nullable=True),
        sa.Column("ppm_deck", sa.Text(), nullable=True),
        sa.Column("reporting_deck", sa.Text(), nullable=True),
        sa.Column("final_scripts", sa.Text(), nullable=True),
        sa.Column("other_docs", sa.Text(), nullable=True),
        sa.Column("ns_invoice_status", sa.Text(), nullable=True),
        sa.Column("ns_paid_status", sa.Text(), nullable=True),
        sa.Column("finance_comments", sa.Text(), nullable=True),
        sa.Column("invoices", sa.Text(), nullable=True),
        sa.Column("finance_status", sa.Text(), nullable=True),
        sa.Column("next_invoice", sa.Text(), nullable=True),
        sa.Column("pm_status", sa.Text(), nullable=True),
        sa.Column("timeframe", sa.Text(), nullable=True),
        sa.Column("shoot", sa.Text(), nullable=True),
        sa.Column("content_calender_link", sa.Text(), nullable=True),
        sa.Column("influencer_agreements", sa.Text(), nullable=True),
        sa.Column("ppm_date", sa.Date(), nullable=True),
        sa.Column("client_report_needed", sa.Text(), nullable=True),
        sa.Column("exp_reporting_date", sa.Date(), nullable=True),
        sa.Column("pp_flights_booked", sa.Text(), nullable=True),
        sa.Column("connect_cc_s", sa.Text(), nullable=True),
        sa.Column("type_of_deal", sa.Text(), nullable=True),
        sa.Column("link_to_tr_projects", sa.Text(), nullable=True),
        sa.Column("group_name", sa.Text(), nullable=True),
        sa.Column("project_name", sa.Text(), nullable=True),
        sa.Column("creation_log", sa.DateTime(), nullable=True),
        sa.Column("dont_change_2023_revenue_import", sa.Numeric(), nullable=True),
        sa.Column("dont_change_2023_intake_pipeline_import", sa.Numeric(), nullable=True),
        sa.Column("dont_change_2024_revenue_intake_2023_import", sa.Numeric(), nullable=True),
        sa.Column("event", sa.Text(), nullable=True),
        sa.Column("type", sa.Text(), nullable=True),
        sa.Column("account", sa.Text(), nullable=True),
        sa.Column("dont_change_2024_revenue_import", sa.Numeric(), nullable=True),
        sa.Column("dont_change_2024_intake_import", sa.Numeric(), nullable=True),
        sa.Column("dont_change_2025_revenue_import", sa.Numeric(), nullable=True),
        sa.Column("dont_change_2025_intake_import", sa.Numeric(), nullable=True),
        sa.Column("to_be_invoiced", sa.Numeric(), nullable=True),
        sa.Column("out_of_pocket_exp_est", sa.Numeric(), nullable=True),
        sa.Column("link_to_to_do_commercial", sa.Text(), nullable=True),
        sa.Column("fetched_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("item_id"),
        schema="monday",
    )


def downgrade() -> None:
    op.drop_table("deal_tracker", schema="monday")
