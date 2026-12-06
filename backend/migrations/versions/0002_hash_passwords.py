"""Hash plain-text passwords with bcrypt.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-06

The course version stored passwords in plain text. This converts every row
that is not already a bcrypt hash. It cannot be reversed.
"""

import sqlalchemy as sa
from alembic import op

from app.auth.passwords import hash_password, is_bcrypt_hash

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    rows = bind.execute(sa.text("SELECT id, password FROM users")).fetchall()
    for user_id, password in rows:
        if password and not is_bcrypt_hash(password):
            bind.execute(
                sa.text("UPDATE users SET password = :pw WHERE id = :id"),
                {"pw": hash_password(password), "id": user_id},
            )


def downgrade() -> None:
    # Hashes cannot be turned back into passwords; nothing to do.
    pass
