
from alembic import op
import sqlalchemy as sa

revision = '001'
down_revision = None

def upgrade():
    op.add_column('products', 
        sa.Column('discount_percent', sa.Float(), 
                 nullable=True, server_default='0.0'))
    op.execute("UPDATE products SET discount_percent = 0.0")
    op.alter_column('products', 'discount_percent', nullable=False)

def downgrade():
    op.drop_column('products', 'discount_percent')