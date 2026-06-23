python
"""Add discount_percent column to products

Revision ID: 001
Revises: 
Create Date: 2026-06-23 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = '001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('products', 
        sa.Column('discount_percent', sa.Float(), nullable=False, server_default='0.0')
    )

def downgrade():
    op.drop_column('products', 'discount_percent')
