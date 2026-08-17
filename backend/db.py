"""
db.py

Azure Managed PostgreSQL connection pool, table setup, and query helpers
for users and analysis history. Uses asyncpg for async access from FastAPI.
"""

import json
import os
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

import asyncpg

DATABASE_URL = os.getenv("DATABASE_URL")

_pool: Optional[asyncpg.Pool] = None

CREATE_USERS_TABLE = """
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""

CREATE_ANALYSES_TABLE = """
CREATE TABLE IF NOT EXISTS analyses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    resource_group TEXT NOT NULL,
    resources_scanned INTEGER NOT NULL DEFAULT 0,
    issues_found INTEGER NOT NULL DEFAULT 0,
    estimated_savings TEXT,
    analysis_result JSONB,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""

CREATE_EXTENSION = 'CREATE EXTENSION IF NOT EXISTS pgcrypto;'


async def init_db() -> None:
    """Create the connection pool and ensure tables exist. Call on app startup."""
    global _pool
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not set. Add it to your .env file.")
    _pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=5)
    async with _pool.acquire() as conn:
        try:
            await conn.execute(CREATE_EXTENSION)
        except asyncpg.InsufficientPrivilegeError:
            # Managed Postgres may already have pgcrypto enabled / restrict CREATE EXTENSION.
            pass
        await conn.execute(CREATE_USERS_TABLE)
        await conn.execute(CREATE_ANALYSES_TABLE)


async def close_db() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


def get_pool() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("Database pool is not initialized. Did you call init_db()?")
    return _pool


# ---- Users ----

async def create_user(email: str, password_hash: str) -> Dict[str, Any]:
    pool = get_pool()
    row = await pool.fetchrow(
        """
        INSERT INTO users (email, password_hash)
        VALUES ($1, $2)
        RETURNING id, email, created_at
        """,
        email,
        password_hash,
    )
    return dict(row)


async def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    pool = get_pool()
    row = await pool.fetchrow(
        "SELECT id, email, password_hash, created_at FROM users WHERE email = $1",
        email,
    )
    return dict(row) if row else None


async def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
    pool = get_pool()
    row = await pool.fetchrow(
        "SELECT id, email, created_at FROM users WHERE id = $1",
        uuid.UUID(user_id),
    )
    return dict(row) if row else None


# ---- Analyses ----

async def create_analysis(user_id: str, resource_group: str) -> str:
    pool = get_pool()
    row = await pool.fetchrow(
        """
        INSERT INTO analyses (user_id, resource_group, status)
        VALUES ($1, $2, 'in_progress')
        RETURNING id
        """,
        uuid.UUID(user_id),
        resource_group,
    )
    return str(row["id"])


async def complete_analysis(
    analysis_id: str,
    resources_scanned: int,
    issues_found: int,
    estimated_savings: str,
    analysis_result: Dict[str, Any],
) -> None:
    pool = get_pool()
    await pool.execute(
        """
        UPDATE analyses
        SET resources_scanned = $2,
            issues_found = $3,
            estimated_savings = $4,
            analysis_result = $5::jsonb,
            status = 'complete'
        WHERE id = $1
        """,
        uuid.UUID(analysis_id),
        resources_scanned,
        issues_found,
        estimated_savings,
        json.dumps(analysis_result, default=str),
    )


async def fail_analysis(analysis_id: str, error_message: str) -> None:
    pool = get_pool()
    await pool.execute(
        """
        UPDATE analyses
        SET status = 'failed',
            analysis_result = $2::jsonb
        WHERE id = $1
        """,
        uuid.UUID(analysis_id),
        json.dumps({"error": error_message}),
    )


async def list_history(user_id: str) -> List[Dict[str, Any]]:
    pool = get_pool()
    rows = await pool.fetch(
        """
        SELECT id, resource_group, resources_scanned, issues_found,
               estimated_savings, status, created_at
        FROM analyses
        WHERE user_id = $1
        ORDER BY created_at DESC
        """,
        uuid.UUID(user_id),
    )
    return [dict(r) for r in rows]


async def get_analysis(analysis_id: str, user_id: str) -> Optional[Dict[str, Any]]:
    pool = get_pool()
    row = await pool.fetchrow(
        """
        SELECT id, resource_group, resources_scanned, issues_found,
               estimated_savings, analysis_result, status, created_at
        FROM analyses
        WHERE id = $1 AND user_id = $2
        """,
        uuid.UUID(analysis_id),
        uuid.UUID(user_id),
    )
    if not row:
        return None
    result = dict(row)
    if isinstance(result.get("analysis_result"), str):
        result["analysis_result"] = json.loads(result["analysis_result"])
    return result
