"""lecture owners, and the lecture a job made materials from

Revision ID: 0006
Revises: 0005
"""
from alembic import op
import sqlalchemy as sa

revision = '0006'
down_revision = '0005'


def upgrade() -> None:
    op.create_table('lectures',
    sa.Column('id', sa.String(length=40), nullable=False),
    sa.Column('owner_id', sa.String(length=40), nullable=False),
    sa.Column('idempotency_key', sa.String(length=36), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('owner_id', 'idempotency_key')
    )
    op.create_index(op.f('ix_lectures_owner_id'), 'lectures', ['owner_id'])
    op.add_column('jobs', sa.Column('lecture_id', sa.String(length=40), nullable=True))


def downgrade() -> None:
    op.drop_column('jobs', 'lecture_id')
    op.drop_index(op.f('ix_lectures_owner_id'), table_name='lectures')
    op.drop_table('lectures')
