"""RAG: extensión pgvector y tabla de fragmentos de documentos

Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table('documento_chunk',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('fuente', sa.String(length=20), nullable=False),
    sa.Column('referencia', sa.String(length=80), nullable=False),
    sa.Column('contenido', sa.Text(), nullable=False),
    sa.Column('embedding', Vector(768), nullable=True),
    sa.Column('creado_en', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('fuente', 'referencia')
    )


def downgrade() -> None:
    op.drop_table('documento_chunk')
