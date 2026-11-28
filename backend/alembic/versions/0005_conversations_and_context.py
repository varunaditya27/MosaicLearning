"""conversations, messages, the student's learning context, and answer jobs

Revision ID: 0005
Revises: 0004
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0005'
down_revision = '0004'


def upgrade() -> None:
    op.add_column('users', sa.Column('learning_grade', sa.SmallInteger(), nullable=True))
    op.add_column('users', sa.Column('learning_subject', sa.String(length=120), nullable=True))
    op.add_column('users', sa.Column('learning_language', sa.String(length=2), nullable=True))
    op.create_table('conversations',
    sa.Column('id', sa.String(length=40), nullable=False),
    sa.Column('student_id', sa.String(length=40), nullable=False),
    sa.Column('class_id', sa.String(length=40), nullable=True),
    sa.Column('visibility', sa.String(length=10), nullable=False),
    sa.Column('grade', sa.SmallInteger(), nullable=False),
    sa.Column('subject', sa.String(length=120), nullable=False),
    sa.Column('concept_id', sa.String(length=120), nullable=True),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('message_count', sa.SmallInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['class_id'], ['classes.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['student_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_conversations_student_id'), 'conversations', ['student_id'])
    op.create_index('ix_conversations_class_visibility', 'conversations', ['class_id', 'visibility'])
    op.create_table('messages',
    sa.Column('id', sa.String(length=40), nullable=False),
    sa.Column('conversation_id', sa.String(length=40), nullable=False),
    sa.Column('role', sa.String(length=10), nullable=False),
    sa.Column('text', sa.Text(), nullable=True),
    sa.Column('material', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['conversation_id'], ['conversations.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_messages_conversation_id'), 'messages', ['conversation_id'])
    op.alter_column('jobs', 'review_id', existing_type=sa.String(length=40), nullable=True)
    op.add_column('jobs', sa.Column('conversation_id', sa.String(length=40), nullable=True))
    op.create_foreign_key('jobs_conversation_id_fkey', 'jobs', 'conversations', ['conversation_id'], ['id'], ondelete='CASCADE')


def downgrade() -> None:
    op.drop_constraint('jobs_conversation_id_fkey', 'jobs', type_='foreignkey')
    op.drop_column('jobs', 'conversation_id')
    op.execute("DELETE FROM jobs WHERE review_id IS NULL")
    op.alter_column('jobs', 'review_id', existing_type=sa.String(length=40), nullable=False)
    op.drop_index(op.f('ix_messages_conversation_id'), table_name='messages')
    op.drop_table('messages')
    op.drop_index('ix_conversations_class_visibility', table_name='conversations')
    op.drop_index(op.f('ix_conversations_student_id'), table_name='conversations')
    op.drop_table('conversations')
    op.drop_column('users', 'learning_language')
    op.drop_column('users', 'learning_subject')
    op.drop_column('users', 'learning_grade')
