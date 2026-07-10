"""Helpers used by Alembic migrations."""

from alembic import op


def try_create_vector_extension() -> None:
    """Create pgvector when installed; skip gracefully for local Postgres without it."""
    op.execute(
        """
        DO $$
        BEGIN
            CREATE EXTENSION IF NOT EXISTS vector;
        EXCEPTION
            WHEN OTHERS THEN
                RAISE NOTICE 'Skipping pgvector extension: %', SQLERRM;
        END $$;
        """
    )
