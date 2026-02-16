"""
Initial database schema based on SQLAlchemy models.

Revision ID: b1a2c3d4e5f6
Revises: 
Create Date: 2026-02-13
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'b1a2c3d4e5f6'
down_revision = None
branch_labels = None
depends_on = None


# Define enums with stable names
submission_status = sa.Enum(
    'RECEIVED',
    'VALIDATION_FAILED',
    'VALIDATED',
    'ANALYSIS_IN_PROGRESS',
    'ANALYZED',
    'REPORTED',
    'SUBMITTED',
    'SCANNED',
    'AGGREGATED',
    'COMPLETED',
    'FAILED',
    name='submission_status'
)

risk_level = sa.Enum(
    'GREEN',
    'YELLOW',
    'RED',
    name='risk_level'
)

module_category = sa.Enum(
    'integration_architecture',
    'open_source',
    'ai_governance',
    'privacy_data',
    'security',
    name='module_category'
)


def upgrade() -> None:
    bind = op.get_bind()
    # Create enum types where supported (e.g., PostgreSQL)
    try:
        submission_status.create(bind, checkfirst=True)
        risk_level.create(bind, checkfirst=True)
        module_category.create(bind, checkfirst=True)
    except Exception:
        # SQLite and others may not support creating enum types explicitly
        pass

    op.create_table(
        'submissions',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('component_name', sa.String(length=255), nullable=False),
        sa.Column('version', sa.String(length=64), nullable=False),
        sa.Column('business_purpose', sa.Text(), nullable=False),
        sa.Column('data_processing', sa.Text(), nullable=False),
        sa.Column('deployment_info', sa.Text(), nullable=False),
        sa.Column('repo_url', sa.Text(), nullable=False),
        sa.Column('status', submission_status, nullable=False, server_default='RECEIVED'),
        sa.Column('description_quality', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('correlation_id', sa.String(length=64), nullable=True),
    )
    op.create_index('ix_submissions_component_name', 'submissions', ['component_name'])
    op.create_index('ix_submissions_status', 'submissions', ['status'])

    op.create_table(
        'analyses',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('submission_id', sa.String(length=36), sa.ForeignKey('submissions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('overall_score', sa.Integer(), nullable=True),
        sa.Column('overall_level', risk_level, nullable=True),
        sa.Column('decision', sa.String(length=128), nullable=True),
        sa.Column('escalated', sa.Boolean(), nullable=False, server_default=sa.text('0')),
        sa.Column('commit_hash', sa.String(length=64), nullable=True),
        sa.Column('default_branch', sa.String(length=64), nullable=True),
        sa.Column('cloned_path', sa.Text(), nullable=True),
        sa.Column('meta', sa.JSON(), nullable=True),
    )
    op.create_index('ix_analyses_submission_id', 'analyses', ['submission_id'])
    op.create_index('ix_analyses_overall_level', 'analyses', ['overall_level'])

    op.create_table(
        'findings',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('analysis_id', sa.String(length=36), sa.ForeignKey('analyses.id', ondelete='CASCADE'), nullable=False),
        sa.Column('module_key', sa.String(length=64), nullable=False),
        sa.Column('category', module_category, nullable=False),
        sa.Column('score', sa.Integer(), nullable=False),
        sa.Column('level', risk_level, nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('evidence_path', sa.Text(), nullable=True),
        sa.Column('evidence_snippet', sa.Text(), nullable=True),
        sa.Column('cvss', sa.Float(), nullable=True),
        sa.Column('weight', sa.Float(), nullable=False, server_default=sa.text('1.0')),
        sa.Column('meta', sa.JSON(), nullable=True),
    )
    op.create_index('ix_findings_analysis_id', 'findings', ['analysis_id'])
    op.create_index('ix_findings_module_key', 'findings', ['module_key'])
    op.create_index('ix_findings_category', 'findings', ['category'])
    op.create_index('ix_findings_level', 'findings', ['level'])
    op.create_index('ix_findings_module_category', 'findings', ['module_key', 'category'])

    op.create_table(
        'ai_component_assessments',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('analysis_id', sa.String(length=36), sa.ForeignKey('analyses.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('data', sa.JSON(), nullable=False),
    )
    op.create_index('ix_ai_assessments_analysis_id', 'ai_component_assessments', ['analysis_id'])

    op.create_table(
        'audit_logs',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('submission_id', sa.String(length=36), sa.ForeignKey('submissions.id', ondelete='CASCADE'), nullable=True),
        sa.Column('analysis_id', sa.String(length=36), sa.ForeignKey('analyses.id', ondelete='CASCADE'), nullable=True),
        sa.Column('actor', sa.String(length=64), nullable=False, server_default='system'),
        sa.Column('action', sa.String(length=128), nullable=False),
        sa.Column('details_json', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index('ix_audit_logs_submission_id', 'audit_logs', ['submission_id'])
    op.create_index('ix_audit_logs_analysis_id', 'audit_logs', ['analysis_id'])


def downgrade() -> None:
    op.drop_index('ix_audit_logs_analysis_id', table_name='audit_logs')
    op.drop_index('ix_audit_logs_submission_id', table_name='audit_logs')
    op.drop_table('audit_logs')

    op.drop_index('ix_ai_assessments_analysis_id', table_name='ai_component_assessments')
    op.drop_table('ai_component_assessments')

    op.drop_index('ix_findings_module_category', table_name='findings')
    op.drop_index('ix_findings_level', table_name='findings')
    op.drop_index('ix_findings_category', table_name='findings')
    op.drop_index('ix_findings_module_key', table_name='findings')
    op.drop_index('ix_findings_analysis_id', table_name='findings')
    op.drop_table('findings')

    op.drop_index('ix_analyses_overall_level', table_name='analyses')
    op.drop_index('ix_analyses_submission_id', table_name='analyses')
    op.drop_table('analyses')

    op.drop_index('ix_submissions_status', table_name='submissions')
    op.drop_index('ix_submissions_component_name', table_name='submissions')
    op.drop_table('submissions')

    # Drop enums last
    bind = op.get_bind()
    try:
        module_category.drop(bind, checkfirst=True)
        risk_level.drop(bind, checkfirst=True)
        submission_status.drop(bind, checkfirst=True)
    except Exception:
        pass
