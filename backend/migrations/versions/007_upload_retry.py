from alembic import op

revision = "007_upload_retry"
down_revision = "006_member_access"


def upgrade():
    op.execute("""ALTER TABLE documents ADD COLUMN intake_token uuid;
      CREATE UNIQUE INDEX document_intake_retry ON documents(organization_id,supplier_id,intake_token)
      WHERE intake_token IS NOT NULL""")


def downgrade():
    op.execute("ALTER TABLE documents DROP COLUMN intake_token")
