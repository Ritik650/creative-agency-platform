"""Background job queue and LLM call log.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-06
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE jobs (
            id BIGSERIAL PRIMARY KEY,
            kind VARCHAR(50) NOT NULL,
            payload JSONB NOT NULL DEFAULT '{}'::jsonb,
            status VARCHAR(10) NOT NULL DEFAULT 'queued'
                CHECK (status IN ('queued', 'running', 'done', 'failed')),
            attempts INTEGER NOT NULL DEFAULT 0,
            max_attempts INTEGER NOT NULL DEFAULT 3,
            run_at TIMESTAMP NOT NULL DEFAULT NOW(),
            locked_at TIMESTAMP,
            locked_by VARCHAR(120),
            last_error TEXT,
            result JSONB,
            dedupe_key VARCHAR(200),
            created_at TIMESTAMP NOT NULL DEFAULT NOW(),
            finished_at TIMESTAMP
        )
        """
    )
    op.execute("CREATE UNIQUE INDEX uq_jobs_dedupe_key ON jobs (dedupe_key) WHERE dedupe_key IS NOT NULL")
    op.execute("CREATE INDEX idx_jobs_ready ON jobs (status, run_at)")
    op.execute("COMMENT ON TABLE jobs IS 'Postgres-backed background job queue (claimed with SKIP LOCKED)'")

    op.execute(
        """
        CREATE TABLE llm_calls (
            id BIGSERIAL PRIMARY KEY,
            user_id VARCHAR(20) REFERENCES users(id),
            purpose VARCHAR(50) NOT NULL,
            provider VARCHAR(20) NOT NULL,
            model VARCHAR(100) NOT NULL,
            prompt_version VARCHAR(50) NOT NULL,
            input_chars INTEGER NOT NULL,
            latency_ms INTEGER NOT NULL,
            input_tokens INTEGER,
            output_tokens INTEGER,
            success BOOLEAN NOT NULL,
            error TEXT,
            created_at TIMESTAMP NOT NULL DEFAULT NOW()
        )
        """
    )
    op.execute("CREATE INDEX idx_llm_calls_user_day ON llm_calls (user_id, created_at)")
    op.execute("COMMENT ON TABLE llm_calls IS 'One row per LLM request: model, latency, tokens, outcome (no prompt text)'")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS llm_calls")
    op.execute("DROP TABLE IF EXISTS jobs")
