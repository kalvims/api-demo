"""Estrutura inicial: orgaos, viagens e coleta_execucoes.

Modelo em estrela simples:
  - `orgaos`             dimensão, deduplicada pelo código SIAFI
  - `viagens`            fato, com `id_externo` ÚNICO (chave natural do upsert)
  - `coleta_execucoes`   auditoria das execuções do serviço coletor

Revision ID: 0001_estrutura_inicial
Revises:
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0001_estrutura_inicial'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('coleta_execucoes',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('iniciado_em', sa.DateTime(timezone=True), nullable=False),
    sa.Column('finalizado_em', sa.DateTime(timezone=True), nullable=True),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('orgaos_consultados', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('data_ida_de', sa.String(length=10), nullable=True),
    sa.Column('data_ida_ate', sa.String(length=10), nullable=True),
    sa.Column('paginas_lidas', sa.Integer(), nullable=False),
    sa.Column('registros_recebidos', sa.Integer(), nullable=False),
    sa.Column('registros_inseridos', sa.Integer(), nullable=False),
    sa.Column('registros_atualizados', sa.Integer(), nullable=False),
    sa.Column('mensagem_erro', sa.Text(), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_coleta_execucoes_status'), 'coleta_execucoes', ['status'], unique=False)
    op.create_table('orgaos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('codigo_siafi', sa.String(length=20), nullable=False),
    sa.Column('nome', sa.String(length=255), nullable=True),
    sa.Column('sigla', sa.String(length=50), nullable=True),
    sa.Column('cnpj', sa.String(length=20), nullable=True),
    sa.Column('descricao_poder', sa.String(length=100), nullable=True),
    sa.Column('criado_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('atualizado_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_orgaos_codigo_siafi'), 'orgaos', ['codigo_siafi'], unique=True)
    op.create_table('viagens',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('id_externo', sa.BigInteger(), nullable=False),
    sa.Column('pcdp', sa.String(length=60), nullable=True),
    sa.Column('num_pcdp', sa.String(length=60), nullable=True),
    sa.Column('ano', sa.Integer(), nullable=True),
    sa.Column('situacao', sa.String(length=100), nullable=True),
    sa.Column('tipo_viagem', sa.String(length=100), nullable=True),
    sa.Column('motivo', sa.Text(), nullable=True),
    sa.Column('urgencia_viagem', sa.String(length=50), nullable=True),
    sa.Column('justificativa_urgente', sa.Text(), nullable=True),
    sa.Column('beneficiario_nome', sa.String(length=255), nullable=True),
    sa.Column('beneficiario_cpf', sa.String(length=20), nullable=True),
    sa.Column('cargo_descricao', sa.String(length=255), nullable=True),
    sa.Column('funcao_descricao', sa.String(length=255), nullable=True),
    sa.Column('orgao_id', sa.Integer(), nullable=True),
    sa.Column('orgao_pagamento_id', sa.Integer(), nullable=True),
    sa.Column('unidade_gestora_codigo', sa.String(length=50), nullable=True),
    sa.Column('unidade_gestora_nome', sa.String(length=255), nullable=True),
    sa.Column('data_inicio_afastamento', sa.Date(), nullable=True),
    sa.Column('data_fim_afastamento', sa.Date(), nullable=True),
    sa.Column('valor_diarias', sa.Numeric(precision=15, scale=2), nullable=False),
    sa.Column('valor_passagens', sa.Numeric(precision=15, scale=2), nullable=False),
    sa.Column('valor_devolucao', sa.Numeric(precision=15, scale=2), nullable=False),
    sa.Column('valor_restituicao', sa.Numeric(precision=15, scale=2), nullable=False),
    sa.Column('valor_taxa_agenciamento', sa.Numeric(precision=15, scale=2), nullable=False),
    sa.Column('valor_multa', sa.Numeric(precision=15, scale=2), nullable=False),
    sa.Column('valor_total', sa.Numeric(precision=15, scale=2), nullable=False),
    sa.Column('payload_bruto', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('coletado_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('criado_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('atualizado_em', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('data_fim_afastamento IS NULL OR data_inicio_afastamento IS NULL OR data_fim_afastamento >= data_inicio_afastamento', name='ck_viagens_periodo_afastamento'),
    sa.ForeignKeyConstraint(['orgao_id'], ['orgaos.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['orgao_pagamento_id'], ['orgaos.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_viagens_ano'), 'viagens', ['ano'], unique=False)
    op.create_index(op.f('ix_viagens_beneficiario_cpf'), 'viagens', ['beneficiario_cpf'], unique=False)
    op.create_index(op.f('ix_viagens_beneficiario_nome'), 'viagens', ['beneficiario_nome'], unique=False)
    op.create_index(op.f('ix_viagens_id_externo'), 'viagens', ['id_externo'], unique=True)
    op.create_index('ix_viagens_inicio_afastamento', 'viagens', ['data_inicio_afastamento'], unique=False)
    op.create_index('ix_viagens_orgao_ano', 'viagens', ['orgao_id', 'ano'], unique=False)
    op.create_index(op.f('ix_viagens_orgao_id'), 'viagens', ['orgao_id'], unique=False)
    op.create_index(op.f('ix_viagens_pcdp'), 'viagens', ['pcdp'], unique=False)
    op.create_index(op.f('ix_viagens_situacao'), 'viagens', ['situacao'], unique=False)
    op.create_index(op.f('ix_viagens_valor_total'), 'viagens', ['valor_total'], unique=False)

def downgrade() -> None:
    op.drop_index(op.f('ix_viagens_valor_total'), table_name='viagens')
    op.drop_index(op.f('ix_viagens_situacao'), table_name='viagens')
    op.drop_index(op.f('ix_viagens_pcdp'), table_name='viagens')
    op.drop_index(op.f('ix_viagens_orgao_id'), table_name='viagens')
    op.drop_index('ix_viagens_orgao_ano', table_name='viagens')
    op.drop_index('ix_viagens_inicio_afastamento', table_name='viagens')
    op.drop_index(op.f('ix_viagens_id_externo'), table_name='viagens')
    op.drop_index(op.f('ix_viagens_beneficiario_nome'), table_name='viagens')
    op.drop_index(op.f('ix_viagens_beneficiario_cpf'), table_name='viagens')
    op.drop_index(op.f('ix_viagens_ano'), table_name='viagens')
    op.drop_table('viagens')
    op.drop_index(op.f('ix_orgaos_codigo_siafi'), table_name='orgaos')
    op.drop_table('orgaos')
    op.drop_index(op.f('ix_coleta_execucoes_status'), table_name='coleta_execucoes')
    op.drop_table('coleta_execucoes')
