"""Add chat_id to bookings for user notifications

Revision ID: 002
Revises: 001
Create Date: 2026-02-17

"""
from alembic import op
import sqlalchemy as sa


revision = "002"
down_revision = "001"


def upgrade() -> None:
    op.add_column("bookings", sa.Column("chat_id", sa.BigInteger(), nullable=True))


def downgrade() -> None:
    op.drop_column("bookings", "chat_id")
