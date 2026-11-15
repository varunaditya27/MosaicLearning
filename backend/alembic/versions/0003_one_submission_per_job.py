"""one submission per job

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa

revision = '0003'
down_revision = '0002'


def upgrade() -> None:
    op.create_index('uq_contents_owner_job_format', 'contents', ['owner_id', sa.text("(source ->> 'job_id')"), 'format'],
                    unique=True, postgresql_where=sa.text("source ->> 'job_id' IS NOT NULL"))


def downgrade() -> None:
    op.drop_index('uq_contents_owner_job_format', table_name='contents')
